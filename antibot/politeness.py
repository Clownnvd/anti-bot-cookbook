"""
antibot.politeness — be a good citizen.

Impersonation is for surviving *fingerprint* blocks, not for hammering a host. A
token-bucket rate limiter and a cached robots.txt check keep your collector polite,
which is both the ethical default and the most reliable way to avoid bans.
"""
from __future__ import annotations

import threading
import time
import urllib.robotparser
from urllib.parse import urlparse


class RateLimiter:
    """Token bucket: at most `rate` requests/sec, with a small burst allowance.

    Thread-safe; `acquire()` blocks just long enough to stay under the limit.
    """

    def __init__(self, rate: float = 2.0, burst: int = 4):
        self.rate = float(rate)
        self.capacity = float(burst)
        self._tokens = float(burst)
        self._last = time.monotonic()
        self._lock = threading.Lock()

    def acquire(self, tokens: float = 1.0) -> None:
        with self._lock:
            while True:
                now = time.monotonic()
                self._tokens = min(self.capacity, self._tokens + (now - self._last) * self.rate)
                self._last = now
                if self._tokens >= tokens:
                    self._tokens -= tokens
                    return
                time.sleep((tokens - self._tokens) / self.rate)


_ROBOTS_CACHE: dict = {}


def robots_allowed(url: str, user_agent: str = "*") -> bool:
    """Check robots.txt for `url`. Fails OPEN (returns True) if robots can't be read,
    so a missing/broken robots file never silently halts your job — but a present
    `Disallow` is respected."""
    parts = urlparse(url)
    root = f"{parts.scheme}://{parts.netloc}"
    rp = _ROBOTS_CACHE.get(root, "unset")
    if rp == "unset":
        parser = urllib.robotparser.RobotFileParser()
        parser.set_url(f"{root}/robots.txt")
        try:
            parser.read()
        except Exception:
            parser = None  # unreadable -> fail open
        _ROBOTS_CACHE[root] = parser
        rp = parser
    if rp is None:
        return True
    return rp.can_fetch(user_agent, url)
