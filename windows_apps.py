"""Windows catalog, activation and foreground observation without title guessing."""
import ctypes
from ctypes import wintypes
import json
import os
from pathlib import Path
import re
import subprocess

from commands import InstalledApp


class WindowsDesktop:
    def __init__(self):
        self.user = ctypes.WinDLL('user32', use_last_error=True)
        self.kernel = ctypes.WinDLL('kernel32', use_last_error=True)
        self.dwm = ctypes.WinDLL('dwmapi', use_last_error=True)
        self.dwm.DwmGetWindowAttribute.argtypes = [wintypes.HWND, wintypes.DWORD,
                                                  ctypes.c_void_p, wintypes.DWORD]
        self.user.GetForegroundWindow.restype = wintypes.HWND
        self.user.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
        self.user.IsWindowVisible.argtypes = [wintypes.HWND]
        self.user.IsIconic.argtypes = [wintypes.HWND]
        self.user.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
        self.user.SetForegroundWindow.argtypes = [wintypes.HWND]
        self.callback_type = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
        self.user.EnumWindows.argtypes = [self.callback_type, wintypes.LPARAM]
        self.user.EnumChildWindows.argtypes = [wintypes.HWND, self.callback_type, wintypes.LPARAM]
        self.kernel.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
        self.kernel.OpenProcess.restype = wintypes.HANDLE
        self.kernel.CloseHandle.argtypes = [wintypes.HANDLE]
        self.kernel.GetApplicationUserModelId.argtypes = [wintypes.HANDLE,
                                                       ctypes.POINTER(wintypes.UINT), wintypes.LPWSTR]
        self.catalog = set()

    def apps(self):
        powershell = Path(os.environ['SystemRoot']) / 'System32/WindowsPowerShell/v1.0/powershell.exe'
        script = ("[Console]::OutputEncoding=[Text.UTF8Encoding]::new(); "
                  "@(Get-StartApps | Select-Object Name,AppID) | ConvertTo-Json -Compress")
        try:
            result = subprocess.run([str(powershell), '-NoProfile', '-NonInteractive', '-Command', script],
                                    capture_output=True, encoding='utf-8', check=True, timeout=15,
                                    creationflags=subprocess.CREATE_NO_WINDOW)
            rows = json.loads(result.stdout.lstrip('\ufeff'))
            if isinstance(rows, dict):
                rows = [rows]
            apps = [InstalledApp(row['Name'], row['AppID']) for row in rows
                    if isinstance(row.get('Name'), str) and isinstance(row.get('AppID'), str)]
        except (subprocess.SubprocessError, KeyError, TypeError, json.JSONDecodeError) as error:
            raise OSError('Installed app discovery unavailable') from error
        self.catalog = {app.app_id for app in apps}
        return apps

    def process_app_id(self, pid):
        process = self.kernel.OpenProcess(0x1000, False, pid)
        if not process:
            return None
        try:
            length = wintypes.UINT()
            if self.kernel.GetApplicationUserModelId(process, ctypes.byref(length), None) != 122:
                return None
            if not 1 <= length.value <= 512:
                return None
            value = ctypes.create_unicode_buffer(length.value)
            if self.kernel.GetApplicationUserModelId(process, ctypes.byref(length), value) == 0:
                return value.value
        finally:
            self.kernel.CloseHandle(process)
        return None

    def window_app_ids(self, window):
        if not window:
            return set()
        ids = set()
        def inspect(handle, _):
            pid = wintypes.DWORD()
            self.user.GetWindowThreadProcessId(handle, ctypes.byref(pid))
            identity = self.process_app_id(pid.value)
            if identity:
                ids.add(identity)
            return True
        inspect(window, 0)
        self.user.EnumChildWindows(window, self.callback_type(inspect), 0)
        return ids

    def windows(self, app_id):
        matches = []
        visibility_errors = []
        def inspect(window, _):
            if self.user.IsWindowVisible(window) and app_id in self.window_app_ids(window):
                try:
                    if self.window_is_present(window):
                        matches.append(window)
                except OSError as error:
                    visibility_errors.append(error)
                    return False
            return True
        enumerated = self.user.EnumWindows(self.callback_type(inspect), 0)
        if visibility_errors:
            raise visibility_errors[0]
        if not enumerated:
            raise OSError('Window discovery unavailable')
        return matches

    def window_is_present(self, window):
        if not window or not self.user.IsWindowVisible(window):
            return False
        cloaked = wintypes.DWORD()
        if self.dwm.DwmGetWindowAttribute(window, 14, ctypes.byref(cloaked), ctypes.sizeof(cloaked)) != 0:
            raise OSError('Window visibility unavailable')
        return not cloaked.value

    def is_foreground(self, app_id):
        window = self.user.GetForegroundWindow()
        return self.window_is_present(window) and app_id in self.window_app_ids(window)

    def activate(self, window, app_id):
        if not self.window_is_present(window) or app_id not in self.window_app_ids(window):
            raise OSError('Window identity changed')
        if self.user.IsIconic(window):
            self.user.ShowWindow(window, 9)
        self.user.SetForegroundWindow(window)

    def launch(self, app_id):
        if app_id not in self.catalog or not re.fullmatch(r'[A-Za-z0-9_.!{}-]{1,256}', app_id):
            raise ValueError('App identity is not an eligible Windows catalog entry')
        explorer = Path(os.environ['SystemRoot']) / 'explorer.exe'
        subprocess.Popen([str(explorer), 'shell:AppsFolder\\' + app_id],
                         creationflags=subprocess.CREATE_NO_WINDOW)
