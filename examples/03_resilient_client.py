"""
Example 03 — a polite, resilient client: impersonation + rate limit + robots + retries.

This is the everyday wrapper: it slows itself to a token-bucket rate, honours
robots.txt, retries with exponential backoff, and presents a browser fingerprint.

Requires network.
"""
from antibot import ImpersonatingClient, RateLimiter, robots_allowed


def main():
    url = "https://example.com/"

    print("robots allows :", robots_allowed(url, "antibot-cookbook"))

    client = ImpersonatingClient(
        rate_limiter=RateLimiter(rate=1, burst=2),
        respect_robots=True,
        retries=3,
    )
    try:
        r = client.get(url)
        print("status        :", r.status_code)
        print("bytes         :", len(r.content))
        print("impersonating :", client.impersonating)
    except Exception as exc:
        print("failed        :", exc)
    finally:
        client.close()


if __name__ == "__main__":
    main()
