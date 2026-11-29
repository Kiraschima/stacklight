from __future__ import annotations

import datetime as dt
import email.utils
import json
import os
import re
import shutil
import sys
from pathlib import Path
from xml.sax.saxutils import escape as xml_escape

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

from pages import (  # noqa: E402
    alternative_detail,
    alternatives_index,
    calculator_page,
    categories_index,
    category_detail,
    changelog_page,
    comparison_detail,
    comparisons_index,
    compare_page,
    contact_page,
    free_tools_page,
    glossary_page,
    guide_detail,
    guides_index,
    home,
    implementation_page,
    mediakit_page,
    newsletter_index,
    newsletter_issue,
    not_found,
    partners_page,
    quiz_page,
    saved_page,
    simple_page,
    stack_detail,
    stacks_index,
    tool_detail,
    tools_index,
)
from site_lib import Ctx, esc  # noqa: E402

CONTENT = ROOT / "content"
ASSETS = ROOT / "assets"
BACKEND = ROOT / "backend"
OUT = ROOT / "docs"


def load_json(name: str):
    return json.loads((CONTENT / name).read_text(encoding="utf-8"))


def parse_frontmatter(text: str) -> tuple[dict, str]:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    if not text.startswith("---"):
        return {}, text.strip()
    parts = text.split("---", 2)
    if len(parts) < 3:
        return {}, text.strip()
    raw_meta, body = parts[1], parts[2]
    meta: dict = {}
    for line in raw_meta.splitlines():
        if not line.strip() or line.strip().startswith("#"):
            continue
        if ":" not in line:
            continue
        key, value = line.split(":", 1)
        key = key.strip()
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        if value.lower() in ("true", "false"):
            value = value.lower() == "true"
        elif key == "reading":
            try:
                value = int(value)
            except ValueError:
                pass
        elif key == "tools":
            value = [x.strip() for x in value.split(",") if x.strip()]
        meta[key] = value
    return meta, body.strip()


def load_markdown_dir(folder: Path, required: list[str]) -> list[dict]:
    result = []
    for path in sorted(folder.glob("*.md")):
        meta, body = parse_frontmatter(path.read_text(encoding="utf-8"))
        meta.setdefault("slug", path.stem)
        meta["content"] = body
        missing = [k for k in required if not meta.get(k)]
        if missing:
            raise SystemExit(f"{path.name}: missing frontmatter keys: {', '.join(missing)}")
        result.append(meta)
    return result


def write(path: str, content: str) -> None:
    target = OUT / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8", newline="\n")


def build_tools_data(ctx: Ctx) -> str:
    payload = {
        "site": {
            "url": ctx.site["url"],
            "contactEmail": ctx.site["contactEmail"],
            "pricing": ctx.site.get("pricing", {}),
        },
        "categories": ctx.categories,
        "tools": ctx.tools,
        "guides": [
            {
                "title": g["title"],
                "slug": g["slug"],
                "description": g["description"],
                "date": g.get("date", ""),
                "tag": g.get("tag", ""),
                "reading": g.get("reading", 5),
                "featured": bool(g.get("featured")),
            }
            for g in ctx.guides
        ],
        "glossary": [
            {
                "term": g["term"],
                "slug": g["slug"],
                "definition": g["definition"],
            }
            for g in ctx.glossary
        ],
        "stacks": [
            {
                "title": s["title"],
                "slug": s["slug"],
                "description": s["description"],
                "audience": s["audience"],
                "budget": s["budget"],
            }
            for s in ctx.stacks
        ],
    }
    data = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    data = data.replace("</", "<\\/")
    return f"window.STACKLIGHT={data};\n"


def build_manifest(ctx: Ctx) -> str:
    base = str(ctx.site["url"]).rstrip("/")
    payload = {
        "name": "Stacklight — AI-инструменты, которые окупаются",
        "short_name": "Stacklight",
        "description": ctx.site["description"],
        "lang": "ru",
        "dir": "ltr",
        "start_url": "./index.html",
        "scope": "./",
        "display": "standalone",
        "background_color": "#f3efe6",
        "theme_color": "#f3efe6",
        "icons": [
            {"src": "./assets/icon-192.png", "sizes": "192x192", "type": "image/png", "purpose": "any"},
            {"src": "./assets/icon-512.png", "sizes": "512x512", "type": "image/png", "purpose": "any"},
            {"src": "./assets/icon-512.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable"},
        ],
    }
    return json.dumps(payload, ensure_ascii=False, indent=2) + "\n"


