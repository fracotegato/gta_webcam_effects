"""Live local img2img mode, with independent camera/display and GPU workers."""
from contextlib import ExitStack
import time

import cv2
import pyvirtualcam

from neon_scene import ease
from mode_switch import open_io
from preview_controls import MirrorControl
from vice_local_client import LocalStreamClient
from vice_local_settings import DEFAULT_PROMPT
from vice_prompt_panel import PromptPanel
from video_pipeline import FramePacer, VideoStats


def run_local_webcam(camera_opener, *, width=960, height=540, fps=30, session=None):
    title = 'VICE Local - StreamDiffusion'
    with ExitStack() as resources:
        panel = PromptPanel()
        resources.callback(panel.close)
        client = LocalStreamClient()
        resources.callback(client.close)
        capture, pending, virtual = open_io(
            session, camera_opener, resources, width, height, fps,
            'OBS Virtual Camera not available. Close the other instances.')
        resources.callback(cv2.destroyAllWindows)
        cv2.namedWindow(title, cv2.WINDOW_NORMAL)
        cv2.resizeWindow(title, width, height)
        mirror = MirrorControl(width, height)
        cv2.setMouseCallback(title, mirror.on_mouse)
        mirror_generation = mirror.generation
        generation, strength, failures = 0, 2, 0
        prompt = DEFAULT_PROMPT
        enabled = fullscreen = False
        fade_at = None
        pacer, stats = FramePacer(fps), VideoStats(title)
        print('[VICE LOCAL] Loading GPU. SPACE: toggle; 1/2/3: strength; '
              'R: reset; M: flip; F: fullscreen; P: prompt; Q/ESC: quit. No OpenAI API.')
        while True:
            before = time.perf_counter()
            change = panel.poll()
            if change.prompt is not None or change.toggle or change.strength is not None:
                if change.prompt is not None:
                    prompt = change.prompt
                if change.toggle:
                    enabled = not enabled
                if change.strength is not None:
                    strength = change.strength
                generation += 1
                client.clear(generation)
                fade_at = None
            if pending is not None:
                frame, pending, ok = pending, None, True
            else:
                ok, frame = capture.read()
            if not ok or frame is None or not frame.size:
                failures += 1
                if failures >= 30:
                    raise RuntimeError('The webcam stopped sending frames.')
                time.sleep(.03)
                continue
            failures = 0
            if mirror.generation != mirror_generation:
                mirror_generation = mirror.generation
                generation += 1
                client.clear(generation)
                fade_at = None
            if mirror.mirrored:
                frame = cv2.flip(frame, 1)
            frame = cv2.resize(frame, (width, height))
            now = time.monotonic()
            if enabled and not client.error:
                client.submit(frame, generation, strength, prompt)
            tracked = client.latest()
            display = frame
            if enabled and not client.error and tracked is not None and tracked.generation == generation:
                if fade_at is None:
                    fade_at = now
                amount = ease((now-fade_at)/.45)
                generated = cv2.resize(tracked.image, (width, height), interpolation=cv2.INTER_LINEAR)
                display = cv2.addWeighted(frame, 1-amount, generated, amount, 0)
            virtual.send(display)
            preview = mirror.draw(display)
            if client.error:
                hint = 'GPU error. Check .vice-local/worker.log and restart.'
            elif not client.ready:
                hint = 'Loading StreamDiffusion on the GPU...'
            elif enabled and tracked is not None:
                hint = f'Local ON | strength {strength} | AI {tracked.inference_ms:.0f} ms | delay {tracked.elapsed_ms:.0f} ms'
            elif enabled:
                hint = 'Generating the first frame locally...'
            else:
                hint = 'SPACE: VICE local | 1/2/3: strength | P: prompt'
            font = max(.23, min(.48, width/1400))
            cv2.putText(preview, hint, (8, max(13, height//18)), cv2.FONT_HERSHEY_SIMPLEX,
                        font, (235, 235, 245), 1, cv2.LINE_AA)
            cv2.imshow(title, preview)
            key = cv2.waitKey(1)&0xFF
            if key in (ord('q'), 27) or cv2.getWindowProperty(title, cv2.WND_PROP_VISIBLE) < 1:
                break
            if session is not None and session.handle_key(key, 'vice_local'):
                break
            if key in (ord(' '), ord('r')):
                enabled = not enabled if key == ord(' ') else False
                generation += 1
                client.clear(generation)
                fade_at = None
            elif key in (ord('1'), ord('2'), ord('3')):
                strength = key-ord('0')
                generation += 1
                client.clear(generation)
                fade_at = None
            elif key == ord('m'):
                mirror.toggle()
            elif key == ord('f'):
                fullscreen = not fullscreen
                cv2.setWindowProperty(title, cv2.WND_PROP_FULLSCREEN,
                    cv2.WINDOW_FULLSCREEN if fullscreen else cv2.WINDOW_NORMAL)
            elif key == ord('p'):
                panel.show()
            panel.set_state(enabled, strength)
            stats.tick()
            pacer.wait(before)
    return 0
