"""Resolve each request before a platform adapter can act."""
from dataclasses import dataclass
import re
from threading import Lock
import time

from commands import Outcome, run_command


SITE_RULES = {
    'tradingview': ('TradingView', 'Chrome'),
    'youtube': ('YouTube', 'Brave'),
}
SITE = re.compile(
    r'(?:please\s+)?(open|launch|start|focus|show)\s+(tradingview|youtube)'
    r'(?:\s+(?:in|via|through)\s+([a-z]+))?', re.IGNORECASE)
FOLLOW_UP = re.compile(r'(?:please\s+)?(?:go back to|focus|show)\s+that (chart|tab)', re.IGNORECASE)


@dataclass(frozen=True)
class Tab:
    browser: str
    profile: str
    connection: str
    window: int
    id: int
    site: str
    location: str = ''


@dataclass(frozen=True)
class BrowserResult:
    status: str
    tab: Tab | None = None


class Assistant:
    def __init__(self, browser, clock=time.monotonic, planner=None):
        self.browser = browser
        self.clock = clock
        self.recent = {}
        self.planner = planner
        self.proposal = None
        self.generation = 0
        self.lock = Lock()

    def clear(self):
        with self.lock:
            self.generation += 1
            self.recent.clear()
            self.proposal = None

    def run(self, text, desktop_factory, cancelled):
        if cancelled.is_set():
            return Outcome('cancelled', 'Task cancelled before dispatch.')
        if not isinstance(text, str) or len(text) > 256 or '\n' in text or '\r' in text:
            return Outcome('unsupported', 'Use one short request.')
        phrase = text.strip().removesuffix('.').removesuffix('!').removesuffix('?')
        with self.lock:
            generation = self.generation
            pending, self.proposal = self.proposal, None
            recent = self.recent.copy()
        if phrase.casefold() in ('yes', 'confirm'):
            if pending is None or self.clock() - pending[1] >= 30:
                return Outcome('needs_input', 'There is no current proposal to confirm.')
            phrase = pending[0]
        follow_up = FOLLOW_UP.fullmatch(phrase)
        if follow_up:
            entry = recent.get(follow_up[1].casefold())
            if entry is None or self.clock() - entry[1] >= 1800:
                return Outcome('needs_input', 'Which tab? Open the site in Jarvis first.')
            tab = entry[0]
            return self.browser_action(tab.site, False, tab, cancelled, generation)
        match = SITE.fullmatch(phrase)
        if match:
            verb, site, browser = match.groups()
            site = site.casefold()
            label, preferred = SITE_RULES[site]
            if browser and browser.casefold() != preferred.casefold():
                return Outcome('needs_input', f'{label} is set to use {preferred}.')
            return self.browser_action(site, verb.casefold() in ('open', 'launch', 'start'), None, cancelled, generation)
        if re.match(r'(?:please\s+)?(?:open|launch|start|focus|show)\s+(?:tradingview|youtube)\b',
                    phrase, re.IGNORECASE):
            return Outcome('unsupported', 'Give one browser request at a time.')
        if re.match(r'(?:please\s+)?(?:open|launch|start|focus)\s+', phrase, re.IGNORECASE):
            return run_command(text, desktop_factory(), cancelled)
        if self.planner:
            proposed = self.planner.propose(phrase)
            with self.lock:
                if cancelled.is_set() or generation != self.generation:
                    return Outcome('cancelled', 'Task cancelled before dispatch.')
                if proposed:
                    self.proposal = (proposed, self.clock())
                    return Outcome('needs_input', f'Did you mean “{proposed}”? Say “Confirm” to continue.')
        return Outcome('unsupported', 'Try one request such as “Open Calculator” or “Open TradingView”.')

    def browser_action(self, site, can_open, previous, cancelled, generation):
        label, browser = SITE_RULES[site]
        result = self.browser.act(cancelled, browser, site, can_open, previous)
        with self.lock:
            if cancelled.is_set() or generation != self.generation:
                return Outcome('cancelled', 'Task cancelled. An already dispatched action may have occurred.')
            if result.status == 'verified' and result.tab is not None:
                entry = (result.tab, self.clock())
                self.recent['tab'] = entry
                if site == 'tradingview':
                    self.recent['chart'] = entry
                return Outcome('completed', f'{label} is active in {browser}.', True)
        messages = {
            'disconnected': ('needs_input', f'Connect the Jarvis extension in your selected {browser} profile.'),
            'ambiguous': ('needs_input', f'Multiple {label} tabs are open. Close the extra tabs in {browser} and try again.'),
            'stale': ('needs_input', f'That tab is no longer available. Say “Open {label}” to find or open it again.'),
            'missing': ('needs_input', f'I found no open {label} tab in {browser}.'),
            'unknown': ('unknown', f'I could not verify {label} as the active tab in {browser}.'),
        }
        status, message = messages.get(result.status, messages['unknown'])
        return Outcome(status, message)
