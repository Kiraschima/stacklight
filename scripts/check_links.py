"""Check local links and assets in the generated site.

Usage: python scripts/check_links.py [--docs docs]
Exit code 1 when broken references are found.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from urllib.parse import unquote, urlsplit

ATTR_RE = re.compile(r'(?:href|src)="([^"]+)"', re.IGNORECASE)
OG_IMAGE_RE = re.compile(r'<meta property="og:image" content="([^"]+)">', re.IGNORECASE)
OG_TITLE_RE = re.compile(r'<meta property="og:title" content="([^"]+)">', re.IGNORECASE)
OG_DESC_RE = re.compile(r'<meta property="og:description" content="([^"]+)">', re.IGNORECASE)
TW_CARD_RE = re.compile(r'<meta name="twitter:card" content="([^"]+)">', re.IGNORECASE)
TW_IMAGE_RE = re.compile(r'<meta name="twitter:image" content="([^"]+)">', re.IGNORECASE)
LD_RE = re.compile(r'<script type="application/ld\+json">(.*?)</script>', re.IGNORECASE | re.DOTALL)
SKIP_SCHEMES = ("http", "https", "mailto", "tel", "data", "javascript", "whatsapp")


def local_asset(root: Path, raw: str) -> Path | None:
    """Map an absolute or relative social image URL to a file under docs."""
    parts = urlsplit(raw)
    path = unquote(parts.path).lstrip("/")
    if not path:
        return None
    if path.startswith("stacklight/"):
        path = path[len("stacklight/"):]
    return (root / path).resolve()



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
    social_problems: list[tuple[str, str]] = []
    schema_problems: list[tuple[str, str]] = []
    checked = 0
    cards = 0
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

        rel = str(page.relative_to(root))
        og_images = OG_IMAGE_RE.findall(html)
        if not og_images:
            social_problems.append((rel, "нет og:image"))
        for raw in og_images:
            cards += 1
            asset = local_asset(root, raw)
            if not asset or not asset.exists():
                social_problems.append((rel, f"og:image не найден: {raw}"))
        if not OG_TITLE_RE.search(html):
            social_problems.append((rel, "нет og:title"))
        if not OG_DESC_RE.search(html):
            social_problems.append((rel, "нет og:description"))
        if not TW_CARD_RE.search(html):
            social_problems.append((rel, "нет twitter:card"))
        if not TW_IMAGE_RE.search(html):
            social_problems.append((rel, "нет twitter:image"))

        for index, block in enumerate(LD_RE.findall(html), start=1):
            try:
                json.loads(block)
            except json.JSONDecodeError as exc:
                schema_problems.append((rel, f"JSON-LD #{index}: {exc.msg}"))

    print(f"pages: {len(pages)} | local references: {checked} | broken: {len(missing)}")
    for page, raw in missing[:50]:
        print(f"  {page} -> {raw}")
    if len(missing) > 50:
        print(f"  ... and {len(missing) - 50} more")
    print(f"social cards: {cards} | problems: {len(social_problems)} | invalid JSON-LD: {len(schema_problems)}")
    for page, problem in (social_problems + schema_problems)[:50]:
        print(f"  {page}: {problem}")
    total_problems = len(missing) + len(social_problems) + len(schema_problems)
    if total_problems > 50:
        print(f"  ... and {total_problems - 50} more")
    return 1 if total_problems else 0


if __name__ == "__main__":
    sys.exit(main())
