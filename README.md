<div align="center">

# 🛡️ anti-bot-cookbook

### Resilient, *polite* HTTP data collection — the two patterns that actually matter.

Browser-grade **TLS/JA3 impersonation** so you stop getting flagged on fingerprint,
and an **N-layer fallback resolver** so no single flaky source can break you.

[![Python](https://img.shields.io/badge/python-3.9%2B-blue.svg)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![Tests](https://img.shields.io/badge/tests-offline%2C%20no%20network-success.svg)](tests/test_fallback.py)
[![Style](https://img.shields.io/badge/deps-stdlib%20core-lightgrey.svg)](pyproject.toml)
[![Ethics](https://img.shields.io/badge/use-educational%20%26%20polite-orange.svg)](DISCLAIMER.md)

</div>

---

> **TL;DR** — Most scrapers don't fail because the HTML is hard. They fail because
> (1) the request is flagged as a bot during the TLS handshake, and (2) they depend on
> one source that rate-limits or disappears. This repo is a tight, readable reference
> for both — with a pure-Python fallback engine you can drop into anything.

## Contents

- [Why this exists](#why-this-exists)
- [Install](#install)
- [Quickstart](#quickstart)
- [The fallback pattern](#the-fallback-pattern)
- [Why naive requests get blocked](#why-naive-requests-get-blocked)
- [Examples](#examples)
- [Project layout](#project-layout)
- [Ethics](#ethics--responsible-use)
- [License](#license)

## Why this exists

After shipping a fair number of small data tools, two lessons kept repeating:

1. **The block usually happens before your headers are read.** Anti-bot front-ends
   hash your TLS handshake (JA3/JA4) and HTTP/2 profile. A plain `requests` call has a
   *Python* fingerprint no browser ever sends — so it's flagged instantly, no matter
   how perfect your `User-Agent` is. You fix this at the transport layer, with
   impersonation.

2. **Never trust one source.** Every endpoint eventually rate-limits, changes its
   markup, or stops carrying the field you need. The durable answer is an ordered set
   of **fallback layers** that fill each other's gaps — with a full audit trail of what
   was tried.

This repo distills both into ~200 lines you can read in one sitting and reuse anywhere.

## Install

```bash
git clone https://github.com/Clownnvd/anti-bot-cookbook
cd anti-bot-cookbook

# Core (fallback resolver + politeness) runs on the standard library alone.
# For real TLS/JA3 browser impersonation:
pip install curl_cffi
```

## Quickstart

**A browser-fingerprint client** with retries, backoff, rate limiting and an optional
robots.txt check:

```python
from antibot import ImpersonatingClient, RateLimiter

with ImpersonatingClient(
    impersonate="chrome124",
    rate_limiter=RateLimiter(rate=2),   # ≤ 2 req/s, be polite
    respect_robots=True,
) as client:
    data = client.get_json("https://example.com/api.json")
```

**The N-layer fallback resolver** — define the same fetch several ways, resolve until
one is valid:

```python
from antibot import Layer, resolve

layers = [
    Layer("primary", fetch_from_api),                    # fast, but rate-limits
    Layer("feed",    fetch_from_feed),                   # narrow, never down
    Layer("oembed",  fetch_oembed, validate=has_title),  # public metadata
]

res = resolve(layers, "https://example.com/item/123")
if res:
    print(res.value, "via", res.source)
else:
    print("all layers failed:", [a.layer for a in res.attempts])
```

## The fallback pattern

```mermaid
flowchart LR
    Q["resolve(layers, url)"] --> L1
    L1["primary API<br/>fast · rate-limited"] -->|fail / empty| L2
    L2["CDN / feed<br/>narrow · reliable"] -->|fail / empty| L3
    L3["oEmbed<br/>public metadata"] -->|fail / empty| L4
    L4["cache / archive<br/>last resort"] -->|fail| X["Resolution(ok=False)<br/>+ full attempt trace"]
    L1 -->|valid| OK["Resolution(ok=True)"]
    L2 -->|valid| OK
    L3 -->|valid| OK
    L4 -->|valid| OK
```

- **`mode="first"`** — return the first valid result (fastest path).
- **`mode="merge"`** — run all layers and merge their fields, so layers strong at
  *different fields* combine into one complete record.
- Every layer is recorded in `res.attempts` (ok/failed, latency, error) — a real audit
  trail, not a silent try/except.

Full write-up: [`docs/the-fallback-pattern.md`](docs/the-fallback-pattern.md).

## Why naive requests get blocked

| Signal | What gives you away | Fix |
|--------|---------------------|-----|
| **TLS / JA3-JA4** | OpenSSL `ClientHello` order ≠ any browser | impersonate at transport (`curl_cffi`) |
| **HTTP/2 profile** | SETTINGS / window / pseudo-header order | comes with a good impersonation lib |
| **Headers** | lone `User-Agent`, missing `Sec-Fetch-*` | coherent browser-like header set |
| **Behaviour** | request rate, no cookies/navigation | rate-limit & stay polite |

Deep dive: [`docs/why-requests-get-blocked.md`](docs/why-requests-get-blocked.md).

## Examples

```bash
python examples/01_why_naive_requests_fail.py     # compare your TLS fingerprint to a browser's
python examples/02_layered_metadata_resolver.py   # public metadata via oEmbed → noembed → OpenGraph
python examples/03_resilient_client.py            # impersonation + rate limit + robots + retries
```

> The examples read only **public metadata** (titles, authors, thumbnails). No media
> extraction, no access-control bypass — see [Ethics](#ethics--responsible-use).

## Project layout

```
antibot/
  client.py       ImpersonatingClient — browser-fingerprint HTTP (curl_cffi)
  fallback.py     Layer + resolve()   — the N-layer resolver (pure stdlib)
  politeness.py   RateLimiter + robots_allowed()
examples/         runnable, public-metadata-only demos
docs/             the two concepts, explained
tests/            offline unit tests (no network) — python tests/test_fallback.py
```

Run the tests (no network needed):

```bash
python tests/test_fallback.py     # or: pytest
```

## Ethics & responsible use

This is an **educational** reference. It documents techniques for being treated as a
real visitor on *public* endpoints and for building resilient pipelines — **not** for
bypassing logins, paywalls, or access controls, and **not** for republishing anyone's
content. Respect `robots.txt`, Terms of Service, rate limits, and the law in your
jurisdiction. Full terms: [DISCLAIMER.md](DISCLAIMER.md).

## License

[MIT](LICENSE) — do what you want, no warranty.

---

<div align="center">

*Built by a solo maker who ships and writes about small, resilient tools.*
**If this saved you a few hours, a ⭐ helps.**

</div>