def build_sitemap(ctx: Ctx) -> str:
    base = str(ctx.site["url"]).rstrip("/")
    paths: list[str] = [
        "index.html",
        "tools/index.html",
        "categories/index.html",
        "guides/index.html",
        "quiz.html",
        "calculator.html",
        "glossary.html",
        "free.html",
        "implementation.html",
        "mediakit.html",
        "changelog.html",
        "about.html",
        "methodology.html",
        "partners.html",
        "contact.html",
        "privacy.html",
        "terms.html",
        "disclosure.html",
        "alternatives/index.html",
        "comparisons/index.html",
        "stacks/index.html",
        "newsletter/index.html",
    ]
    paths += [f"tools/{t['slug']}.html" for t in ctx.tools]
    paths += [f"alternatives/{t['slug']}.html" for t in ctx.tools]
    paths += [f"comparisons/{p['left']}-vs-{p['right']}.html" for p in ctx.comparisons]
    paths += [f"stacks/{s['slug']}.html" for s in ctx.stacks]
    paths += [f"newsletter/{n['slug']}.html" for n in ctx.newsletters]
    paths += [f"categories/{c['slug']}.html" for c in ctx.categories]
    paths += [f"guides/{g['slug']}.html" for g in ctx.guides]
    seen = set()
    rows = []
    dated = [
        str(item.get("date", ""))
        for group in (ctx.changelog, ctx.guides, ctx.newsletters)
        for item in group
        if item.get("date")
    ]
    dated += [str(t.get("updated", "")) for t in ctx.tools if t.get("updated")]
    lastmod = max(dated) if dated else "2026-11-20"
    for path in paths:
        if path in seen:
            continue
        seen.add(path)
        loc = base + "/" if path == "index.html" else f"{base}/{path}"
        priority = "1.0" if path == "index.html" else ("0.8" if path.endswith("index.html") else "0.7")
        rows.append(
            f"  <url><loc>{xml_escape(loc)}</loc><lastmod>{lastmod}</lastmod><changefreq>weekly</changefreq><priority>{priority}</priority></url>"
        )
    return '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "\n".join(rows) + "\n</urlset>\n"


def build_rss(ctx: Ctx) -> str:
    base = str(ctx.site["url"]).rstrip("/")
    items = []
    for g in ctx.latest_guides():
        try:
            d = dt.datetime.fromisoformat(g.get("date", "2026-11-01")).replace(tzinfo=dt.timezone(dt.timedelta(hours=3)))
            pub = email.utils.format_datetime(d)
        except Exception:
            pub = "Tue, 17 Nov 2026 00:00:00 +0300"
        link = f"{base}/guides/{g['slug']}.html"
        items.append(
            "    <item>\n"
            f"      <title>{xml_escape(g['title'])}</title>\n"
            f"      <link>{xml_escape(link)}</link>\n"
            f"      <guid isPermaLink=\"true\">{xml_escape(link)}</guid>\n"
            f"      <description>{xml_escape(g['description'])}</description>\n"
            f"      <pubDate>{pub}</pubDate>\n"
            f"      <category>{xml_escape(g.get('tag', 'Гайд'))}</category>\n"
            "    </item>"
        )
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<rss version="2.0">\n  <channel>\n'
        f"    <title>Stacklight — гайды</title>\n"
        f"    <link>{xml_escape(base)}/</link>\n"
        f"    <description>{xml_escape(ctx.site['description'])}</description>\n"
        "    <language>ru</language>\n"
        f"    <lastBuildDate>Tue, 17 Nov 2026 12:00:00 +0300</lastBuildDate>\n"
        + "\n".join(items)
        + "\n  </channel>\n</rss>\n"
    )


