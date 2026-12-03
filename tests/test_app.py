import os
os.environ['QT_QPA_PLATFORM'] = 'offscreen'
import tempfile
import threading
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from PySide6.QtCore import QSettings
from PySide6.QtWidgets import QApplication
from vendor.nimva import app as nimva
from jarvis import JarvisApp
import jarvis
from test_commands import Desktop


class Voice:
    speaking = False
    def __init__(self):
        self.replies = []
    def stop(self):
        pass
    def say(self, text):
        self.replies.append(text)


class AppTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.qt = QApplication.instance() or QApplication([])

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.voice = Voice()
        self.listener = patch.object(nimva.keyboard, 'Listener')
        self.model = patch.object(nimva.App, 'load_model', lambda _: None)
        self.listener.start()
        self.model.start()
        settings = QSettings(self.temp.name + '/voice.ini', QSettings.IniFormat)
        self.window = JarvisApp(settings=settings, speech=self.voice)
        self.window.busy = False
        self.qt.clipboard().setText('unchanged clipboard')

    def tearDown(self):
        self.window.shutdown()
        self.window.panel.close()
        self.window.tray.hide()
        self.window.close()
        self.listener.stop()
        self.model.stop()
        self.qt.processEvents()
        self.temp.cleanup()

    def wait_until(self, condition):
        deadline = time.monotonic() + 5
        while not condition():
            if time.monotonic() > deadline:
                self.fail('Application did not finish the fixture request')
            self.qt.processEvents()
            time.sleep(.005)

    def test_actual_final_signal_routes_once_without_touching_clipboard(self):
        requests = []
        self.window.router.command = requests.append
        turn = self.window.router.begin('command', 123)
        self.window.capture_target = turn
        self.window.events.paste.emit('Open Calculator', turn)
        self.window.events.paste.emit('Open Calculator', turn)
        self.qt.processEvents()
        self.assertEqual(requests, ['Open Calculator'])
        self.assertEqual(self.qt.clipboard().text(), 'unchanged clipboard')

    def test_switch_purpose_drops_inflight_command_and_dictation_results(self):
        requests = []
        self.window.router.command = requests.append
        for purpose in ('command', 'dictation'):
            turn = self.window.router.begin(purpose, 123)
            self.window.capture_target = turn
            self.window.set_purpose('dictation' if purpose == 'command' else 'command')
            self.window.events.paste.emit('old finalized text', turn)
            self.qt.processEvents()
        self.assertEqual(requests, [])
        self.assertEqual(self.qt.clipboard().text(), 'unchanged clipboard')

    def test_dictation_final_uses_existing_clipboard_and_guarded_paste_path(self):
        self.window.set_purpose('dictation')
        turn = self.window.router.begin('dictation', 123)
        self.window.capture_target = turn
        with patch.object(nimva.windows_input, 'send_paste', return_value=(True, '')) as send:
            self.window.events.paste.emit('dictation fixture', turn)
            self.qt.processEvents()
        self.assertEqual(self.qt.clipboard().text(), 'dictation fixture')
        send.assert_called_once_with(123)
        self.assertEqual(self.voice.replies, [])

    def test_session_loss_discards_final_transcripts(self):
        requests = []
        self.window.router.command = requests.append
        turn = self.window.router.begin('command', 123)
        self.window.capture_target = turn
        self.window.invalidate_session()
        self.window.events.paste.emit('Open Calculator', turn)
        self.qt.processEvents()
        self.assertEqual(requests, [])
        self.assertEqual(self.voice.replies, [])

    def test_typed_and_spoken_requests_share_verified_execution(self):
        desktop = Desktop()
        self.window.desktop = desktop
        self.window.input.setText('Open Calculator')
        self.window.submit_typed()
        self.wait_until(lambda: not self.window.command_running)
        turn = self.window.router.begin('command', 123)
        self.window.capture_target = turn
        self.window.events.paste.emit('Open Calculator', turn)
        self.window.events.paste.emit('Open Calculator', turn)
        self.wait_until(lambda: not self.window.command_running)
        self.assertEqual(len(self.voice.replies), 2)
        self.assertTrue(all('foreground' in text for text in self.voice.replies))
        self.assertEqual(self.qt.clipboard().text(), 'unchanged clipboard')

    def test_cancellation_during_discovery_suppresses_action_and_speech(self):
        desktop = Desktop()
        release = threading.Event()
        catalog = desktop.catalog
        desktop.apps = lambda: (release.wait(3), catalog)[1]
        self.window.desktop = desktop
        self.window.show_status('Transcribing…')
        self.window.submit('Open Calculator')
        self.window.cancel_task()
        release.set()
        self.wait_until(lambda: not self.window.command_running)
        self.assertEqual(desktop.effects, [])
        self.assertEqual(self.voice.replies, [])
        self.assertFalse(self.window.isVisible())

    def test_hold_and_toggle_capture_keep_commands_out_of_clipboard(self):
        import numpy as np
        desktop = Desktop()
        self.window.desktop = desktop
        recognizer = SimpleNamespace(
            create_stream=lambda: SimpleNamespace(
                accept_waveform=lambda *_: None,
                result=SimpleNamespace(text='Open Calculator')),
            decode_stream=lambda _: None,
        )
        self.window.model = recognizer
        def stream(**kwargs):
            return SimpleNamespace(
                start=lambda: kwargs['callback'](np.ones((8000, 1), dtype=np.float32), 8000, None,
                                                 SimpleNamespace(input_overflow=False)),
                stop=lambda: None, close=lambda: None)
        with patch.object(nimva.sd, 'InputStream', side_effect=stream), \
             patch.object(nimva.sd, 'check_input_settings'), \
             patch.object(nimva.windows_input, 'foreground_window', return_value=123):
            for mode in ('hold', 'toggle'):
                self.window.mode = mode
                previous = len(self.voice.replies)
                self.window.hotkey_pressed()
                if mode == 'hold':
                    self.window.hotkey_released()
                else:
                    self.window.hotkey_released()
                    self.assertTrue(self.window.recording)
                    self.window.hotkey_pressed()
                self.wait_until(lambda: len(self.voice.replies) > previous)
        self.assertEqual(len(self.voice.replies), 2)
        self.assertEqual(self.qt.clipboard().text(), 'unchanged clipboard')

    def test_queued_hotkey_cannot_restart_capture_after_invalidation_or_shutdown(self):
        self.window.model = object()
        for invalidate in (self.window.invalidate_session, self.window.shutdown):
            with self.subTest(invalidate=invalidate.__name__), patch.object(nimva.App, 'begin') as begin:
                self.window.on_release(nimva.keyboard.Key.f8)
                self.qt.processEvents()
                thread = threading.Thread(target=self.window.on_press, args=(nimva.keyboard.Key.f8,))
                thread.start()
                thread.join()
                invalidate()
                self.qt.processEvents()
                begin.assert_not_called()

    def test_delayed_ready_status_does_not_hide_active_microphone(self):
        self.window.recording = True
        self.window.show_status('Listening')
        self.window.show_status(self.window.ready_text())
        self.assertTrue(self.window.isVisible())
        self.assertEqual(self.window.companion.state, 'listening')
        self.window.recording = False

    def test_failed_microphone_cleanup_disables_capture_until_restart(self):
        self.window.recording = True
        self.window.stream = SimpleNamespace(
            stop=lambda: (_ for _ in ()).throw(RuntimeError('fixture failure')),
            close=lambda: (_ for _ in ()).throw(RuntimeError('fixture failure')))
        self.window.cancel_capture()
        self.assertFalse(self.window.listening_allowed)
        self.window.model = object()
        with patch.object(nimva.App, 'begin') as begin:
            self.window.begin()
            begin.assert_not_called()

    def test_late_audio_after_failed_close_is_discarded(self):
        import numpy as np
        callbacks = []
        self.window.model = object()
        def fail():
            raise RuntimeError('fixture failure')
        def stream(**kwargs):
            callbacks.append(kwargs['callback'])
            return SimpleNamespace(start=lambda: None, stop=fail, close=fail)
        with patch.object(nimva.sd, 'InputStream', side_effect=stream), \
             patch.object(nimva.sd, 'check_input_settings'), \
             patch.object(nimva.windows_input, 'foreground_window', return_value=123):
            self.window.begin()
            self.window.cancel_capture()
            callbacks[0](np.ones((512, 1), dtype=np.float32), 512, None,
                         SimpleNamespace(input_overflow=False))
        self.assertEqual(self.window.frames, [])

    def test_held_key_repeat_cannot_rearm_after_session_loss(self):
        self.window.model = object()
        with patch.object(nimva.App, 'begin') as begin:
            thread = threading.Thread(target=self.window.on_press, args=(nimva.keyboard.Key.f8,))
            thread.start()
            thread.join()
            self.window.invalidate_session()
            self.window.on_press(nimva.keyboard.Key.f8)
            self.qt.processEvents()
            begin.assert_not_called()
            self.window.on_release(nimva.keyboard.Key.f8)
            self.window.on_press(nimva.keyboard.Key.f8)
            self.qt.processEvents()
            begin.assert_called_once()

    def test_cancelled_transcript_releases_transcribing_indicator(self):
        turn = self.window.router.begin('command', 123)
        self.window.capture_target = turn
        self.window.busy = True
        self.window.show_status('Transcribing…')
        self.window.set_purpose('dictation')
        self.window.events.paste.emit('old command', turn)
        self.qt.processEvents()
        self.assertFalse(self.window.busy)
        self.assertFalse(self.window.isVisible())

    def test_command_activation_is_removed_for_dictation_and_shutdown(self):
        self.window.native_activation = True
        try:
            with patch.object(jarvis, 'command_activation_hotkey') as configure:
                self.window.set_purpose('command')
                self.assertTrue(configure.call_args.args[1])
                self.window.set_purpose('dictation')
                self.assertFalse(configure.call_args.args[1])
                self.window.shutdown()
                self.assertFalse(configure.call_args.args[1])
        finally:
            self.window.native_activation = False

    def test_activation_conflict_blocks_command_capture_but_not_dictation(self):
        self.window.native_activation = True
        self.window.model = object()
        try:
            with patch.object(jarvis, 'command_activation_hotkey', side_effect=OSError), \
                 patch.object(nimva.App, 'begin') as begin, \
                 patch.object(self.window, 'show_panel') as show:
                self.window.set_purpose('command')
                self.window.begin()
                begin.assert_not_called()
                self.window.set_purpose('dictation')
                self.window.begin()
                begin.assert_called_once()
                show.assert_not_called()
        finally:
            self.window.native_activation = False


if __name__ == '__main__':
    unittest.main()
