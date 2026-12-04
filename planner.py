"""Optional loopback interpretation. The model only proposes a fixed intent."""
import json
from urllib.request import Request, ProxyHandler, HTTPRedirectHandler, build_opener


PROPOSALS = {
    'open_tradingview': 'Open TradingView in Chrome',
    'focus_tradingview': 'Focus TradingView in Chrome',
    'open_youtube': 'Open YouTube in Brave',
    'focus_youtube': 'Focus YouTube in Brave',
    'focus_recent_tab': 'Go back to that tab',
}


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *_args, **_kwargs):
        return None


class LocalPlanner:
    def __init__(self, model):
        self.model = model
        self.http = build_opener(ProxyHandler({}), NoRedirect())

    def propose(self, text):
        allowed = [*PROPOSALS, 'unsupported']
        body = json.dumps({
            'model': self.model,
            'stream': False,
            'system': ('Classify exactly one requested browser action. Use unsupported for negation, '
                       'questions, multiple actions, unsupported browsers, or ambiguous intent.'),
            'prompt': text,
            'format': {'type': 'object', 'properties': {'intent': {'enum': allowed}},
                       'required': ['intent'], 'additionalProperties': False},
            'options': {'temperature': 0, 'num_predict': 64},
        }).encode()
        request = Request('http://127.0.0.1:11434/api/generate', data=body,
                          headers={'Content-Type': 'application/json'})
        try:
            with self.http.open(request, timeout=8) as reply:
                envelope = json.loads(reply.read(32768))
            result = json.loads(envelope['response'])
            return PROPOSALS.get(result['intent'])
        except (OSError, ValueError, KeyError, TypeError):
            return None
