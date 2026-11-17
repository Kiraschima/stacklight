"""Download official product marks for the Stacklight catalog.

Logos are used only to identify the products in reviews and comparisons.
All names and marks belong to their respective owners. Files are stored
locally so the site has no third-party image requests at runtime.

Usage:
    python scripts/fetch_logos.py [--force] [--size 256]

Requires Pillow. The script writes ``assets/logos/<slug>.png``.
"""
from __future__ import annotations

import argparse
import io
import json
import time
import urllib.parse
import urllib.request
from pathlib import Path
from urllib.parse import urlsplit

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
TOOLS_PATH = ROOT / "content" / "tools.json"
OUT = ROOT / "assets" / "logos"
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0 Safari/537.36"
)
FAVICON_URL = "https://www.google.com/s2/favicons?domain={domain}&sz={size}"

# Some products publish the best icon on a product or account subdomain.
DOMAIN_OVERRIDES = {
    "chatgpt": "chatgpt.com",
    "grammarly": "account.grammarly.com",
    "heygen": "app.heygen.com",
    "intercom": "developers.intercom.com",
    "n8n": "docs.n8n.io",
}

# Direct source for marks that are not available through the favicon service.
# Kandinsky: official Sber mark, mirrored by Wikimedia Commons (480x480).
URL_OVERRIDES = {
    "kandinsky": "https://upload.wikimedia.org/wikipedia/commons/0/0c/Kandinsky_logo.png",
}


def domain_for(tool: dict) -> str:
    slug = str(tool["slug"])
    if slug in DOMAIN_OVERRIDES:
        return DOMAIN_OVERRIDES[slug]
    return urlsplit(str(tool["website"])).netloc


def download(url: str, timeout: int = 30) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return response.read()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--force", action="store_true", help="re-download every logo")
    parser.add_argument("--size", type=int, default=256, help="requested icon size in pixels")
    args = parser.parse_args()

    tools = json.loads(TOOLS_PATH.read_text(encoding="utf-8"))
    OUT.mkdir(parents=True, exist_ok=True)
    downloaded = skipped = 0
    errors: list[str] = []

    for tool in tools:
        slug = str(tool["slug"])
        path = OUT / f"{slug}.png"
        if path.exists() and not args.force:
            skipped += 1
            continue
        domain = domain_for(tool)
        url = URL_OVERRIDES.get(slug) or FAVICON_URL.format(domain=urllib.parse.quote(domain), size=args.size)
        try:
            data = download(url)
            image = Image.open(io.BytesIO(data))
            image.load()
            image = image.convert("RGBA")
            image.thumbnail((args.size, args.size), Image.LANCZOS)
            image.save(path, format="PNG", optimize=True)
            source = domain if slug not in URL_OVERRIDES else "direct source"
            print(f"  {slug:14} {source:28} {image.width}x{image.height}")
            downloaded += 1
        except Exception as exc:  # noqa: BLE001 - report and continue with the rest
            errors.append(f"{slug}: {exc}")
            print(f"  {slug:14} ERROR {exc}")
        time.sleep(0.2)

    print(f"logos: downloaded {downloaded} | skipped {skipped} | errors {len(errors)}")
    for error in errors:
        print(f"  - {error}")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
