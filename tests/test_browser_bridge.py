import json
import queue
import threading
import unittest
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from browser_bridge import BrowserBridge


class BrowserBridgeTests(unittest.TestCase):
    def setUp(self):
        self.bridge = BrowserBridge()
        self.bridge.start(0)
        self.addCleanup(self.bridge.close)
        self.profile = 'a' * 36
        self.connection = 'b' * 36
        self.token = self.bridge.pair_code('Chrome')

    def poll(self, result=None, token=None, profile=None, connection=None):
        data = json.dumps({
            'browser': 'Chrome', 'profile': profile or self.profile,
            'connection': connection or self.connection, 'result': result,
        }).encode()
        request = Request(f'http://127.0.0.1:{self.bridge.server.server_port}/poll',
                          headers={'Authorization': f'Bearer {token or self.token}'}, data=data)
        with urlopen(request, timeout=5) as response:
            return json.load(response)

    def test_round_trip_pairs_profile_and_dispatches_exactly_once(self):
        self.assertIsNone(self.poll())
        out = queue.Queue()
        cancel = threading.Event()
        worker = threading.Thread(target=lambda: out.put(
            self.bridge.act(cancel, 'Chrome', 'tradingview', True, None)), daemon=True)
        worker.start()
        job = self.poll()
        self.assertEqual(job['site'], 'tradingview')
        location = 'a' * 64
        self.assertIsNone(self.poll({'id': job['id'], 'status': 'verified',
                                    'window': 7, 'tab': 3, 'location': location}))
        result = out.get(timeout=1)
        self.assertEqual((result.status, result.tab.id, result.tab.location), ('verified', 3, location))
        self.assertEqual(result.tab.profile, self.profile)
        self.poll(connection='c' * 36)
        self.assertEqual(self.bridge.act(cancel, 'Chrome', 'tradingview', False, result.tab).status, 'stale')

    def test_wrong_code_and_second_profile_rejected(self):
        with self.assertRaises(HTTPError) as unauthorized:
            self.poll(token='wrong')
        self.assertEqual(unauthorized.exception.code, 403)
        self.poll()
        with self.assertRaises(HTTPError) as conflict:
            self.poll(profile='d' * 36)
        self.assertEqual(conflict.exception.code, 409)
