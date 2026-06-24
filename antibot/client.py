"""
antibot.client — an HTTP client that looks like a real browser.

Plain `requests`/`urllib` advertise a Python TLS + HTTP/2 fingerprint that anti-bot
front-ends (Cloudflare, Akamai, DataDome, PerimeterX) flag instantly — *before* your
User-Agent header is even read. `curl_cffi` fixes this by performing the TLS/JA3 and
HTTP/2 handshake of a real browser build.

This wraps curl_cffi with sane retries, exponential backoff, optional rate limiting
and a robots.txt courtesy check. If curl_cffi is not installed it degrades to the
stdlib (no impersonation) so examples still run instead of crashing.
"""
from __future__ import annotations

import json
import random
import time
import urllib.request
from typing import Any, Optional

from .politeness import RateLimiter, robots_allowed

try:
    from curl_cffi import requests as _cffi  # type: ignore
    _HAS_CFFI = True
except Exception:  # pragma: no cover - depends on the environment
    _cffi = None
    _HAS_CFFI = False

# A recent, widely-deployed desktop Chrome. Keep this current — stale builds get flagged.
DEFAULT_IMPERSONATE = "chrome124"

DEFAULT_HEADERS = {
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
    "Sec-Fetch-Dest": "document",
    "Sec-Fetch-Mode": "navigate",
}


class ImpersonatingClient:
    """A small, polite, browser-fingerprint HTTP client.

    Example
    -------
    >>> with ImpersonatingClient() as c:
    ...     data = c.get_json("https://example.com/api.json")
    """

    def __init__(
        self,
        impersonate: str = DEFAULT_IMPERSONATE,
        timeout: int = 20,
        retries: int = 3,
        backoff: float = 0.6,
        headers: Optional[dict] = None,
        rate_limiter: Optional[RateLimiter] = None,
        respect_robots: bool = False,
        user_agent: str = "antibot-cookbook (+research)",
    ):
        self.impersonate = impersonate
        self.timeout = timeout
        self.retries = retries
        self.backoff = backoff
        self.headers = {**DEFAULT_HEADERS, **(headers or {})}
        self.rate_limiter = rate_limiter
        self.respect_robots = respect_robots
        self.user_agent = user_agent
        self._session = _cffi.Session() if _HAS_CFFI else None

    @property
    def impersonating(self) -> bool:
        """True if curl_cffi is available and real impersonation is active."""
        return _HAS_CFFI

    def get(self, url: str, **kwargs):
        if self.respect_robots and not robots_allowed(url, self.user_agent):
            raise PermissionError(f"robots.txt disallows {url}")
        last_error: Optional[Exception] = None
        for attempt in range(1, self.retries + 1):
            if self.rate_limiter:
                self.rate_limiter.acquire()
            try:
                return self._raw_get(url, **kwargs)
            except Exception as exc:
                last_error = exc
                if attempt == self.retries:
                    break
                time.sleep(self.backoff * (2 ** (attempt - 1)) + random.uniform(0, 0.3))
        raise last_error  # type: ignore[misc]

    def _raw_get(self, url: str, **kwargs):
        headers = {**self.headers, **kwargs.pop("headers", {})}
        if _HAS_CFFI:
            r = self._session.get(
                url, impersonate=self.impersonate, headers=headers,
                timeout=self.timeout, **kwargs,
            )
            r.raise_for_status()
            return r
        # stdlib fallback — no impersonation, best effort
        req = urllib.request.Request(url, headers={**headers, "User-Agent": self.user_agent})
        with urllib.request.urlopen(req, timeout=self.timeout) as resp:  # noqa: S310
            return _StdlibResponse(resp.status, resp.read(), dict(resp.headers))

    def get_json(self, url: str, **kwargs) -> Any:
        r = self.get(url, **kwargs)
        if hasattr(r, "json"):
            return r.json()
        return json.loads(r.content.decode("utf-8", "replace"))

    def close(self) -> None:
        if self._session is not None:
            self._session.close()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()


class _StdlibResponse:
    """Minimal response shim so the stdlib path matches the curl_cffi response surface."""

    def __init__(self, status: int, content: bytes, headers: dict):
        self.status_code = status
        self.content = content
        self.headers = headers
        self.text = content.decode("utf-8", "replace")

    def json(self) -> Any:
        return json.loads(self.text)

    def raise_for_status(self) -> None:
        if self.status_code >= 400:
            raise RuntimeError(f"HTTP {self.status_code}")
