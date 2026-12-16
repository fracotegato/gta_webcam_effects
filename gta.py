"""Standalone entry point for the four GTA webcam effects."""
import argparse

from gta_camera import open_camera, CAMERA_WIDTH, CAMERA_HEIGHT, VIRTUAL_CAMERA_FPS
from gta_menu import choose_effect
from mode_switch import ModeSession, available_modes
from video_pipeline import configure_video_processing


def main(argv=None):
    parser = argparse.ArgumentParser(description='GTA Webcam Effects')
    parser.add_argument('--mode', choices=('wasted', 'wanted', 'vice', 'vice_local'),
                        help='Salta il menu e avvia direttamente questo effetto.')
    args = parser.parse_args(argv)
    configure_video_processing()
    effect = args.mode or choose_effect()
    if effect is None:
        return 0
    options = dict(width=CAMERA_WIDTH, height=CAMERA_HEIGHT, fps=VIRTUAL_CAMERA_FPS)
    # N / B / 1-9 inside an effect switch to another one without closing the camera
    session = ModeSession(available_modes(effect))
    code = 0
    try:
        while effect:
            code = run_effect(effect, session, options)
            effect = session.take_request()
    finally:
        session.close()
    return code


def _report_mode(mode) -> None:
    """Tell the hub's panel which mode is running (no-op outside the hub)."""
    try:
        import hub_status
    except ImportError:
        return
    hub_status.report_mode(mode)


def run_effect(effect, session, options):
    _report_mode(effect)
    if effect == 'wasted':
        from webcam_wasted import run_wasted_webcam
        return run_wasted_webcam(open_camera, session=session, **options)
    if effect == 'wanted':
        from webcam_neon import run_neon_webcam
        return run_neon_webcam('wanted', open_camera, session=session, **options)
    if effect == 'vice':
        from webcam_vice_ai import run_vice_webcam
        return run_vice_webcam(open_camera, session=session, **options)
    if effect == 'vice_local':
        from webcam_vice_local import run_local_webcam
        return run_local_webcam(open_camera, session=session, **options)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
