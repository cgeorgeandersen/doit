"""One small, polite JSON client: identifies itself, waits between calls, retries a little."""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.request

AGENT = "surplus-deals/0.1 (personal deal finder)"


def request(url: str, *, body: dict | None = None, headers: dict | None = None, tries: int = 3) -> bytes:
    data = None if body is None else json.dumps(body).encode()
    head = {"User-Agent": AGENT, "Accept": "application/json", **(headers or {})}
    if data:
        head["Content-Type"] = "application/json"
    for attempt in range(1, tries + 1):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, data, head), timeout=60) as reply:
                return reply.read()
        except urllib.error.HTTPError as error:
            # A refusal is an answer. Only a busy or broken server is worth asking again.
            if error.code not in (429, 500, 502, 503, 504) or attempt == tries:
                raise
        except (urllib.error.URLError, TimeoutError):
            if attempt == tries:
                raise
        time.sleep(2**attempt)
    raise AssertionError("unreachable")


def get_json(url: str, **options):
    return json.loads(request(url, **options))
