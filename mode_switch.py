"""Switch GTA effect while running: the camera and the OBS output stay open.

Keys inside any effect window: N next effect, B previous effect, 1-9 pick one directly
(the digits are left alone in VICE Locale, which uses them for the strength).
Only effects that are ready to run are part of the cycle: VICE AI needs an OpenAI key
and VICE Locale needs its GPU runtime, otherwise a switch would end in an error dialog.
"""
from pathlib import Path

import pyvirtualcam

MODE_ORDER = ('wasted', 'wanted', 'vice', 'vice_local')
BASE_DIR = Path(__file__).resolve().parent
DIGIT_BLOCKED = frozenset({'vice_local'})


def available_modes(first, base_dir=BASE_DIR):
    """Effects that can be reached by switching, plus the one the app started in."""
    ready = {'wasted', 'wanted'}
    try:
        from vice_openai import ImageConfig
        ImageConfig.load(folder=base_dir)
        ready.add('vice')
    except Exception:
        pass
    if (Path(base_dir)/'.vice-local'/'venv'/'Scripts'/'python.exe').is_file():
        ready.add('vice_local')
    return tuple(mode for mode in MODE_ORDER if mode in ready or mode == first)


def open_io(session, camera_opener, resources, width, height, fps, failure):
    """Open camera + OBS output, or reuse the session's. Returns (capture, pending, virtual)."""
    if session is not None:
        return session.acquire(camera_opener, width, height, fps, failure)
    capture, pending = camera_opener(0)
    resources.callback(capture.release)
    try:
        virtual = pyvirtualcam.Camera(width=width, height=height, fps=fps,
                                      fmt=pyvirtualcam.PixelFormat.BGR, backend='obs')
    except Exception as error:
        raise RuntimeError(failure) from error
    resources.callback(virtual.close)
    return capture, pending, virtual


class ModeSession:
    """Owns what survives a switch (camera, OBS output); the effect owns the rest."""

    def __init__(self, modes):
        self.modes = tuple(modes)
        self.requested = None
        self.capture = self.virtual = None

    def acquire(self, camera_opener, width, height, fps, failure):
        if self.capture is None:
            self.capture, _ = camera_opener(0)
        if self.virtual is None:
            try:
                self.virtual = pyvirtualcam.Camera(width=width, height=height, fps=fps,
                                                   fmt=pyvirtualcam.PixelFormat.BGR, backend='obs')
            except Exception as error:
                raise RuntimeError(failure) from error
        return self.capture, None, self.virtual

    def target_for(self, key, current):
        if ord('1') <= key <= ord('9') and current not in DIGIT_BLOCKED:
            index = key-ord('1')
            target = self.modes[index] if index < len(self.modes) else None
        elif key in (ord('n'), ord('b')) and current in self.modes:
            step = 1 if key == ord('n') else -1
            target = self.modes[(self.modes.index(current)+step) % len(self.modes)]
        else:
            return None
        return target if target != current else None

    def handle_key(self, key, current):
        """True when the key asks for another effect: the caller leaves its loop."""
        target = self.target_for(key, current)
        if target is None:
            return False
        self.requested = target
        print(f'[GTA] Cambio effetto: {current} -> {target}')
        return True

    def take_request(self):
        target, self.requested = self.requested, None
        return target

    def close(self):
        for owner, name in ((self.capture, 'release'), (self.virtual, 'close')):
            if owner is not None:
                try:
                    getattr(owner, name)()
                except Exception:
                    pass
        self.capture = self.virtual = None
