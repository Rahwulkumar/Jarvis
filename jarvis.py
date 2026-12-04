"""Single Jarvis process with embedded Nimva capture and local Windows actions."""
from pathlib import Path
import os
import sys
import ctypes
from ctypes import wintypes
import threading

from PySide6.QtCore import QLockFile, QSettings, QSignalBlocker, QStandardPaths, QTimer, Qt, Signal
from PySide6.QtWidgets import (QApplication, QComboBox, QHBoxLayout, QLabel,
                               QLineEdit, QMessageBox, QPushButton, QVBoxLayout, QWidget)

from assistant import Assistant
from browser_bridge import BrowserBridge
from commands import Outcome
from planner import LocalPlanner
from routing import FinalTranscripts
from speech import Speech
from vendor.nimva.app import App as NimvaApp
from vendor.nimva.app import keyboard
from windows_apps import WindowsDesktop
from windows_hotkey import command_activation_hotkey


class JarvisApp(NimvaApp):
    command_done = Signal(int, object)
    capture_start = Signal(int)
    capture_stop = Signal(int)

    def __init__(self, settings=None, desktop=None, speech=None, browser=None, planner=None):
        self.purpose = 'command'
        self.hotkey_generation = 0
        self.closing = False
        self.command_running = False
        self.mute_task = False
        self.task_id = 0
        self.cancelled = threading.Event()
        super().__init__(settings=settings if settings is not None else QSettings('Jarvis', 'Voice'))
        self.events.paste.disconnect(self.paste_text)
        self.events.start.disconnect(self.hotkey_pressed)
        self.events.stop.disconnect(self.hotkey_released)
        self.capture_start.connect(self.handle_press)
        self.capture_stop.connect(self.handle_release)
        self.events.paste.connect(self.final_text)
        self.router = FinalTranscripts(self.paste_text, self.submit)
        self.desktop = desktop
        self.browser = browser if browser is not None else BrowserBridge()
        self.assistant = Assistant(self.browser, planner=planner)
        self.speech = speech if speech is not None else Speech(self)
        if isinstance(self.speech, Speech):
            self.speech.unavailable.connect(self.speech_error)
            self.speech.speaking_changed.connect(self.speaking_changed)
        self.capture_limit = QTimer(self)
        self.capture_limit.setSingleShot(True)
        self.capture_limit.timeout.connect(self.finish)
        self.progress = QTimer(self)
        self.progress.setSingleShot(True)
        self.progress.timeout.connect(self.report_progress)
        self.command_done.connect(self.completed)
        self.setWindowTitle('Jarvis listening indicator')
        self.tray.setToolTip('Jarvis · F8 · Commands')
        self.tray.contextMenu().actions()[0].setText('Jarvis · Embedded Nimva')
        self.tray.contextMenu().insertAction(self.tray.contextMenu().actions()[1],
                                            self.tray.contextMenu().addAction('Open Jarvis', self.show_panel))
        self.panel = QWidget()
        self.panel.setWindowTitle('Jarvis')
        self.panel.setMinimumWidth(440)
        layout = QVBoxLayout(self.panel)
        self.purpose_choice = QComboBox()
        self.purpose_choice.addItems(['Commands', 'Dictation'])
        self.purpose_choice.currentIndexChanged.connect(
            lambda index: self.set_purpose('command' if index == 0 else 'dictation'))
        layout.addWidget(self.purpose_choice)
        self.instructions = QLabel(self.ready_text() + '. Capture is limited to 60 seconds.')
        self.instructions.setWordWrap(True)
        layout.addWidget(self.instructions)
        self.input = QLineEdit()
        self.input.setPlaceholderText('Open Calculator or Open TradingView')
        self.input.setAccessibleName('Typed Jarvis command')
        self.input.setMaxLength(256)
        self.input.returnPressed.connect(self.submit_typed)
        layout.addWidget(self.input)
        controls = QHBoxLayout()
        for label, callback in [('Send command', self.submit_typed), ('Stop speaking', self.stop_speaking),
                                ('Cancel task', self.cancel_task), ('Quit Jarvis', self.quit_app)]:
            button = QPushButton(label)
            button.clicked.connect(callback)
            controls.addWidget(button)
        layout.addLayout(controls)
        for browser_name in ('Chrome', 'Brave'):
            pair = QPushButton(f'Pair {browser_name} profile')
            pair.clicked.connect(lambda _checked, name=browser_name: self.show_pair_code(name))
            layout.addWidget(pair)
        self.reply = QLabel('Open an installed app or a site in a connected browser.')
        self.reply.setTextFormat(Qt.PlainText)
        self.reply.setWordWrap(True)
        self.reply.setTextInteractionFlags(Qt.TextSelectableByMouse)
        layout.addWidget(self.reply)
        self.session_notifications = None
        self.capture_block_reason = 'Voice capture is disabled because Windows session notifications are unavailable.'
        self.listening_allowed = QApplication.platformName() == 'offscreen'
        if sys.platform == 'win32' and not self.listening_allowed:
            self.session_notifications = ctypes.WinDLL('wtsapi32', use_last_error=True)
            self.session_notifications.WTSRegisterSessionNotification.argtypes = [wintypes.HWND, wintypes.DWORD]
            self.session_notifications.WTSUnRegisterSessionNotification.argtypes = [wintypes.HWND]
            self.listening_allowed = bool(self.session_notifications.WTSRegisterSessionNotification(int(self.winId()), 0))
            if not self.listening_allowed:
                self.reply.setText('Session safety notifications are unavailable. Voice capture is disabled; typed commands work.')
        self.native_activation = sys.platform == 'win32' and QApplication.platformName() != 'offscreen'
        self.command_activation_ready = True
        self.configure_command_activation()

    def configure_command_activation(self):
        if not self.native_activation:
            return
        try:
            command_activation_hotkey(int(self.panel.winId()), self.purpose == 'command')
            self.command_activation_ready = True
        except OSError:
            self.command_activation_ready = False
            self.reply.setText('F8 command activation is unavailable or conflicts with another app. Typed commands and dictation remain available.')

    def ready_text(self):
        gesture = 'Press F8 to speak' if self.mode == 'toggle' else 'Hold F8 to speak'
        return f'{self.purpose.title()} · {gesture}'

    def show_pair_code(self, browser):
        if self.browser.server is None:
            QMessageBox.information(self.panel, 'Browser connection', 'The local browser connection is unavailable.')
            return
        prompt = QMessageBox(self.panel)
        prompt.setWindowTitle(f'Pair {browser} profile')
        prompt.setText('Enter this session code in the Jarvis browser extension.')
        prompt.setInformativeText(self.browser.pair_code(browser))
        prompt.setTextInteractionFlags(Qt.TextSelectableByMouse | Qt.TextSelectableByKeyboard)
        prompt.exec()

    def report_progress(self):
        if self.command_running and not self.cancelled.is_set():
            message = 'I’m still checking the result.'
            self.reply.setText(message)
            self.show_status(message)
            self.speech.say(message)

    def stop_speaking(self):
        self.mute_task = True
        self.progress.stop()
        self.speech.stop()

    def show_panel(self):
        self.panel.show()
        self.panel.raise_()
        self.panel.activateWindow()

    def begin(self):
        if self.closing:
            return
        self.speech.stop()
        if not self.listening_allowed:
            self.reply.setText(self.capture_block_reason)
            return
        if self.purpose == 'command' and not self.command_activation_ready:
            self.reply.setText('F8 command activation is unavailable. Use typed commands or select Dictation.')
            return
        if self.command_running:
            self.reply.setText('An app request is still running. Cancel it or wait for the result.')
            return
        if self.model is None:
            self.reply.setText('Speech recognition is not ready. Typed commands are still available.')
            return
        if self.purpose == 'command':
            self.show_panel()
        super().begin()
        if self.recording:
            self.capture_target = self.router.begin(self.purpose, self.capture_target)
            self.capture_limit.start(60_000)

    def finish(self):
        self.capture_limit.stop()
        super().finish()

    def change_mode(self, action):
        if not self.recording and not self.busy:
            self.invalidate_hotkeys()
        super().change_mode(action)
        self.instructions.setText(self.ready_text() + '. Capture is limited to 60 seconds.')

    def cancel_capture(self):
        self.router.cancel()
        self.capture_limit.stop()
        if self.recording:
            self.recording = False
            try:
                self.stream.stop()
            except Exception:
                self.show_error('Microphone stop failed. The current capture was discarded.')
            finally:
                try:
                    self.stream.close()
                except Exception:
                    self.listening_allowed = False
                    self.capture_block_reason = 'Microphone cleanup failed. Restart Jarvis before recording again.'
                    self.show_error('Microphone close failed. Restart Jarvis before recording again.')
                self.frames = []
                self.busy = False

    def set_purpose(self, purpose):
        if purpose not in ('command', 'dictation'):
            raise ValueError('Unknown capture purpose')
        self.invalidate_hotkeys()
        self.cancel_capture()
        self.speech.stop()
        self.purpose = purpose
        self.configure_command_activation()
        with QSignalBlocker(self.purpose_choice):
            self.purpose_choice.setCurrentIndex(0 if purpose == 'command' else 1)
        self.instructions.setText(self.ready_text() + '. Capture is limited to 60 seconds.')
        self.tray.setToolTip(f'Jarvis · F8 · {purpose.title()}')
        self.show_status(self.ready_text())

    def final_text(self, text, capture):
        if self.closing:
            return
        was_current = capture is self.router.current
        try:
            self.router.deliver(text, capture)
        finally:
            if capture is self.capture_target and not self.recording:
                self.busy = False
                if not was_current:
                    self.show_status(self.ready_text())

    def submit_typed(self):
        text = self.input.text()
        self.input.clear()
        self.submit(text)

    def submit(self, text):
        if self.closing:
            return
        if self.command_running or self.recording:
            self.reply.setText('Finish or cancel the current request first.')
            return
        self.speech.stop()
        self.command_running = True
        self.mute_task = False
        self.task_id += 1
        task_id = self.task_id
        self.cancelled = threading.Event()
        cancelled = self.cancelled
        self.reply.setText('Checking your request…')
        self.show_status('Working…')
        self.companion.set_state('transcribing')
        self.progress.start(1400)
        def execute():
            try:
                outcome = self.assistant.run(text, lambda: self.desktop if self.desktop is not None else WindowsDesktop(), cancelled)
            except Exception:
                outcome = Outcome('failed', 'Jarvis could not complete that request.')
            if not self.closing:
                self.command_done.emit(task_id, outcome)
        threading.Thread(target=execute, daemon=True).start()

    def completed(self, task_id, outcome):
        if task_id != self.task_id or self.closing:
            return
        self.command_running = False
        self.progress.stop()
        if self.cancelled.is_set():
            self.show_status(self.ready_text())
            self.reply.setText('Task cancelled. An already dispatched action may have occurred.')
            return
        self.reply.setText(outcome.message)
        self.show_status(outcome.message)
        if outcome.status in ('unknown', 'failed'):
            self.companion.set_state('error')
        if not self.mute_task:
            self.speech.say(outcome.message)

    def cancel_task(self):
        self.progress.stop()
        self.speech.stop()
        self.cancelled.set()
        self.assistant.clear()
        self.invalidate_hotkeys()
        self.cancel_capture()
        if self.listening_allowed:
            self.show_status(self.ready_text())
        self.reply.setText('Task cancelled. An already dispatched action may have occurred.')

    def speaking_changed(self, speaking):
        if self.closing or self.recording:
            return
        if speaking:
            self.show_status('Speaking…')
            self.companion.set_state('speaking')
        elif self.command_running:
            self.show_status('Working…')
            self.companion.set_state('transcribing')
        else:
            self.hide_when_idle()

    def hide_when_idle(self):
        if getattr(self, 'command_running', False) or getattr(getattr(self, 'speech', None), 'speaking', False):
            return
        super().hide_when_idle()

    def speech_error(self):
        self.reply.setText(self.reply.text() + ' Speech output is unavailable; use the visible result.')

    def invalidate_session(self):
        self.cancel_task()
        self.speech.stop()

    def invalidate_hotkeys(self):
        with self.lock:
            self.hotkey_generation += 1
            # A held key must be released before another gesture can opt in.

    def on_press(self, key):
        if key != keyboard.Key.f8:
            return
        with self.lock:
            if self.pressed or self.closing:
                return
            self.pressed = True
            generation = self.hotkey_generation
        self.capture_start.emit(generation)

    def on_release(self, key):
        if key != keyboard.Key.f8:
            return
        with self.lock:
            if not self.pressed:
                return
            self.pressed = False
            generation = self.hotkey_generation
        self.capture_stop.emit(generation)

    def handle_press(self, generation):
        if generation == self.hotkey_generation and not self.closing:
            self.hotkey_pressed()

    def handle_release(self, generation):
        if generation == self.hotkey_generation and not self.closing:
            self.hotkey_released()

    def show_status(self, status):
        if self.closing:
            return
        if self.recording and 'Listening' not in status:
            return
        if status == self.ready_text() and (self.recording or self.busy or self.command_running):
            return
        super().show_status(status)

    def nativeEvent(self, event_type, message):
        if event_type in (b'windows_generic_MSG', b'windows_dispatcher_MSG'):
            event = wintypes.MSG.from_address(int(message))
            if ((event.message == 0x02B1 and event.wParam in (2, 4, 6, 7, 11))
                    or (event.message == 0x0218 and event.wParam == 4)):
                if hasattr(self, 'router'):
                    self.invalidate_session()
        return super().nativeEvent(event_type, message)

    def shutdown(self):
        if self.closing:
            return
        self.closing = True
        self.invalidate_hotkeys()
        self.cancelled.set()
        self.cancel_capture()
        self.stop_speaking()
        self.browser.close()
        self.listener.stop()
        if self.native_activation:
            command_activation_hotkey(int(self.panel.winId()), False)
        if self.session_notifications is not None:
            self.session_notifications.WTSUnRegisterSessionNotification(int(self.winId()))

    def quit_app(self):
        self.shutdown()
        self.panel.hide()
        super().quit_app()


def main():
    app = QApplication(sys.argv)
    app.setApplicationName('Jarvis')
    app.setQuitOnLastWindowClosed(False)
    location = Path(QStandardPaths.writableLocation(QStandardPaths.AppLocalDataLocation))
    location.mkdir(parents=True, exist_ok=True)
    instance = QLockFile(str(location / 'instance.lock'))
    if not instance.tryLock(0):
        QMessageBox.information(None, 'Jarvis', 'Jarvis is already running. Open it from the system tray.')
        return 1
    model = os.environ.get('JARVIS_OLLAMA_MODEL', '').strip()
    planner = LocalPlanner(model) if model and 'cloud' not in model.casefold() else None
    browser = BrowserBridge()
    try:
        browser.start()
    except OSError:
        browser.close()
    window = JarvisApp(browser=browser, planner=planner)
    window.show_panel()
    app.aboutToQuit.connect(window.shutdown)
    return app.exec()


if __name__ == '__main__':
    raise SystemExit(main())
