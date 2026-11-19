"""Smoke-test the Stacklight PHP API without creating real records.

By default the script sends only requests that the API rejects before writing:
wrong method, wrong content type, honeypot spam and invalid fields. Use
``--rate-limit`` to additionally check the limiter on a staging copy.

Usage:
    python scripts/test_api.py http://127.0.0.1:8080
    python scripts/test_api.py https://stacklight.by --rate-limit
"""
from __future__ import annotations

import argparse
import json
import sys
import urllib.error
import urllib.request

DEFAULT_BASE = "http://127.0.0.1:8080"


def request(
    base: str,
    path: str,
    *,
    method: str = "GET",
    body: bytes | None = None,
    content_type: str = "application/json",
    timeout: float = 15.0,
) -> tuple[int, str]:
    url = base.rstrip("/") + path
    headers = {"Accept": "application/json", "User-Agent": "Stacklight-API-Test/1.0"}
    if body is not None:
        headers["Content-Type"] = content_type
    req = urllib.request.Request(url, data=body, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as response:
            return response.status, response.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read().decode("utf-8", "replace")


def json_body(value: dict) -> bytes:
    return json.dumps(value, ensure_ascii=False).encode("utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base", nargs="?", default=DEFAULT_BASE, help="site root or local PHP server")
    parser.add_argument("--rate-limit", action="store_true", help="also test the subscribe limiter")
    parser.add_argument("--timeout", type=float, default=15.0)
    args = parser.parse_args()

    failures = 0
    checks = 0

    def check(name: str, ok: bool, detail: str = "") -> None:
        nonlocal failures, checks
        checks += 1
        print(("PASS " if ok else "FAIL ") + name + (f" ({detail})" if detail and not ok else ""))
        if not ok:
            failures += 1

    status, text = request(args.base, "/api/subscribe.php", timeout=args.timeout)
    check("subscribe: GET rejected", status == 405, f"status={status} body={text[:200]}")

    status, text = request(
        args.base,
        "/api/subscribe.php",
        method="POST",
        body=b"email=test@example.com",
        content_type="application/x-www-form-urlencoded",
        timeout=args.timeout,
    )
    check("subscribe: form content type rejected", status == 415, f"status={status} body={text[:200]}")

    status, text = request(
        args.base,
        "/api/subscribe.php",
        method="POST",
        body=json_body({"email": "not-an-email", "elapsed_ms": 2000}),
        timeout=args.timeout,
    )
    check("subscribe: invalid email rejected", status == 422, f"status={status} body={text[:200]}")

    status, text = request(
        args.base,
        "/api/subscribe.php",
        method="POST",
        body=json_body({"email": "test@example.com", "website": "bot", "elapsed_ms": 2000}),
        timeout=args.timeout,
    )
    check("subscribe: honeypot accepted silently", status == 200 and '"ok":true' in text.replace(" ", ""), f"status={status} body={text[:200]}")

    status, text = request(
        args.base,
        "/api/lead.php",
        method="POST",
        body=json_body({"name": "Test", "contact": "test@example.com", "elapsed_ms": 2000}),
        timeout=args.timeout,
    )
    check(
        "lead: missing consent rejected",
        status == 422 and "consent_required" in text,
        f"status={status} body={text[:200]}",
    )

    status, text = request(
        args.base,
        "/api/lead.php",
        method="POST",
        body=json_body({"name": "", "contact": "", "consent": True, "elapsed_ms": 2000}),
        timeout=args.timeout,
    )
    check("lead: empty fields rejected", status == 422, f"status={status} body={text[:200]}")

    status, text = request(
        args.base,
        "/api/contact.php",
        method="POST",
        body=json_body({"name": "Test", "email": "bad", "message": "hello", "elapsed_ms": 2000}),
        timeout=args.timeout,
    )
    check("contact: invalid email rejected", status == 422, f"status={status} body={text[:200]}")

    status, text = request(args.base, "/api/admin.php", timeout=args.timeout)
    check("admin: reachable", status in (200, 503), f"status={status} body={text[:200]}")

    if args.rate_limit:
        got_429 = False
        for _ in range(8):
            status, text = request(
                args.base,
                "/api/subscribe.php",
                method="POST",
                body=json_body({"email": "not-an-email", "elapsed_ms": 2000}),
                timeout=args.timeout,
            )
            if status == 429:
                got_429 = True
                break
        check("subscribe: rate limit responds 429", got_429, "limiter did not trigger")

    print(f"checks: {checks} | failed: {failures}")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
