import threading
import unittest
from unittest.mock import Mock

from assistant import Assistant, BrowserResult, Tab


class AssistantTests(unittest.TestCase):
    def setUp(self):
        self.browser = Mock()
        self.desktop = Mock()
        self.session = Assistant(self.browser)
        self.cancel = threading.Event()
        self.tab = Tab('Chrome', 'profile', 'connection', 9, 12, 'tradingview')

    def request(self, text):
        return self.session.run(text, lambda: self.desktop, self.cancel)

    def test_verified_tab_is_carried_into_focus_only_follow_up(self):
        self.browser.act.return_value = BrowserResult('verified', self.tab)
        self.assertTrue(self.request('Open TradingView in Chrome').verified)
        self.assertTrue(self.request('Go back to that chart').verified)
        self.assertEqual(self.browser.act.call_args.args[1:5],
                         ('Chrome', 'tradingview', False, self.tab))

    def test_dispatch_without_observation_does_not_establish_context(self):
        self.browser.act.return_value = BrowserResult('unknown')
        self.assertFalse(self.request('Open TradingView').verified)
        self.assertEqual(self.request('Go back to that chart').status, 'needs_input')
        self.assertEqual(self.browser.act.call_count, 1)

    def test_site_policy_and_negation_are_checked_before_dispatch(self):
        self.assertEqual(self.request('Open YouTube in Chrome').status, 'needs_input')
        self.assertEqual(self.request("Don't open YouTube").status, 'unsupported')
        self.assertEqual(self.request('Open YouTube in Brave and Calculator').status, 'unsupported')
        self.browser.act.assert_not_called()

    def test_youtube_routes_to_brave_and_focus_does_not_create(self):
        self.browser.act.return_value = BrowserResult('missing')
        self.assertEqual(self.request('Focus YouTube').status, 'needs_input')
        self.assertEqual(self.browser.act.call_args.args[1:5],
                         ('Brave', 'youtube', False, None))

    def test_reset_discards_context(self):
        self.browser.act.return_value = BrowserResult('verified', self.tab)
        self.request('Open TradingView')
        self.session.clear()
        self.assertEqual(self.request('Go back to that chart').status, 'needs_input')

    def test_model_proposes_only_and_confirmation_is_one_shot(self):
        planner = Mock()
        planner.propose.return_value = 'Open TradingView in Chrome'
        self.session.planner = planner
        self.browser.act.return_value = BrowserResult('verified', self.tab)
        result = self.request('Bring up my trading workspace')
        self.assertEqual(result.status, 'needs_input')
        self.browser.act.assert_not_called()
        self.assertTrue(self.request('Confirm').verified)
        self.assertEqual(self.request('Confirm').status, 'needs_input')
        self.assertEqual(self.browser.act.call_count, 1)

    def test_that_chart_does_not_resolve_to_a_recent_youtube_tab(self):
        self.browser.act.return_value = BrowserResult(
            'verified', Tab('Brave', 'profile', 'connection', 9, 12, 'youtube'))
        self.assertTrue(self.request('Open YouTube').verified)
        self.assertEqual(self.request('Go back to that chart').status, 'needs_input')
        self.assertEqual(self.browser.act.call_count, 1)
