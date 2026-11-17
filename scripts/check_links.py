"""Check local links and assets in the generated site.

Usage: python scripts/check_links.py [--docs docs]
Exit code 1 when broken references are found.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from urllib.parse import unquote, urlsplit

ATTR_RE = re.compile(r'(?:href|src)="([^"]+)"', re.IGNORECASE)
SKIP_SCHEMES = ("http", "https", "mailto", "tel", "data", "javascript", "whatsapp")


def clean_target(raw: str) -> str | None:
    raw = raw.strip()
    if not raw or raw.startswith("#"):
        return None
    parts = urlsplit(raw)
    if parts.scheme.lower() in SKIP_SCHEMES or raw.startswith("//"):
        return None
    path = unquote(parts.path)
    return path or None


def resolve(base: Path, target: str) -> Path:
    if target.startswith("/"):
        # GitHub Pages project sites are served from /stacklight/, so absolute
        # paths are not used by this project. Strip the leading slash anyway.
        return base / target.lstrip("/")
    candidate = base / target
    if target.endswith("/"):
        candidate = candidate / "index.html"
    return candidate


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--docs", default="docs")
    args = parser.parse_args()

    root = Path(args.docs).resolve()
    if not root.is_dir():
        print(f"docs directory not found: {root}")
        return 1

    missing: list[tuple[str, str]] = []
    checked = 0
    pages = sorted(root.rglob("*.html"))
    for page in pages:
        html = page.read_text(encoding="utf-8", errors="ignore")
        for raw in ATTR_RE.findall(html):
            target = clean_target(raw)
            if not target:
                continue
            checked += 1
            resolved = resolve(page.parent, target).resolve()
            try:
                exists = resolved.exists()
            except OSError:
                exists = False
            if not exists:
                missing.append((str(page.relative_to(root)), raw))

    print(f"pages: {len(pages)} | local references: {checked} | broken: {len(missing)}")
    for page, raw in missing[:50]:
        print(f"  {page} -> {raw}")
    if len(missing) > 50:
        print(f"  ... and {len(missing) - 50} more")
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
