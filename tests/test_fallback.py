"""
Offline unit tests for antibot.fallback — no network required.

Run with pytest:        pytest
Or standalone:          python tests/test_fallback.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from antibot.fallback import Layer, resolve  # noqa: E402


def _boom(*_args, **_kwargs):
    raise RuntimeError("layer down")


def test_first_skips_failing_and_empty_layers():
    layers = [
        Layer("dead", _boom),
        Layer("empty", lambda url: ""),
        Layer("good", lambda url: {"title": "hello", "url": url}),
    ]
    res = resolve(layers, "http://example.com")
    assert res.ok
    assert res.source == "good"
    assert res.value["title"] == "hello"
    assert [a.layer for a in res.attempts] == ["dead", "empty", "good"]
    assert res.attempts[0].error.startswith("RuntimeError")


def test_first_returns_fastest_valid():
    layers = [Layer("a", lambda: {"x": 1}), Layer("b", lambda: {"x": 2})]
    res = resolve(layers)
    assert res.source == "a" and res.value == {"x": 1}


def test_merge_fills_gaps_without_overwriting():
    layers = [
        Layer("rss", lambda url: {"title": "T", "views": None}),
        Layer("oembed", lambda url: {"title": "ignored", "author": "A", "views": 99}),
    ]
    res = resolve(layers, "u", mode="merge")
    assert res.ok
    assert res.value == {"title": "T", "author": "A", "views": 99}
    assert res.sources == ["rss", "oembed"]


def test_all_layers_fail():
    res = resolve([Layer("x", _boom), Layer("y", lambda: None)])
    assert not res.ok and res.value is None
    assert len(res.attempts) == 2


def test_per_layer_custom_validate():
    layers = [
        Layer("short", lambda: "ok", validate=lambda v: len(v) > 5),
        Layer("long", lambda: "long-enough"),
    ]
    res = resolve(layers)
    assert res.source == "long"


def test_bad_mode_raises():
    try:
        resolve([Layer("a", lambda: 1)], mode="nope")
    except ValueError:
        return
    raise AssertionError("expected ValueError for bad mode")


_TESTS = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]

if __name__ == "__main__":
    failed = 0
    for t in _TESTS:
        try:
            t()
            print(f"PASS  {t.__name__}")
        except AssertionError as e:
            failed += 1
            print(f"FAIL  {t.__name__}: {e}")
    print(f"\n{len(_TESTS) - failed}/{len(_TESTS)} passed")
    sys.exit(1 if failed else 0)
