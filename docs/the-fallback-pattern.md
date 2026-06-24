# The N-layer fallback pattern

Any single data source eventually fails you: it rate-limits, goes down, changes its
markup, or simply doesn't carry the field you need. The fix is not a better single
source — it's **never depending on one**.

## The shape

Define the same logical fetch several ways, ordered cheapest/most-reliable first:

```
resolve():
  layer 1  primary API ......... fast, complete, but rate-limited
  layer 2  CDN / feed .......... narrow but almost never down
  layer 3  oEmbed .............. public metadata, great for title/author
  layer 4  cache / archive ..... last resort, possibly stale
```

Two resolution modes cover most needs:

| Mode | Behaviour | Use when |
|------|-----------|----------|
| `first` | return the first layer that yields a valid result | layers are interchangeable; you want the fastest good answer |
| `merge` | run all layers, merge dict results, earlier wins conflicts | each layer is strong at *different fields* and you want them combined |

## Why this beats a try/except chain

- **Every attempt is recorded.** `Resolution.attempts` is an ordered audit trail
  (which layer ran, ok/failed, latency, error). That is what you actually want in a
  log when a target changes overnight.
- **One bad layer can't sink the request.** A raised exception inside a layer is
  captured as a failed `Attempt`; the cascade continues.
- **Validation is per-layer.** A layer that returns `200 OK` with an empty body is
  *not* a success. Each layer can define what "valid" means.
- **It's pure and testable.** The resolver never touches the network — you pass in
  the fetch callables — so the control flow is unit-tested offline (see
  [`tests/test_fallback.py`](../tests/test_fallback.py)).

## Minimal example

```python
from antibot import Layer, resolve

layers = [
    Layer("primary",  fetch_from_api),                  # may rate-limit
    Layer("feed",     fetch_from_feed),                 # narrow but reliable
    Layer("oembed",   fetch_oembed, validate=has_title) # public metadata
]

res = resolve(layers, "https://example.com/item/123")
if res:
    use(res.value)            # res.source tells you which layer won
else:
    log(res.attempts)         # full trace of what was tried
```

## Designing good layers

- **Order by cost and reliability**, not by completeness. A narrow source that is
  always up belongs above a rich source that rate-limits.
- **Make each layer independent.** No shared state, no "layer 2 needs layer 1's
  cookie." Independence is what makes the cascade robust.
- **Validate honestly.** The most common bug is treating a soft-failure body
  (`{"error": ...}`, empty list, captcha HTML) as success.
- **Cache the expensive layers** so a retry doesn't re-pay for them.