def build_htaccess(ctx: Ctx) -> str:
    host = str(ctx.site["url"]).replace("https://", "").replace("http://", "").rstrip("/")
    if ".github.io" in host:
        return (
            "# Stacklight — статическая сборка для GitHub Pages.\n"
            "# GitHub Pages не читает .htaccess; правила для Apache не генерируются.\n"
            "AddDefaultCharset UTF-8\n"
        )
    template = """# Stacklight — конфигурация Apache для hoster.by.
# Файл собирается build.py. Правьте шаблон в build.py, а не docs/.htaccess.

AddDefaultCharset UTF-8
DirectoryIndex index.html

<IfModule mod_autoindex.c>
  Options -Indexes
</IfModule>

<IfModule mod_rewrite.c>
  RewriteEngine On
  RewriteBase /

  # Зеркала .site/.online/.xyz ведут на основной домен.
  RewriteCond %{HTTP_HOST} ^(?:www\\.)?(?:stacklight\\.site|stacklight\\.online|stacklight\\.xyz)$ [NC]
  RewriteRule ^ https://__HOST__%{REQUEST_URI} [L,R=301]

  # www -> без www. Всегда ведём на канонический хост, а не на Host из запроса.
  RewriteCond %{HTTP_HOST} ^www\\. [NC]
  RewriteRule ^ https://__HOST__%{REQUEST_URI} [L,R=301]

  # http -> https. Учитываем nginx перед Apache: он может отдавать X-Forwarded-Proto.
  RewriteCond %{HTTPS} !=on
  RewriteCond %{HTTP:X-Forwarded-Proto} !https [NC]
  RewriteRule ^ https://__HOST__%{REQUEST_URI} [L,R=301]

  # Любой чужой Host (включая подставной) -> канонический домен.
  RewriteCond %{HTTP_HOST} !=__HOST__
  RewriteCond %{HTTP_HOST} !=www.__HOST__
  RewriteRule ^ https://__HOST__%{REQUEST_URI} [L,R=301]
</IfModule>

ErrorDocument 404 /404.html

<IfModule mod_deflate.c>
  AddOutputFilterByType DEFLATE text/html text/plain text/css text/xml
  AddOutputFilterByType DEFLATE application/javascript application/json application/xml
  AddOutputFilterByType DEFLATE image/svg+xml application/manifest+json
</IfModule>

<IfModule mod_expires.c>
  ExpiresActive On
  ExpiresByType text/html "access plus 0 seconds"
  ExpiresByType text/css "access plus 7 days"
  ExpiresByType application/javascript "access plus 7 days"
  ExpiresByType image/png "access plus 30 days"
  ExpiresByType image/jpeg "access plus 30 days"
  ExpiresByType image/svg+xml "access plus 30 days"
  ExpiresByType image/x-icon "access plus 30 days"
  ExpiresByType font/woff2 "access plus 1 year"
  ExpiresByType application/manifest+json "access plus 1 day"
</IfModule>

<IfModule mod_headers.c>
  Header always set X-Content-Type-Options "nosniff"
  Header always set X-Frame-Options "SAMEORIGIN"
  Header always set Referrer-Policy "strict-origin-when-cross-origin"
  Header always set Permissions-Policy "geolocation=(), microphone=(), camera=()"
  Header always set Strict-Transport-Security "max-age=31536000"
</IfModule>

AddType application/manifest+json .webmanifest
AddType font/woff2 .woff2
AddType image/svg+xml .svg
"""
    return template.replace("__HOST__", host)


def clean_output() -> None:
    """Best-effort clean. OneDrive can turn folders into cloud reparse points
    that refuse deletion; in that case we keep the folder and overwrite files."""
    if not OUT.exists():
        return
    shutil.rmtree(OUT, ignore_errors=True)
    if not OUT.exists():
        return
    for old in OUT.rglob("*.html"):
        try:
            old.unlink()
        except OSError:
            pass


