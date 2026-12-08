"""Smoke-test the Stacklight PHP API without creating real records.

By default the script sends only requests that the API rejects before writing:
wrong method, wrong content type, honeypot spam and invalid fields. Use
``--rate-limit`` to additionally check the limiter on a staging copy.
Use ``--mail-log`` with a disposable local database and log mail transport
to verify the subscription lifecycle. Add ``--single-opt-in`` if double opt-in
is disabled, and ``--metrics-db`` to check the stored aggregate counts.

Usage:
    python scripts/test_api.py http://127.0.0.1:8080
    python scripts/test_api.py https://stacklight.by --rate-limit
"""
from __future__ import annotations

import argparse
import json
import sqlite3
import sys
import urllib.error
import urllib.request
import uuid
from contextlib import closing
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
    origin: str | None = None,
    timeout: float = 15.0,
) -> tuple[int, str]:
    url = base.rstrip("/") + path
    headers = {"Accept": "application/json", "User-Agent": "Stacklight-API-Test/1.0"}
    if body is not None:
        headers["Content-Type"] = content_type
    if origin is not None:
        headers["Origin"] = origin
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
    parser.add_argument("--single-opt-in", action="store_true", help="expect immediate subscription acceptance")
    parser.add_argument("--metrics-db", type=Path, help="SQLite database from a disposable local API")
    parser.add_argument("--timeout", type=float, default=15.0)
    args = parser.parse_args()
    base_url = urlsplit(args.base)
    if (args.mail_log or args.metrics_db) and base_url.hostname not in ("127.0.0.1", "::1", "localhost"):
        parser.error("--mail-log and --metrics-db require a local API")
    if args.single_opt_in and not args.mail_log:
        parser.error("--single-opt-in requires --mail-log")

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

    def metric_totals() -> dict[str, int]:
        with closing(sqlite3.connect(args.metrics_db.resolve().as_uri() + "?mode=ro", uri=True)) as db:
            return dict(db.execute("SELECT event, SUM(count) FROM daily_metrics GROUP BY event"))

    before = None
    if args.metrics_db:
        status, _ = request(args.base, "/api/metrics.php", timeout=args.timeout)
        check("metrics: GET rejected", status == 405, f"status={status}")
        same_origin = f"{base_url.scheme}://{base_url.netloc}"
        different_scheme = "https" if base_url.scheme == "http" else "http"
        status, _ = request(
            args.base, "/api/metrics.php", method="POST",
            body=json_body({"event": "quiz_complete"}),
            origin=f"{different_scheme}://{base_url.netloc}", timeout=args.timeout,
        )
        check("metrics: different origin rejected", status == 403, f"status={status}")

        for payload in ({"event": "signup_confirmed"}, {"event": "search_no_results", "query": "example"}):
            status, _ = request(
                args.base, "/api/metrics.php", method="POST",
                body=json_body(payload), origin=same_origin, timeout=args.timeout,
            )
            check(f"metrics: rejected payload {payload}", status == 422, f"status={status}")

        try:
            before = metric_totals()
        except sqlite3.OperationalError as error:
            check("metrics: aggregate table is available", False, str(error))
        for event in ("quiz_complete", "quiz_complete", "quiz_tool_click", "search_no_results"):
            status, text = request(
                args.base, "/api/metrics.php", method="POST",
                body=json_body({"event": event}), origin=same_origin, timeout=args.timeout,
            )
            check(f"metrics: accepts {event}", status == 200 and '"ok":true' in text.replace(" ", ""), f"status={status}")
        if before is not None:
            expected = before.copy()
            for event, total in {"quiz_complete": 2, "quiz_tool_click": 1, "search_no_results": 1}.items():
                expected[event] = expected.get(event, 0) + total
            check("metrics: only accepted events add to aggregate totals", metric_totals() == expected)

    if args.mail_log:
        confirmation_total = metric_totals().get("signup_confirmed", 0) if before is not None else None
        email = f"stacklight-test-{uuid.uuid4().hex}@example.test"

        def messages() -> list[dict]:
            if not args.mail_log.is_file():
                return []
            entries = (json.loads(line) for line in args.mail_log.read_text(encoding="utf-8").splitlines())
            return [entry for entry in entries if entry.get("to") == email]

        expected_status = "subscribed" if args.single_opt_in else "pending"
        for _ in range(2):
            status, body = request(
                args.base, "/api/subscribe.php", method="POST",
                body=json_body({"email": email, "elapsed_ms": 2000}), timeout=args.timeout,
            )
            check(f"subscribe: returns {expected_status} for a request or retry", status == 200 and f'"{expected_status}"' in body)
        mail = messages()
        if args.single_opt_in:
            check("subscribe: accepted signup and retry send one welcome email", len(mail) == 1)
            if confirmation_total is not None:
                check("metrics: immediately accepted signup counts once", metric_totals().get("signup_confirmed", 0) == confirmation_total + 1)
        else:
            check("subscribe: sends a single confirmation email during cooldown", len(mail) == 1)
        if not args.single_opt_in and confirmation_total is not None:
            check("metrics: pending subscription does not count", metric_totals().get("signup_confirmed", 0) == confirmation_total)

        if mail and not args.single_opt_in:
            confirm = next(
                (urlsplit(word) for word in mail[0]["text"].split() if "/api/confirm.php?" in word),
                None,
            )
            check("subscribe: confirmation link is included", confirm is not None)
            if confirm is not None:
                status, body = request(args.base, f"{confirm.path}?{confirm.query}", timeout=args.timeout)
                check("confirm: GET displays a form without sending mail", status == 200 and '<form method="post"' in body and len(messages()) == 1)
                if confirmation_total is not None:
                    check("metrics: viewing the confirmation page does not count", metric_totals().get("signup_confirmed", 0) == confirmation_total)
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
                if confirmation_total is not None:
                    check("metrics: accepted confirmation counts once", metric_totals().get("signup_confirmed", 0) == confirmation_total + 1)

        if mail:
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
