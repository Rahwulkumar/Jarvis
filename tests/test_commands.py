import threading
import unittest

from commands import InstalledApp, run_command


class Desktop:
    """OS boundary fixture; success depends on foreground observation."""
    def __init__(self):
        self.catalog = [InstalledApp('Calculator', 'vendor.calculator!App')]
        self.current = None
        self.open_windows = []
        self.effects = []
        self.fail = False
        self.observe = True

    def apps(self):
        return self.catalog

    def windows(self, app_id):
        return self.open_windows

    def is_foreground(self, app_id):
        return self.current == app_id

    def launch(self, app_id):
        self.effects.append(('launch', app_id))
        if self.fail:
            raise OSError('private OS detail')
        if self.observe:
            self.current = app_id

    def activate(self, window, app_id):
        self.effects.append(('activate', app_id))
        if self.observe:
            self.current = app_id


class CommandTests(unittest.TestCase):
    def setUp(self):
        self.desktop = Desktop()
        self.cancel = threading.Event()

    def run_request(self, text):
        return run_command(text, self.desktop, self.cancel, timeout=0)

    def test_unknown_installed_app_uses_discovery_without_app_specific_code(self):
        self.desktop.catalog = [InstalledApp('Fixture Editor', 'vendor.editor!App')]
        result = self.run_request('Please open Fixture Editor.')
        self.assertTrue(result.verified)
        self.assertEqual(self.desktop.effects, [('launch', 'vendor.editor!App')])

    def test_existing_window_is_focused_without_relaunch(self):
        self.desktop.open_windows = [123]
        result = self.run_request('Open Calculator')
        self.assertTrue(result.verified)
        self.assertEqual(self.desktop.effects, [('activate', 'vendor.calculator!App')])

    def test_launch_accepted_without_observation_is_unknown(self):
        self.desktop.observe = False
        result = self.run_request('Open Calculator')
        self.assertFalse(result.verified)
        self.assertEqual(result.status, 'unknown')

    def test_failed_launch_does_not_claim_success_or_leak_os_detail(self):
        self.desktop.fail = True
        result = self.run_request('Open Calculator')
        self.assertFalse(result.verified)
        self.assertEqual(result.status, 'failed')
        self.assertNotIn('private', result.message)

    def test_ambiguous_name_does_not_dispatch(self):
        self.desktop.catalog.append(InstalledApp('Calculator', 'another.calc!App'))
        result = self.run_request('Open Calculator')
        self.assertEqual(result.status, 'needs_input')
        self.assertEqual(self.desktop.effects, [])

    def test_focus_only_does_not_launch_a_closed_app(self):
        result = self.run_request('Focus Calculator')
        self.assertFalse(result.verified)
        self.assertEqual(self.desktop.effects, [])

    def test_cancel_before_dispatch_has_no_effect(self):
        self.cancel.set()
        result = self.run_request('Open Calculator')
        self.assertEqual(result.status, 'cancelled')
        self.assertEqual(self.desktop.effects, [])

    def test_negation_correction_combined_and_shell_requests_never_dispatch(self):
        for text in ("Don't open Calculator", 'Open Calculator and Notepad',
                     'Open Calculator; whoami', 'Open Calculator, no close it',
                     'Open "Calculator"', 'Open Calculator\nOpen Notepad'):
            with self.subTest(text=text):
                self.run_request(text)
                self.assertEqual(self.desktop.effects, [])

    def test_ambiguous_windows_do_not_guess(self):
        self.desktop.open_windows = [123, 456]
        self.assertEqual(self.run_request('Open Calculator').status, 'needs_input')
        self.assertEqual(self.desktop.effects, [])


if __name__ == '__main__':
    unittest.main()
