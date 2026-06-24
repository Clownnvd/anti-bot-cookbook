"""
Example 02 — resolve PUBLIC metadata for a URL through several fallback layers.

Each layer is a different *public* metadata source (oEmbed, noembed, OpenGraph tags).
We read only titles / authors / thumbnails — public metadata, no media extraction.
The point is the *pattern*: if one source is down or thin, the next fills the gaps.

This mirrors a real 4-source system (RSS -> CDN -> oEmbed -> noembed) reduced to the
parts that are safe and useful to demonstrate.

Requires network.
"""
import re
from urllib.parse import quote

from antibot import ImpersonatingClient, Layer, RateLimiter, resolve

client = ImpersonatingClient(rate_limiter=RateLimiter(rate=2, burst=3))

# Public oEmbed providers: a hostname fragment -> endpoint template.
OEMBED = {
    "youtube.com": "https://www.youtube.com/oembed?format=json&url=",
    "youtu.be": "https://www.youtube.com/oembed?format=json&url=",
    "vimeo.com": "https://vimeo.com/api/oembed.json?url=",
    "soundcloud.com": "https://soundcloud.com/oembed?format=json&url=",
    "tiktok.com": "https://www.tiktok.com/oembed?url=",  # public metadata endpoint only
}


def via_oembed(url):
    for fragment, endpoint in OEMBED.items():
        if fragment in url:
            d = client.get_json(endpoint + quote(url, safe=""))
            return {
                "title": d.get("title"),
                "author": d.get("author_name"),
                "thumbnail": d.get("thumbnail_url"),
                "provider": d.get("provider_name"),
            }
    return None


def via_noembed(url):
    d = client.get_json("https://noembed.com/embed?url=" + quote(url, safe=""))
    if d.get("error"):
        return None
    return {
        "title": d.get("title"),
        "author": d.get("author_name"),
        "thumbnail": d.get("thumbnail_url"),
        "provider": d.get("provider_name"),
    }


def via_opengraph(url):
    html = client.get(url).text

    def og(prop):
        m = re.search(
            rf'<meta[^>]+property=["\']og:{prop}["\'][^>]+content=["\']([^"\']+)',
            html, re.I,
        )
        return m.group(1) if m else None

    title = og("title")
    if not title:
        return None
    return {"title": title, "author": None, "thumbnail": og("image"), "provider": "opengraph"}


LAYERS = [
    Layer("oembed", via_oembed),
    Layer("noembed", via_noembed),
    Layer("opengraph", via_opengraph),
]


def main():
    urls = [
        "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
        "https://vimeo.com/76979871",
    ]
    for url in urls:
        res = resolve(LAYERS, url, mode="merge")
        print(f"\n{url}")
        print("  ok      :", res.ok, "| sources:", res.sources)
        if res.ok:
            for key, val in res.value.items():
                print(f"  {key:9}: {val}")
        for a in res.attempts:
            print(f"   - {a.layer:9} ok={a.ok!s:5} {a.elapsed_ms:6.0f}ms  {a.error or ''}")


if __name__ == "__main__":
    main()
