"""
Example 01 — why a naive request looks different from a browser.

We hit a public TLS-fingerprint echo service and print the JA3/JA4 fingerprint plus
negotiated HTTP version. With curl_cffi installed, the client presents a *Chrome*
fingerprint; without it, the stdlib presents a *Python* one. Anti-bot front-ends key
on exactly this, before they ever read your User-Agent.

Requires network. For real impersonation:  pip install curl_cffi
"""
from antibot import ImpersonatingClient

ECHO = "https://tls.peet.ws/api/all"  # public TLS / HTTP2 fingerprint echo service


def main():
    with ImpersonatingClient() as c:
        print("curl_cffi available :", c.impersonating)
        try:
            data = c.get_json(ECHO)
        except Exception as exc:
            print("request failed     :", exc)
            return
        tls = data.get("tls", {}) if isinstance(data, dict) else {}
        label = "chrome (impersonated)" if c.impersonating else "python stdlib"
        print(f"presenting as       : {label}")
        print("ja3_hash            :", tls.get("ja3_hash"))
        print("ja4                 :", tls.get("ja4"))
        print("http_version        :", data.get("http_version"))


if __name__ == "__main__":
    main()
