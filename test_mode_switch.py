import tempfile
import unittest
from contextlib import ExitStack
from pathlib import Path
from unittest.mock import Mock, patch

import gta
import mode_switch
from mode_switch import ModeSession, available_modes, open_io

ALL = ('wasted', 'wanted', 'vice', 'vice_local')


class AvailableModesTests(unittest.TestCase):
    def test_only_ready_effects_are_in_the_cycle(self):
        with tempfile.TemporaryDirectory() as folder, patch.dict('os.environ', {}, clear=True):
            self.assertEqual(available_modes('wasted', folder), ('wasted', 'wanted'))
            self.assertEqual(available_modes('vice', folder), ('wasted', 'wanted', 'vice'))
            runtime = Path(folder)/'.vice-local'/'venv'/'Scripts'
            runtime.mkdir(parents=True)
            (runtime/'python.exe').write_bytes(b'')
            (Path(folder)/'.env').write_text('OPENAI_API_KEY=test-key\n')
            self.assertEqual(available_modes('wasted', folder), ALL)


class KeyTests(unittest.TestCase):
    def test_n_b_cycle_and_digits_pick(self):
        s = ModeSession(ALL)
        self.assertEqual(s.target_for(ord('n'), 'wasted'), 'wanted')
        self.assertEqual(s.target_for(ord('b'), 'wasted'), 'vice_local')
        self.assertEqual(s.target_for(ord('n'), 'vice_local'), 'wasted')
        self.assertEqual(s.target_for(ord('3'), 'wasted'), 'vice')
        self.assertIsNone(s.target_for(ord('1'), 'wasted'))
        self.assertIsNone(s.target_for(ord('9'), 'wasted'))

    def test_digits_belong_to_vice_local_strength_but_n_b_still_switch(self):
        s = ModeSession(ALL)
        for digit in '123':
            self.assertIsNone(s.target_for(ord(digit), 'vice_local'))
        self.assertEqual(s.target_for(ord('b'), 'vice_local'), 'vice')

    def test_unrelated_keys_and_single_effect_do_nothing(self):
        s = ModeSession(('wasted',))
        for key in (0, 255, ord(' '), ord('r'), ord('m'), ord('l'), ord('f'), ord('q'), ord('n')):
            self.assertFalse(s.handle_key(key, 'wasted'))
        self.assertIsNone(s.take_request())

    def test_handle_key_records_the_request_once(self):
        s = ModeSession(ALL)
        with patch('builtins.print'):
            self.assertTrue(s.handle_key(ord('n'), 'wasted'))
        self.assertEqual(s.take_request(), 'wanted')
        self.assertIsNone(s.take_request())


class SharedIOTests(unittest.TestCase):
    def test_session_opens_camera_and_output_once_and_closes_them_at_the_end(self):
        capture, virtual = Mock(), Mock()
        opener = Mock(return_value=(capture, None))
        session = ModeSession(ALL)
        with patch.object(mode_switch.pyvirtualcam, 'Camera', return_value=virtual) as camera:
            first = open_io(session, opener, ExitStack(), 96, 54, 30, 'fail')
            second = open_io(session, opener, ExitStack(), 96, 54, 30, 'fail')
            self.assertEqual(first, (capture, None, virtual))
            self.assertEqual(second, first)
            opener.assert_called_once_with(0)
            camera.assert_called_once()
            capture.release.assert_not_called()
            virtual.close.assert_not_called()
            session.close()
        capture.release.assert_called_once()
        virtual.close.assert_called_once()

    def test_without_a_session_the_effect_owns_and_closes_them(self):
        capture, virtual = Mock(), Mock()
        with patch.object(mode_switch.pyvirtualcam, 'Camera', return_value=virtual):
            with ExitStack() as resources:
                got = open_io(None, Mock(return_value=(capture, 'first')), resources, 96, 54, 30, 'fail')
            self.assertEqual(got, (capture, 'first', virtual))
        capture.release.assert_called_once()
        virtual.close.assert_called_once()

    def test_output_failure_keeps_the_effect_specific_message(self):
        with patch.object(mode_switch.pyvirtualcam, 'Camera', side_effect=OSError('busy')):
            with self.assertRaisesRegex(RuntimeError, 'mensaje'):
                open_io(ModeSession(ALL), Mock(return_value=(Mock(), None)), ExitStack(), 96, 54, 30, 'mensaje')
            with self.assertRaisesRegex(RuntimeError, 'mensaje'):
                open_io(None, Mock(return_value=(Mock(), None)), ExitStack(), 96, 54, 30, 'mensaje')


class MainLoopTests(unittest.TestCase):
    def test_main_runs_the_requested_effects_in_turn_then_closes_the_session(self):
        seen = []

        def wasted(opener, *, session, **options):
            seen.append('wasted')
            session.requested = 'wanted'
            return 0

        def wanted(mode, opener, *, session, **options):
            seen.append('wanted')
            return 7

        with patch.object(gta, 'choose_effect', return_value='wasted'), \
             patch.object(gta, 'available_modes', return_value=('wasted', 'wanted')), \
             patch.object(gta.ModeSession, 'close') as close, \
             patch('webcam_wasted.run_wasted_webcam', side_effect=wasted), \
             patch('webcam_neon.run_neon_webcam', side_effect=wanted):
            self.assertEqual(gta.main([]), 7)
        self.assertEqual(seen, ['wasted', 'wanted'])
        close.assert_called_once()

    def test_session_is_closed_when_an_effect_fails(self):
        with patch.object(gta, 'available_modes', return_value=('wasted',)), \
             patch.object(gta.ModeSession, 'close') as close, \
             patch('webcam_wasted.run_wasted_webcam', side_effect=RuntimeError('boom')):
            with self.assertRaises(RuntimeError):
                gta.main(['--mode', 'wasted'])
        close.assert_called_once()


if __name__ == '__main__':
    unittest.main()
