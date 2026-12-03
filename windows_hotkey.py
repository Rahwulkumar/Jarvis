"""Let Windows activate Jarvis for command F8 without changing dictation focus."""
import ctypes
from ctypes import wintypes


def command_activation_hotkey(window, enabled, user=None):
    if user is None:
        user = ctypes.WinDLL('user32', use_last_error=True)
        user.SendMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
        user.SendMessageW.restype = wintypes.LPARAM
    result = user.SendMessageW(window, 0x0032, 0x77 if enabled else 0, 0)
    if enabled and result != 1:
        # A duplicate WM_SETHOTKEY binding activates a random window; reject it.
        user.SendMessageW(window, 0x0032, 0, 0)
        raise OSError('F8 command activation could not be registered uniquely')
