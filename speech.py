"""One interruptible local Windows voice, with visual fallback on failure."""
from PySide6.QtCore import QObject, Signal
from PySide6.QtTextToSpeech import QTextToSpeech


class Speech(QObject):
    unavailable = Signal()
    speaking_changed = Signal(bool)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.voice = QTextToSpeech('sapi', self)
        self.voice.errorOccurred.connect(lambda *_: self.unavailable.emit())
        self.voice.stateChanged.connect(lambda _state: self.speaking_changed.emit(self.speaking))

    @property
    def speaking(self):
        return self.voice.state() in (QTextToSpeech.Speaking, QTextToSpeech.Paused)

    def say(self, text):
        self.stop()
        if self.voice.state() == QTextToSpeech.Error:
            self.unavailable.emit()
            return
        self.voice.say(text)

    def stop(self):
        self.voice.stop(QTextToSpeech.BoundaryHint.Immediate)
