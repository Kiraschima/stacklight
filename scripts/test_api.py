"""Smoke-test the Stacklight PHP API without creating real records.

By default the script sends only requests that the API rejects before writing:
wrong method, wrong content type, honeypot spam and invalid fields. Use
``--rate-limit`` to additionally check the limiter on a staging copy.
Use ``--mail-log`` with a disposable local database and log mail transport
to verify the subscription lifecycle.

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
import uuid
from pathlib import Path
from urllib.parse import urlencode, urlsplit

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
    parser.add_argument("--mail-log", type=Path, help="mail.log from a disposable local API")
    parser.add_argument("--timeout", type=float, default=15.0)
    args = parser.parse_args()
    if args.mail_log and urlsplit(args.base).hostname not in ("127.0.0.1", "::1", "localhost"):
        parser.error("--mail-log requires a local API")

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

    status, text = request(args.base, "/api/unsubscribe.php?token=invalid", timeout=args.timeout)
    check("unsubscribe: invalid token rejected", status == 400, f"status={status} body={text[:200]}")

    status, text = request(args.base, "/api/backup.php?key=test", timeout=args.timeout)
    check("backup: query key not accepted", status in (403, 404), f"status={status} body={text[:200]}")

    status, text = request(args.base, "/api/cron.php?key=test", timeout=args.timeout)
    check("cron: query key not accepted", status == 403, f"status={status} body={text[:200]}")

    if args.mail_log:
        email = f"stacklight-test-{uuid.uuid4().hex}@example.test"

        def messages() -> list[dict]:
            if not args.mail_log.is_file():
                return []
            entries = (json.loads(line) for line in args.mail_log.read_text(encoding="utf-8").splitlines())
            return [entry for entry in entries if entry.get("to") == email]

        for _ in range(2):
            status, body = request(
                args.base, "/api/subscribe.php", method="POST",
                body=json_body({"email": email, "elapsed_ms": 2000}), timeout=args.timeout,
            )
            check("subscribe: returns pending for a request or retry", status == 200 and '"pending"' in body)
        mail = messages()
        check("subscribe: sends a single confirmation email during cooldown", len(mail) == 1)

        if mail:
            confirm = next(
                (urlsplit(word) for word in mail[0]["text"].split() if "/api/confirm.php?" in word),
                None,
            )
            check("subscribe: confirmation link is included", confirm is not None)
            if confirm is not None:
                status, body = request(args.base, f"{confirm.path}?{confirm.query}", timeout=args.timeout)
                check("confirm: GET displays a form without sending mail", status == 200 and '<form method="post"' in body and len(messages()) == 1)
                status, _ = request(
                    args.base, confirm.path, method="POST", body=confirm.query.encode("ascii"),
                    content_type="application/x-www-form-urlencoded", timeout=args.timeout,
                )
                check("confirm: POST sends the welcome email", status == 200 and len(messages()) == 2)
                status, _ = request(
                    args.base, confirm.path, method="POST", body=confirm.query.encode("ascii"),
                    content_type="application/x-www-form-urlencoded", timeout=args.timeout,
                )
                check("confirm: resubmission does not resend the welcome email", status == 200 and len(messages()) == 2)

            unsubscribe = urlsplit(mail[0]["unsubscribe"])
            status, body = request(args.base, f"{unsubscribe.path}?{unsubscribe.query}", timeout=args.timeout)
            check("unsubscribe: GET displays a form", status == 200 and '<form method="post"' in body)
            status, body = request(
                args.base, f"{unsubscribe.path}?{unsubscribe.query}", method="POST",
                body=urlencode({"List-Unsubscribe": "One-Click"}).encode("ascii"),
                content_type="application/x-www-form-urlencoded", timeout=args.timeout,
            )
            check("unsubscribe: one-click POST succeeds", status == 200 and "Вы отписаны" in body)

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
