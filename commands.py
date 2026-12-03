"""Conservative app commands; Windows owns target identity and observation."""
from dataclasses import dataclass
import re
import time


@dataclass(frozen=True)
class InstalledApp:
    name: str
    app_id: str


@dataclass(frozen=True)
class Outcome:
    status: str
    message: str
    verified: bool = False


def run_command(text, desktop, cancelled, timeout=5):
    if cancelled.is_set():
        return Outcome('cancelled', 'Task cancelled before dispatch.')
    if not isinstance(text, str) or len(text) > 256 or '\n' in text or '\r' in text:
        return Outcome('unsupported', 'Use one short app command.')
    match = re.fullmatch(r'(?:please\s+)?(open|launch|start|focus)\s+(.+?)[.!?]?',
                         text.strip(), re.IGNORECASE)
    if not match:
        return Outcome('unsupported', 'Try “Open” or “Focus” followed by an installed app name.')
    verb, name = match.groups()
    try:
        candidates = [app for app in desktop.apps()
                      if app.name.casefold() == name.strip().casefold()]
        if len(candidates) != 1:
            message = ('Several installed apps have that name. Use a distinct app name.'
                       if candidates else 'I could not find that exact installed app name.')
            return Outcome('needs_input', message)
        app = candidates[0]
        windows = desktop.windows(app.app_id)
        if cancelled.is_set():
            return Outcome('cancelled', 'Task cancelled before dispatch.')
        if not desktop.is_foreground(app.app_id):
            if len(windows) > 1:
                return Outcome('needs_input', 'Several windows match. Select the window first.')
            if windows:
                desktop.activate(windows[0], app.app_id)
            elif verb.casefold() == 'focus':
                return Outcome('needs_input', 'That app has no verifiable open window.')
            else:
                desktop.launch(app.app_id)
        deadline = time.monotonic() + timeout
        while True:
            if cancelled.is_set():
                return Outcome('cancelled', 'Task cancelled. An already dispatched action may have occurred.')
            if desktop.is_foreground(app.app_id):
                return Outcome('completed', f'{app.name} is in the foreground.', True)
            if time.monotonic() >= deadline:
                return Outcome('unknown', 'The request was sent, but I could not verify the foreground app.')
            cancelled.wait(0.05)
    except (OSError, ValueError, RuntimeError):
        return Outcome('failed', 'Windows could not complete or verify that app request.')
