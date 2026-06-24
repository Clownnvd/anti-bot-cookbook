"""
anti-bot-cookbook — practical, ethical techniques for resilient HTTP data collection.

Two ideas do most of the work:

  ImpersonatingClient   an HTTP client that performs a real browser's TLS/HTTP2
                        handshake (via curl_cffi), so anti-bot front-ends don't
                        flag it on fingerprint before your headers are even read.

  Layer + resolve       an ordered, testable multi-source fallback resolver: when
                        one data source is down/thin, fall through to the next.

Plus small politeness helpers (rate limiting, robots.txt) because impersonation is
for surviving fingerprint blocks, not for hammering hosts.
"""
from .client import ImpersonatingClient, DEFAULT_IMPERSONATE
from .fallback import Layer, Attempt, Resolution, resolve
from .politeness import RateLimiter, robots_allowed

__version__ = "0.1.0"
__all__ = [
    "ImpersonatingClient",
    "DEFAULT_IMPERSONATE",
    "Layer",
    "Attempt",
    "Resolution",
    "resolve",
    "RateLimiter",
    "robots_allowed",
]
