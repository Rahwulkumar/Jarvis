"""Authenticated loopback transport for explicitly paired browser profiles."""
from dataclasses import asdict, dataclass, field
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import hmac
import json
import re
import secrets
import threading
import time

from assistant import BrowserResult, Tab


PORT = 49435
IDENTIFIER = re.compile(r'[a-f0-9-]{36}')
RESULTS = {'verified', 'unknown', 'ambiguous', 'stale', 'missing'}


@dataclass
class Profile:
    token: str
    identity: str = ''
    generation: str = ''
    seen: float = 0


@dataclass
class Job:
    browser: str
    site: str
    can_open: bool
    previous: Tab | None
    cancelled: threading.Event
    id: str = field(default_factory=lambda: secrets.token_hex(16))
    generation: str = ''
    result: BrowserResult | None = None


class BrowserBridge:
    def __init__(self):
        self.profiles = {name: Profile(secrets.token_urlsafe(32)) for name in ('Chrome', 'Brave')}
        self.changed = threading.Condition()
        self.job = None
        self.closed = False
        self.server = None

    def start(self, port=PORT):
        bridge = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *_args):
                pass

            def do_POST(self):
                data = None
                status = 400
                try:
                    self.connection.settimeout(6)
                    length = int(self.headers.get('Content-Length', '0'))
                    origin = self.headers.get('Origin', '')
                    if (self.path == '/poll' and 0 < length <= 4096
                            and self.headers.get('Host') == f'127.0.0.1:{self.server.server_port}'
                            and (not origin or re.fullmatch(r'chrome-extension://[a-p]{32}', origin))):
                        request = json.loads(self.rfile.read(length))
                        if isinstance(request, dict):
                            status, data = bridge.poll(self.headers.get('Authorization', ''), request)
                    raw = json.dumps(data).encode()
                    self.send_response(status)
                    self.send_header('Content-Type', 'application/json')
                    self.send_header('Cache-Control', 'no-store')
                    self.send_header('Content-Length', str(len(raw)))
                    self.end_headers()
                    self.wfile.write(raw)
                except (OSError, ValueError):
                    self.close_connection = True

        self.server = ThreadingHTTPServer(('127.0.0.1', port), Handler)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def pair_code(self, browser):
        with self.changed:
            return self.profiles[browser].token

    def close(self):
        with self.changed:
            self.closed = True
            self.changed.notify_all()
        if self.server:
            self.server.shutdown()
            self.server.server_close()

    def act(self, cancelled, browser, site, can_open, previous):
        with self.changed:
            profile = self.profiles[browser]
            if cancelled.is_set():
                return BrowserResult('unknown')
            if self.closed or time.monotonic() - profile.seen > 9:
                return BrowserResult('disconnected')
            if previous and (profile.identity, profile.generation) != (previous.profile, previous.connection):
                return BrowserResult('stale')
            if self.job is not None:
                return BrowserResult('unknown')
            job = self.job = Job(browser, site, can_open, previous, cancelled)
            self.changed.notify_all()
            deadline = time.monotonic() + 14
            try:
                while not (job.result or cancelled.is_set() or self.closed):
                    remaining = deadline - time.monotonic()
                    if remaining <= 0:
                        break
                    self.changed.wait(min(remaining, 0.1))
                return job.result or BrowserResult('unknown' if job.generation else 'disconnected')
            finally:
                self.job = None
                self.changed.notify_all()

    def poll(self, auth, request):
        browser = request.get('browser')
        identity = request.get('profile')
        generation = request.get('connection')
        if not all(isinstance(value, str) and IDENTIFIER.fullmatch(value) for value in (identity, generation)):
            return 400, None
        with self.changed:
            profile = self.profiles.get(browser) if isinstance(browser, str) else None
            if not profile or not hmac.compare_digest(auth, f'Bearer {profile.token}'):
                return 403, None
            if self.closed or (profile.identity and profile.identity != identity):
                return 409, None
            profile.identity = identity
            profile.generation = generation
            profile.seen = time.monotonic()
            job = self.job
            if job and job.browser == browser and job.generation == generation:
                self.receive_result(job, profile, request.get('result'))
            self.changed.notify_all()
            deadline = time.monotonic() + 3
            while not self.closed and profile.generation == generation:
                job = self.job
                if job and job.browser == browser and not job.generation and not job.result and not job.cancelled.is_set():
                    if job.previous and job.previous.connection != generation:
                        job.result = BrowserResult('stale')
                        self.changed.notify_all()
                        return 200, None
                    job.generation = generation
                    return 200, {
                        'id': job.id, 'site': job.site, 'canOpen': job.can_open,
                        'previous': asdict(job.previous) if job.previous else None,
                    }
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    break
                self.changed.wait(remaining)
            return 200, None

    def receive_result(self, job, profile, result):
        if not isinstance(result, dict) or result.get('id') != job.id or job.result is not None:
            return
        status = result.get('status')
        if not isinstance(status, str) or status not in RESULTS:
            return
        if status != 'verified':
            job.result = BrowserResult(status)
        elif all(type(result.get(key)) is int and result[key] >= 0 for key in ('window', 'tab')):
            location = result.get('location')
            if not isinstance(location, str) or not re.fullmatch(r'[0-9a-f]{64}', location):
                return
            tab = Tab(job.browser, profile.identity, job.generation, result['window'], result['tab'], job.site, location)
            if job.previous is None or tab == job.previous:
                job.result = BrowserResult('verified', tab)
