import time
from collections import defaultdict

from flask import abort, request

_hits = defaultdict(list)


def install(app, per_minute):
    """Reject an API key's requests once it passes per_minute requests in the last 60 seconds."""

    @app.before_request
    def limit():
        key = request.headers.get("X-Api-Key", request.remote_addr)
        now = time.time()
        recent = [t for t in _hits[key] if now - t < 60]
        recent.append(now)
        _hits[key] = recent
        if len(recent) > per_minute:
            abort(429)
