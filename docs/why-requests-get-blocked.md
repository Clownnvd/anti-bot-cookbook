# Why naive requests get blocked

A request from `requests` or `urllib` is often rejected *before the server reads a
single header*. Three fingerprints give it away:

## 1. TLS fingerprint (JA3 / JA4)

During the TLS handshake the client sends a `ClientHello` listing its cipher suites,
extensions, elliptic curves, and their **order**. That ordering is characteristic of
the underlying library. Python's `ssl`/OpenSSL stack produces a `ClientHello` that no
real Chrome or Safari ever sends — anti-bot vendors (Cloudflare, Akamai, DataDome)
hash it into a **JA3/JA4** signature and match it against a denylist of known bots.

You cannot fix this with headers. You have to make the *handshake itself* look like a
browser. That is what [`curl_cffi`](https://github.com/lexiforest/curl_cffi) does: it
binds to `curl-impersonate`, which ships the exact TLS stack of real browser builds.

```python
from antibot import ImpersonatingClient
with ImpersonatingClient(impersonate="chrome124") as c:
    r = c.get("https://example.com")
```

## 2. HTTP/2 fingerprint

Over HTTP/2 the client also sends SETTINGS frames, window sizes, header-table sizes,
and a pseudo-header order. Browsers have a recognizable profile here too; the default
Python HTTP/2 clients do not. `curl-impersonate` matches the browser's HTTP/2 profile
as well, which is why impersonation has to happen at the transport layer.

## 3. Header set and order

Real browsers send a specific set of headers (`Sec-Fetch-*`, `Accept-Language`,
`sec-ch-ua`) in a specific order. A lone `User-Agent` on an otherwise bare request is
a tell. Keep a coherent, browser-like header set — but remember this is the *weakest*
signal; if your TLS/HTTP2 fingerprint is wrong, perfect headers won't save you.

## The order of leverage

1. **TLS/JA3** — biggest signal. Fix first (impersonation).
2. **HTTP/2** — comes free with a good impersonation library.
3. **Headers** — coherent browser-like set.
4. **Behaviour** — request rate, navigation patterns, cookies. Stay polite (see
   [`politeness.py`](../antibot/politeness.py)); rate is what gets you banned even
   when your fingerprint is perfect.

> Impersonation defeats **fingerprint** blocks. It does **not** defeat — and should
> not be used to defeat — login walls, paywalls, or other access controls. See the
> [DISCLAIMER](../DISCLAIMER.md).
