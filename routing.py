"""Consume finalized turns once, before either command or clipboard effects."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Capture:
    purpose: str
    target: int | None


class FinalTranscripts:
    def __init__(self, dictate, command):
        self.dictate = dictate
        self.command = command
        self.current = None

    def begin(self, purpose, target):
        if purpose not in ('dictation', 'command'):
            raise ValueError('Unknown capture purpose')
        self.current = Capture(purpose, target)
        return self.current

    def cancel(self):
        self.current = None

    def deliver(self, text, capture):
        # Object identity prevents a duplicate or older turn from being reused.
        if capture is not self.current or capture is None:
            return
        self.current = None
        if capture.purpose == 'dictation':
            self.dictate(text, capture.target)
        else:
            self.command(text)
