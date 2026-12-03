import unittest

from windows_apps import WindowsDesktop


TARGET = 'fixture.editor!App'


class User32:
    def __init__(self):
        self.foreground = 2
        self.activations = []

    def EnumWindows(self, callback, unused):
        for window in (1, 2):
            if not callback(window, 0):
                return 0
        return 1

    def IsWindowVisible(self, window):
        return window in (1, 2, 3)

    def GetWindowThreadProcessId(self, window, pid):
        pid._obj.value = 20 if window == 2 else 10

    def EnumChildWindows(self, window, callback, unused):
        if window == 2:
            callback(3, 0)
        return 1

    def GetForegroundWindow(self):
        return self.foreground

    def IsIconic(self, window):
        return False

    def SetForegroundWindow(self, window):
        self.activations.append(window)
        self.foreground = window
        return 1


class Kernel32:
    def OpenProcess(self, access, inherit, pid):
        return pid

    def CloseHandle(self, handle):
        pass

    def GetApplicationUserModelId(self, process, length, buffer):
        if process == 20:
            return 15703
        length._obj.value = len(TARGET) + 1
        if buffer is None:
            return 122
        buffer.value = TARGET
        return 0


class Dwm:
    fail = False

    def DwmGetWindowAttribute(self, window, attribute, value, size):
        if self.fail:
            return -1
        value._obj.value = 2 if window == 1 else 0
        return 0


class WindowTests(unittest.TestCase):
    def setUp(self):
        self.desktop = object.__new__(WindowsDesktop)
        self.desktop.user = User32()
        self.desktop.kernel = Kernel32()
        self.desktop.dwm = Dwm()
        self.desktop.callback_type = lambda callback: callback

    def test_cloaked_background_window_is_not_an_open_or_ambiguous_target(self):
        self.assertEqual(self.desktop.windows(TARGET), [2])

    def test_visible_host_is_verified_through_its_app_child(self):
        self.assertTrue(self.desktop.is_foreground(TARGET))

    def test_cloaked_foreground_window_cannot_count_as_visible_success(self):
        self.desktop.user.foreground = 1
        self.assertFalse(self.desktop.is_foreground(TARGET))

    def test_cloaked_window_is_rejected_again_before_activation(self):
        with self.assertRaises(OSError):
            self.desktop.activate(1, TARGET)
        self.assertEqual(self.desktop.user.activations, [])

    def test_visibility_failure_is_not_treated_as_an_empty_window_list(self):
        self.desktop.dwm.fail = True
        with self.assertRaises(OSError):
            self.desktop.windows(TARGET)


if __name__ == '__main__':
    unittest.main()