def main() -> None:
    clean_output()
    OUT.mkdir(parents=True, exist_ok=True)

    site = load_json("site.json")
    site_url = os.environ.get("STACKLIGHT_SITE_URL", "").strip()
    if site_url:
        site["url"] = site_url.rstrip("/")
    if os.environ.get("STACKLIGHT_STATIC_DEMO", "").strip().lower() in {"1", "true", "yes"}:
        monetization = site.setdefault("monetization", {})
        for key in ("newsletterEndpoint", "leadEndpoint", "contactEndpoint"):
            monetization[key] = ""
    categories = load_json("categories.json")
    tools = load_json("tools.json")
    glossary = load_json("glossary.json")
    changelog = load_json("changelog.json")
    stacks = load_json("stacks.json")
    comparisons = load_json("comparisons.json")
    newsletters = load_json("newsletter.json")
    guides = load_markdown_dir(
        CONTENT / "guides",
        required=["title", "slug", "description", "date", "tag", "reading"],
    )
    pages = load_markdown_dir(
        CONTENT / "pages",
        required=["title", "slug", "description"],
    )

    ctx = Ctx(ROOT, OUT, site, categories, tools, guides, pages, glossary, changelog, stacks, comparisons, newsletters)

    # root pages
    ctx.set_page("index.html")
    write("index.html", home(ctx))

    ctx.set_page("tools/index.html", "tools")
    write("tools/index.html", tools_index(ctx))
    for tool in tools:
        ctx.set_page(f"tools/{tool['slug']}.html", "tools")
        write(f"tools/{tool['slug']}.html", tool_detail(ctx, tool))

    ctx.set_page("categories/index.html", "categories")
    write("categories/index.html", categories_index(ctx))
    for cat in categories:
        ctx.set_page(f"categories/{cat['slug']}.html", "categories")
        write(f"categories/{cat['slug']}.html", category_detail(ctx, cat))

    ctx.set_page("guides/index.html", "guides")
    write("guides/index.html", guides_index(ctx))
    for guide in guides:
        ctx.set_page(f"guides/{guide['slug']}.html", "guides")
        write(f"guides/{guide['slug']}.html", guide_detail(ctx, guide))

    ctx.set_page("compare.html")
    write("compare.html", compare_page(ctx))
    ctx.set_page("saved.html")
    write("saved.html", saved_page(ctx))
    ctx.set_page("quiz.html", "quiz")
    write("quiz.html", quiz_page(ctx))
    ctx.set_page("calculator.html")
    write("calculator.html", calculator_page(ctx))
    ctx.set_page("glossary.html")
    write("glossary.html", glossary_page(ctx))
    ctx.set_page("free.html")
    write("free.html", free_tools_page(ctx))
    ctx.set_page("implementation.html")
    write("implementation.html", implementation_page(ctx))
    ctx.set_page("mediakit.html", "partners")
    write("mediakit.html", mediakit_page(ctx))
    ctx.set_page("changelog.html")
    write("changelog.html", changelog_page(ctx))
    ctx.set_page("alternatives/index.html", "tools")
    write("alternatives/index.html", alternatives_index(ctx))
    for tool in tools:
        ctx.set_page(f"alternatives/{tool['slug']}.html", "tools")
        write(f"alternatives/{tool['slug']}.html", alternative_detail(ctx, tool))
    ctx.set_page("comparisons/index.html")
    write("comparisons/index.html", comparisons_index(ctx))
    for pair in comparisons:
        ctx.set_page(f"comparisons/{pair['left']}-vs-{pair['right']}.html")
        write(f"comparisons/{pair['left']}-vs-{pair['right']}.html", comparison_detail(ctx, pair))
    ctx.set_page("stacks/index.html", "stacks")
    write("stacks/index.html", stacks_index(ctx))
    for stack in stacks:
        ctx.set_page(f"stacks/{stack['slug']}.html", "stacks")
        write(f"stacks/{stack['slug']}.html", stack_detail(ctx, stack))
    ctx.set_page("newsletter/index.html")
    write("newsletter/index.html", newsletter_index(ctx))
    for issue in newsletters:
        ctx.set_page(f"newsletter/{issue['slug']}.html")
        write(f"newsletter/{issue['slug']}.html", newsletter_issue(ctx, issue))
    ctx.set_page("partners.html", "partners")
    write("partners.html", partners_page(ctx))
    ctx.set_page("contact.html")
    write("contact.html", contact_page(ctx))

    for page in pages:
        active = "methodology" if page["slug"] == "methodology" else ""
        ctx.set_page(f"{page['slug']}.html", active)
        write(f"{page['slug']}.html", simple_page(ctx, page))

    ctx.set_page("404.html")
    write("404.html", not_found(ctx))

    # assets & generated files
    if ASSETS.exists():
        shutil.copytree(ASSETS, OUT / "assets", dirs_exist_ok=True)
    if BACKEND.exists():
        shutil.copytree(
            BACKEND,
            OUT / "api",
            dirs_exist_ok=True,
            ignore=shutil.ignore_patterns(
                "config.php",
                "stacklight-config.php",
                "data",
                "*.sqlite",
                "*.sqlite3",
                "*.db",
                "*.db-wal",
                "*.db-shm",
            ),
        )
    write("assets/tools-data.js", build_tools_data(ctx))
    write("manifest.webmanifest", build_manifest(ctx))
    write("sitemap.xml", build_sitemap(ctx))
    write("rss.xml", build_rss(ctx))
    write(".htaccess", build_htaccess(ctx))
    (OUT / ".nojekyll").write_text("", encoding="utf-8")
    cname = str(site.get("cname", "")).strip()
    if cname:
        write("CNAME", cname + "\n")
    base = str(site["url"]).rstrip("/")
    write(
        "robots.txt",
        f"User-agent: *\nAllow: /\nDisallow: /api/\nSitemap: {base}/sitemap.xml\n",
    )
    indexnow_key = str(site.get("indexNowKey", "")).strip()
    if indexnow_key:
        if not re.fullmatch(r"[A-Za-z0-9-]{8,128}", indexnow_key):
            raise SystemExit("site.json: indexNowKey must be 8-128 letters, digits or dashes")
        write(f"{indexnow_key}.txt", indexnow_key + "\n")

    # quick sanity report
    html_files = sorted(OUT.rglob("*.html"))
    print(f"Built {len(html_files)} HTML pages in {OUT}")
    print(f"Tools: {len(tools)} | categories: {len(categories)} | guides: {len(guides)} | pages: {len(pages)}")


if __name__ == "__main__":
    main()
