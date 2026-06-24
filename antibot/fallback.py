"""
antibot.fallback — ordered multi-source resolution.

The core idea: when a single data source is unreliable (rate-limited, blocked,
flaky, or simply missing a field), don't depend on it. Define an ordered list of
*layers*, each of which knows how to fetch the same logical thing a different way,
and resolve through them until you have a valid answer.

Two modes:
  - "first":  return the first layer that yields a valid result (fastest path).
  - "merge":  run every layer and merge their dict results, so layers that are
              strong at different fields fill each other's gaps.

Nothing here touches the network — you supply the fetch callables. That keeps the
pattern unit-testable offline and reusable for any target.
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any, Callable, Optional

Fetch = Callable[..., Any]
Validate = Callable[[Any], bool]


def _truthy(value: Any) -> bool:
    """Default validator: a result is 'good' if it is not None and not empty."""
    if value is None:
        return False
    if isinstance(value, (str, bytes, list, tuple, dict, set)):
        return len(value) > 0
    return True


@dataclass
class Layer:
    """One way to fetch the thing. `validate` overrides the resolver default."""
    name: str
    fetch: Fetch
    validate: Optional[Validate] = None


@dataclass
class Attempt:
    """A record of what one layer did — the audit trail you want in your logs."""
    layer: str
    ok: bool
    elapsed_ms: float
    value: Any = None
    error: Optional[str] = None


@dataclass
class Resolution:
    ok: bool
    value: Any = None
    source: Optional[str] = None                    # winning layer (first mode)
    sources: list = field(default_factory=list)     # contributing layers (merge mode)
    attempts: list = field(default_factory=list)    # full trace, in order

    def __bool__(self) -> bool:
        return self.ok


def _run(layer: Layer, validator: Validate, args, kwargs) -> Attempt:
    start = time.monotonic()
    try:
        value = layer.fetch(*args, **kwargs)
    except Exception as exc:  # one bad layer must never sink the cascade
        return Attempt(
            layer.name, False, (time.monotonic() - start) * 1000,
            error=f"{type(exc).__name__}: {exc}",
        )
    ok = bool((layer.validate or validator)(value))
    return Attempt(layer.name, ok, (time.monotonic() - start) * 1000, value=value)


def resolve(layers, *args, mode: str = "first", validate: Validate = _truthy, **kwargs) -> Resolution:
    """
    Try `layers` in order against (*args, **kwargs).

    mode="first" -> stop at the first valid result.
    mode="merge" -> run all layers; merge dict results (earlier layers win conflicts,
                    later layers fill missing/empty fields).
    """
    if mode not in ("first", "merge"):
        raise ValueError("mode must be 'first' or 'merge'")

    attempts: list = []
    merged: dict = {}
    sources: list = []

    for layer in layers:
        attempt = _run(layer, validate, args, kwargs)
        attempts.append(attempt)
        if not attempt.ok:
            continue
        if mode == "first":
            return Resolution(True, attempt.value, source=layer.name, attempts=attempts)
        if isinstance(attempt.value, dict):  # merge mode only merges dicts
            for k, v in attempt.value.items():
                if k not in merged or merged[k] in (None, "", [], {}):
                    merged[k] = v
            sources.append(layer.name)

    if mode == "merge" and merged:
        return Resolution(True, merged, sources=sources, attempts=attempts)
    return Resolution(False, attempts=attempts)
