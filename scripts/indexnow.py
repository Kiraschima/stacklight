"""Submit Stacklight URLs to IndexNow (Bing, Yandex and partners).

IndexNow needs a public key file at the site root. ``build.py`` writes
``docs/<indexNowKey>.txt`` from ``content/site.json``. Run this script only
after the new build is uploaded: search engines fetch the key file and pages
over HTTPS immediately.

Usage:
    python scripts/indexnow.py --dry-run
    python scripts/indexnow.py
    python scripts/indexnow.py --url https://stacklight.by/tools/qwen.html
    python scripts/indexnow.py --skip-yandex

Environment:
    STACKLIGHT_INDEXNOW_ENDPOINT  override the default IndexNow endpoint
"""
from __future__ import annotations

import argparse
import json
import sys
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DOCS = ROOT / "docs"
DEFAULT_SITE = ROOT / "content" / "site.json"
ENDPOINTS = (
    "https://api.indexnow.org/indexnow",
    "https://yandex.com/indexnow",
)
SITEMAP_NS = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}


def load_site(path: Path) -> dict:
    return json.loads(path.read_text("utf-8"))


def sitemap_urls(path: Path) -> list[str]:
    tree = ET.parse(path)
    return [
        (node.text or "").strip()
        for node in tree.findall(".//sm:url/sm:loc", SITEMAP_NS)
        if (node.text or "").strip()
    ]


def submit(endpoint: str, payload: dict, *, timeout: int = 30) -> tuple[bool, str]:
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    request = urllib.request.Request(
        endpoint,
        data=body,
        method="POST",
        headers={
            "Content-Type": "application/json; charset=utf-8",
            "User-Agent": "StacklightIndexNow/1.0 (+https://stacklight.by/)",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            text = response.read(500).decode("utf-8", "replace").strip()
            return True, f"{response.status} {response.reason}" + (f" — {text}" if text else "")
    except urllib.error.HTTPError as exc:
        text = exc.read(500).decode("utf-8", "replace").strip()
        return False, f"{exc.code} {exc.reason}" + (f" — {text}" if text else "")
    except urllib.error.URLError as exc:
        return False, f"network error: {exc.reason}"


def main() -> int:
    parser = argparse.ArgumentParser(description="Submit Stacklight URLs to IndexNow")
    parser.add_argument("--site", default=str(DEFAULT_SITE), help="path to site.json")
    parser.add_argument("--docs", default=str(DEFAULT_DOCS), help="path to the built site")
    parser.add_argument("--url", action="append", default=[], help="URL to submit (repeatable)")
    parser.add_argument("--dry-run", action="store_true", help="print URLs without sending them")
    parser.add_argument("--skip-yandex", action="store_true", help="send only to api.indexnow.org")
    parser.add_argument("--timeout", type=int, default=30)
    args = parser.parse_args()

    site = load_site(Path(args.site))
    base = str(site.get("url", "")).rstrip("/")
    key = str(site.get("indexNowKey", "")).strip()
    if not base.startswith("https://") or not key:
        print("site.json: url and indexNowKey are required", file=sys.stderr)
        return 1

    docs = Path(args.docs)
    key_file = docs / f"{key}.txt"
    if not key_file.is_file():
        print(f"missing key file: {key_file}. Run python build.py first.", file=sys.stderr)
        return 1
    if key_file.read_text("utf-8").strip() != key:
        print(f"key file does not contain indexNowKey: {key_file}", file=sys.stderr)
        return 1

    if args.url:
        urls = list(dict.fromkeys(str(url).strip() for url in args.url if str(url).strip()))
    else:
        sitemap = docs / "sitemap.xml"
        if not sitemap.is_file():
            print(f"missing sitemap: {sitemap}", file=sys.stderr)
            return 1
        urls = sitemap_urls(sitemap)

    host = urlsplit(base).netloc
    urls = [url for url in urls if urlsplit(url).netloc == host]
    if not urls:
        print(f"no URLs for host {host}", file=sys.stderr)
        return 1

    payload = {
        "host": host,
        "key": key,
        "keyLocation": f"{base}/{key}.txt",
        "urlList": urls,
    }
    print(f"IndexNow: {len(urls)} URL(s) for {host}")
    if args.dry_run:
        for url in urls[:20]:
            print(f"  {url}")
        if len(urls) > 20:
            print(f"  ... and {len(urls) - 20} more")
        print("Dry-run: nothing sent.")
        return 0

    endpoints = ENDPOINTS if not args.skip_yandex else ENDPOINTS[:1]
    failed = 0
    for endpoint in endpoints:
        ok, message = submit(endpoint, payload, timeout=args.timeout)
        print(f"{'OK' if ok else 'FAIL'} {endpoint}: {message}")
        if not ok:
            failed += 1
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
