import unittest

from windows_hotkey import command_activation_hotkey


class User32:
    def __init__(self, result=1):
        self.result = result
        self.messages = []

    def SendMessageW(self, window, message, key, unused):
        self.messages.append((window, message, key, unused))
        return self.result


class HotkeyTests(unittest.TestCase):
    def test_command_activation_uses_windows_hotkey_for_owned_panel(self):
        api = User32()
        command_activation_hotkey(123, True, api)
        self.assertEqual(api.messages, [(123, 0x32, 0x77, 0)])

    def test_dictation_and_shutdown_remove_activation_binding(self):
        api = User32()
        command_activation_hotkey(123, False, api)
        self.assertEqual(api.messages, [(123, 0x32, 0, 0)])

    def test_conflicting_hotkey_is_removed_instead_of_random_activation(self):
        api = User32(2)
        with self.assertRaises(OSError):
            command_activation_hotkey(123, True, api)
        self.assertEqual(api.messages[-1], (123, 0x32, 0, 0))

    def test_registration_failure_is_reported(self):
        for result in (0, -1):
            with self.subTest(result=result), self.assertRaises(OSError):
                command_activation_hotkey(123, True, User32(result))


if __name__ == '__main__':
    unittest.main()
