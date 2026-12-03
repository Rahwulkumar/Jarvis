import unittest

from routing import FinalTranscripts


class RoutingTests(unittest.TestCase):
    def setUp(self):
        self.pastes = []
        self.commands = []
        self.router = FinalTranscripts(
            lambda text, target: self.pastes.append((text, target)),
            self.commands.append,
        )

    def test_command_final_never_enters_dictation_and_runs_once(self):
        turn = self.router.begin('command', 123)
        self.router.deliver('Open Calculator', turn)
        self.router.deliver('Open Calculator', turn)
        self.assertEqual(self.commands, ['Open Calculator'])
        self.assertEqual(self.pastes, [])

    def test_dictation_preserves_text_and_original_foreground(self):
        turn = self.router.begin('dictation', 123)
        self.router.deliver('hello world', turn)
        self.assertEqual(self.pastes, [('hello world', 123)])
        self.assertEqual(self.commands, [])

    def test_cancelled_or_superseded_turn_has_no_effect(self):
        old = self.router.begin('dictation', 123)
        self.router.cancel()
        new = self.router.begin('command', 456)
        self.router.deliver('old private text', old)
        self.router.deliver('Open Calculator', new)
        self.assertEqual(self.pastes, [])
        self.assertEqual(self.commands, ['Open Calculator'])

    def test_cancelled_command_has_no_effect(self):
        turn = self.router.begin('command', 123)
        self.router.cancel()
        self.router.deliver('Open Calculator', turn)
        self.assertEqual(self.commands, [])


if __name__ == '__main__':
    unittest.main()
