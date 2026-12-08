"""Validate Stacklight content and the generated static site.

This is an offline integrity check: it does not need a browser or a network.
It complements ``check_links.py`` (broken links, social cards, JSON-LD) by
checking data consistency, page inventory and generated artifacts.

Usage: python scripts/check_site.py [--content content] [--docs docs]
Exit code 1 when problems are found.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from build import API_FILES, load_site  # noqa: E402

TOOL_REQUIRED = (
    "slug",
    "name",
    "mark",
    "logo",
    "color",
    "category",
    "tagline",
    "summary",
    "pricing",
    "pricingType",
    "rating",
    "scores",
    "bestFor",
    "review",
    "pros",
    "cons",
    "verdict",
    "useCases",
    "alternatives",
    "website",
    "updated",
    "russiaAccess",
    "russianUI",
    "ruCard",
    "priceUsd",
)
ACCESS_VALUES = {"without_vpn", "vpn", "blocked"}
PRICING_VALUES = {"free", "freemium", "paid", "trial"}
SCORE_KEYS = {"value", "ease", "depth", "transparency"}
SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


def is_https_url(value: str) -> bool:
    try:
        parsed = urlsplit(str(value).strip())
    except ValueError:
        return False
    return (
        parsed.scheme == "https"
        and bool(parsed.netloc)
        and not parsed.username
        and not parsed.password
    )


ROOT_PAGES = {
    "index.html",
    "tools/index.html",
    "categories/index.html",
    "guides/index.html",
    "compare.html",
    "saved.html",
    "quiz.html",
    "calculator.html",
    "glossary.html",
    "free.html",
    "implementation.html",
    "mediakit.html",
    "changelog.html",
    "alternatives/index.html",
    "comparisons/index.html",
    "stacks/index.html",
    "newsletter/index.html",
    "partners.html",
    "contact.html",
    "about.html",
    "methodology.html",
    "privacy.html",
    "terms.html",
    "disclosure.html",
    "404.html",
}


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def parse_date(value: str) -> bool:
    from datetime import date

    try:
        date.fromisoformat(str(value))
        return True
    except ValueError:
        return False


def png_size(path: Path) -> tuple[int, int] | None:
    """Return PNG dimensions from the IHDR chunk, or None for a non-PNG file."""
    try:
        header = path.read_bytes()[:24]
    except OSError:
        return None
    if len(header) < 24 or header[:8] != b"\x89PNG\r\n\x1a\n" or header[12:16] != b"IHDR":
        return None
    return int.from_bytes(header[16:20], "big"), int.from_bytes(header[20:24], "big")


def unique_slugs(items: list[dict], label: str, errors: list[str]) -> set[str]:
    seen: set[str] = set()
    for item in items:
        slug = str(item.get("slug", "")).strip()
        if not slug:
            errors.append(f"{label}: пустой slug")
        elif not SLUG_RE.fullmatch(slug):
            errors.append(f"{label}: slug «{slug}» должен содержать только a-z, 0-9 и дефисы")
        elif slug in seen:
            errors.append(f"{label}: повторяющийся slug «{slug}»")
        seen.add(slug)
    return seen


def check_content(content: Path, site: dict) -> tuple[list[str], dict[str, int]]:
    errors: list[str] = []
    counts: dict[str, int] = {}

    categories = load_json(content / "categories.json")
    tools = load_json(content / "tools.json")
    glossary = load_json(content / "glossary.json")
    changelog = load_json(content / "changelog.json")
    stacks = load_json(content / "stacks.json")
    comparisons = load_json(content / "comparisons.json")
    newsletters = load_json(content / "newsletter.json")

    for key in ("url", "contactEmail", "description", "nav", "stats"):
        if not site.get(key):
            errors.append(f"site.json: не заполнено поле «{key}»")
    site_url = str(site.get("url", "")).strip()
    if not is_https_url(site_url):
        errors.append("site.json: url должен быть абсолютным https-адресом без логина и пароля")
    try:
        parsed_url = urlsplit(site_url)
    except ValueError:
        parsed_url = urlsplit("")
    is_pages = bool(parsed_url.hostname and parsed_url.hostname.endswith(".github.io"))
    if parsed_url.query or parsed_url.fragment or (not is_pages and parsed_url.path not in ("", "/")):
        errors.append("site.json: url должен указывать на корень домена, без пути, query и fragment")

    telegram = str(site.get("telegram", "")).strip()
    if telegram and not re.fullmatch(r"https://t\.me/[A-Za-z0-9_]{4,64}", telegram):
        errors.append("site.json: telegram должен быть ссылкой вида https://t.me/name")

    social = site.get("social") or {}
    for key in ("telegram", "instagram", "youtube", "x", "linkedin"):
        value = str(social.get(key, "")).strip()
        if value and not is_https_url(value):
            errors.append(f"site.json: social.{key} должен быть абсолютным https-адресом")

    verification = site.get("verification") or {}
    for key, label in (("yandex", "Яндекс.Вебмастера"), ("google", "Google Search Console")):
        value = str(verification.get(key, "")).strip()
        if value and not re.fullmatch(r"[A-Za-z0-9_-]{8,128}", value):
            errors.append(f"site.json: verification.{key} не похож на код подтверждения {label}")

    metrika = str((site.get("monetization") or {}).get("yandexMetrikaId", "")).strip()
    if metrika and not metrika.isdigit():
        errors.append("site.json: yandexMetrikaId должен содержать только цифры")

    monetization = site.get("monetization") or {}
    for key, label in (
        ("newsletterEndpoint", "подписки"),
        ("leadEndpoint", "заявок"),
        ("contactEndpoint", "контактов"),
    ):
        endpoint = str(monetization.get(key, "")).strip()
        if not endpoint:
            continue
        if any(ch.isspace() for ch in endpoint) or ".." in endpoint:
            errors.append(f"site.json: {key} содержит пробелы или переходы по каталогу")
        elif endpoint.startswith("//"):
            errors.append(f"site.json: {key} не должен быть protocol-relative")
        elif not endpoint.startswith("/") and not is_https_url(endpoint):
            errors.append(f"site.json: {key} для формы {label} должен быть локальным путём или https-адресом")

    category_slugs = unique_slugs(categories, "categories.json", errors)
    for cat in categories:
        for key in ("name", "job", "short", "description", "icon", "accent"):
            if not cat.get(key):
                errors.append(f"categories.json [{cat.get('slug')}]: нет поля «{key}»")

    tool_slugs = unique_slugs(tools, "tools.json", errors)
    for tool in tools:
        slug = tool.get("slug", "?")
        for key in TOOL_REQUIRED:
            if key not in tool or tool[key] in ("", [], None):
                errors.append(f"tools.json [{slug}]: нет поля «{key}»")
        if tool.get("category") not in category_slugs:
            errors.append(f"tools.json [{slug}]: неизвестная категория «{tool.get('category')}»")
        if tool.get("pricingType") not in PRICING_VALUES:
            errors.append(f"tools.json [{slug}]: pricingType «{tool.get('pricingType')}»")
        if tool.get("russiaAccess") not in ACCESS_VALUES:
            errors.append(f"tools.json [{slug}]: russiaAccess «{tool.get('russiaAccess')}»")
        try:
            rating = float(tool.get("rating", 0))
            if not 1 <= rating <= 5:
                errors.append(f"tools.json [{slug}]: rating {rating} вне 1–5")
        except (TypeError, ValueError):
            errors.append(f"tools.json [{slug}]: rating не число")
        try:
            if float(tool.get("priceUsd", -1)) < 0:
                errors.append(f"tools.json [{slug}]: priceUsd < 0")
        except (TypeError, ValueError):
            errors.append(f"tools.json [{slug}]: priceUsd не число")
        scores = tool.get("scores") or {}
        if set(scores) != SCORE_KEYS:
            errors.append(f"tools.json [{slug}]: scores должны содержать {sorted(SCORE_KEYS)}")
        for key, value in scores.items():
            try:
                if not 1 <= float(value) <= 10:
                    errors.append(f"tools.json [{slug}]: scores.{key} вне 1–10")
            except (TypeError, ValueError):
                errors.append(f"tools.json [{slug}]: scores.{key} не число")
        if not is_https_url(tool.get("website", "")):
            errors.append(f"tools.json [{slug}]: website должен быть абсолютным https-адресом")
        affiliate_url = str(tool.get("affiliateUrl", "")).strip()
        if affiliate_url and not is_https_url(affiliate_url):
            errors.append(f"tools.json [{slug}]: affiliateUrl должен быть абсолютным https-адресом")
        if not parse_date(tool.get("updated", "")):
            errors.append(f"tools.json [{slug}]: updated не ISO-дата")
        evidence = tool.get("pricingEvidence")
        if evidence is not None and (
            not isinstance(evidence, dict)
            or not is_https_url(evidence.get("url", ""))
            or not parse_date(evidence.get("checked", ""))
            or evidence.get("freeKind") not in {"free", "trial", "none", "unknown"}
            or not str(evidence.get("useExample", "")).strip()
        ):
            errors.append(f"tools.json [{slug}]: некорректный источник, дата, тариф или пример задачи")
        regions = tool.get("regions")
        if regions is not None:
            if not isinstance(regions, dict):
                errors.append(f"tools.json [{slug}]: regions должен быть объектом")
            else:
                for code, region in regions.items():
                    if (
                        not isinstance(region, dict)
                        or not re.fullmatch(r"[A-Z]{2}", code)
                        or region.get("access") not in ACCESS_VALUES | {"unknown"}
                        or region.get("card") not in {"yes", "no", "unknown"}
                        or not parse_date(region.get("checked", ""))
                        or not is_https_url(region.get("source", ""))
                        or ("paymentSource" in region and not is_https_url(region["paymentSource"]))
                    ):
                        errors.append(f"tools.json [{slug}]: некорректные данные для страны {code}")
        alts = tool.get("alternatives") or []
        if not alts:
            errors.append(f"tools.json [{slug}]: пустой alternatives")
        for alt in alts:
            if alt == slug:
                errors.append(f"tools.json [{slug}]: alternative ссылается на себя")
            elif alt not in tool_slugs:
                errors.append(f"tools.json [{slug}]: неизвестная alternative «{alt}»")
        logo = str(tool.get("logo") or "")
        expected_logo = f"assets/logos/{slug}.png"
        if logo != expected_logo:
            errors.append(f"tools.json [{slug}]: logo должен быть «{expected_logo}»")
        else:
            logo_path = content.parent / logo
            if not logo_path.is_file():
                errors.append(f"tools.json [{slug}]: нет файла логотипа {logo}")
            else:
                size = png_size(logo_path)
                if size is None:
                    errors.append(f"tools.json [{slug}]: логотип {logo} не PNG")
                elif min(size) < 48:
                    errors.append(f"tools.json [{slug}]: логотип {logo} меньше 48 px ({size[0]}x{size[1]})")

    guide_dir = content / "guides"
    guides = []
    for path in sorted(guide_dir.glob("*.md")):
        text = path.read_text(encoding="utf-8")
        meta = {}
        body = text
        if text.startswith("---"):
            parts = text.split("---", 2)
            if len(parts) == 3:
                body = parts[2]
                for line in parts[1].splitlines():
                    if ":" in line:
                        key, value = line.split(":", 1)
                        meta[key.strip()] = value.strip().strip('"').strip("'")
        guides.append(meta)
        for key in ("title", "slug", "description", "date", "tag", "reading"):
            if not meta.get(key):
                errors.append(f"guides/{path.name}: нет поля «{key}»")
        if not parse_date(meta.get("date", "")):
            errors.append(f"guides/{path.name}: date не ISO-дата")
        try:
            if int(meta.get("reading", 0)) < 1:
                errors.append(f"guides/{path.name}: reading < 1")
        except ValueError:
            errors.append(f"guides/{path.name}: reading не число")
        for tool_slug in [x.strip() for x in meta.get("tools", "").split(",") if x.strip()]:
            if tool_slug not in tool_slugs:
                errors.append(f"guides/{path.name}: неизвестный tool «{tool_slug}»")
        if len(body.strip()) < 400:
            errors.append(f"guides/{path.name}: слишком короткий текст")
    unique_slugs(guides, "guides", errors)

    page_dir = content / "pages"
    pages = []
    for path in sorted(page_dir.glob("*.md")):
        text = path.read_text(encoding="utf-8")
        meta = {}
        if text.startswith("---"):
            parts = text.split("---", 2)
            if len(parts) == 3:
                for line in parts[1].splitlines():
                    if ":" in line:
                        key, value = line.split(":", 1)
                        meta[key.strip()] = value.strip().strip('"').strip("'")
        pages.append(meta)
        for key in ("title", "slug", "description"):
            if not meta.get(key):
                errors.append(f"pages/{path.name}: нет поля «{key}»")
    unique_slugs(pages, "pages", errors)

    pair_keys: set[frozenset[str]] = set()
    for pair in comparisons:
        left, right = pair.get("left"), pair.get("right")
        if left not in tool_slugs or right not in tool_slugs:
            errors.append(f"comparisons.json: неизвестная пара «{left}» / «{right}»")
        if left == right:
            errors.append(f"comparisons.json: сравнение «{left}» с самим собой")
        key = frozenset((left, right))
        if key in pair_keys:
            errors.append(f"comparisons.json: дубль пары «{left}» / «{right}»")
        pair_keys.add(key)
        if not pair.get("angle"):
            errors.append(f"comparisons.json: у пары «{left}» / «{right}» нет angle")

    stack_slugs = unique_slugs(stacks, "stacks.json", errors)
    for stack in stacks:
        slug = stack.get("slug", "?")
        if not stack.get("steps"):
            errors.append(f"stacks.json [{slug}]: нет steps")
        for step in stack.get("steps", []):
            if not step.get("title") or not step.get("text"):
                errors.append(f"stacks.json [{slug}]: шаг без title/text")
        for item in stack.get("tools", []):
            tool_slug = item.get("slug") if isinstance(item, dict) else item
            if tool_slug not in tool_slugs:
                errors.append(f"stacks.json [{slug}]: неизвестный tool «{tool_slug}»")
        for guide_slug in stack.get("guides", []):
            guide_slug = guide_slug.get("slug") if isinstance(guide_slug, dict) else guide_slug
            if guide_slug not in {g.get("slug") for g in guides}:
                errors.append(f"stacks.json [{slug}]: неизвестный guide «{guide_slug}»")

    newsletter_slugs = unique_slugs(newsletters, "newsletter.json", errors)
    for issue in newsletters:
        slug = issue.get("slug", "?")
        if not parse_date(issue.get("date", "")):
            errors.append(f"newsletter.json [{slug}]: date не ISO-дата")
        for pick in issue.get("picks", []):
            if pick not in tool_slugs:
                errors.append(f"newsletter.json [{slug}]: неизвестный pick «{pick}»")
        if issue.get("guide") not in {g.get("slug") for g in guides}:
            errors.append(f"newsletter.json [{slug}]: неизвестный guide «{issue.get('guide')}»")
        if not issue.get("sections"):
            errors.append(f"newsletter.json [{slug}]: нет sections")

    glossary_slugs = unique_slugs(glossary, "glossary.json", errors)
    for term in glossary:
        if not term.get("term") or not term.get("definition"):
            errors.append(f"glossary.json [{term.get('slug')}]: пустой термин или определение")
        for tool_slug in term.get("tools", []):
            if tool_slug not in tool_slugs:
                errors.append(f"glossary.json [{term.get('slug')}]: неизвестный tool «{tool_slug}»")

    versions: set[str] = set()
    for release in changelog:
        version = str(release.get("version", ""))
        if version in versions:
            errors.append(f"changelog.json: повторяющаяся версия «{version}»")
        versions.add(version)
        if not parse_date(release.get("date", "")):
            errors.append(f"changelog.json [{version}]: date не ISO-дата")
        if not release.get("items"):
            errors.append(f"changelog.json [{version}]: нет items")

    counts.update(
        tools=len(tools),
        logos=sum(1 for tool in tools if tool.get("logo")),
        categories=len(categories),
        guides=len(guides),
        pages=len(pages),
        stacks=len(stack_slugs),
        comparisons=len(comparisons),
        alternatives=len(tool_slugs),
        newsletter=len(newsletter_slugs),
        glossary=len(glossary_slugs),
    )
    return errors, counts


def check_docs(docs: Path, counts: dict[str, int], site: dict, static_demo: bool) -> list[str]:
    errors: list[str] = []
    base = str(site.get("url", "")).rstrip("/")
    if not docs.is_dir():
        return [f"нет папки docs: {docs}"]

    html_files = sorted(docs.rglob("*.html"))
    expected = (
        len(ROOT_PAGES)
        + counts["tools"] * 2
        + counts["categories"]
        + counts["guides"]
        + counts["stacks"]
        + counts["comparisons"]
        + counts["newsletter"]
    )
    if len(html_files) != expected:
        errors.append(f"docs: {len(html_files)} HTML-страниц, ожидалось {expected}")

    relative = {str(path.relative_to(docs)).replace("\\", "/") for path in html_files}
    missing_roots = sorted(ROOT_PAGES - relative)
    if missing_roots:
        errors.append("docs: нет страниц " + ", ".join(missing_roots))

    required_files = (
        "assets/styles.css",
        "assets/app.js",
        "assets/tools-data.js",
        "assets/interactive-data.js",
        "assets/search-data.js",
        ".nojekyll",
        "manifest.webmanifest",
        "sitemap.xml",
        "rss.xml",
        "robots.txt",
        ".htaccess",
    )
    for name in required_files:
        if not (docs / name).is_file():
            errors.append(f"docs: нет файла {name}")

    logo_dir = docs / "assets" / "logos"
    logo_files = list(logo_dir.glob("*.png")) if logo_dir.is_dir() else []
    if len(logo_files) < counts.get("logos", 0):
        errors.append(f"docs: {len(logo_files)} PNG-логотипов, ожидалось {counts.get('logos', 0)}")

    manifest_path = docs / "manifest.webmanifest"
    if manifest_path.is_file():
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            if manifest.get("lang") != "ru":
                errors.append("manifest.webmanifest: lang должен быть ru")
            for icon in manifest.get("icons", []):
                icon_path = (docs / icon.get("src", "").lstrip("./")).resolve()
                if not icon_path.is_file():
                    errors.append(f"manifest.webmanifest: нет иконки {icon.get('src')}")
        except json.JSONDecodeError as exc:
            errors.append(f"manifest.webmanifest: {exc.msg}")

    sitemap_path = docs / "sitemap.xml"
    if sitemap_path.is_file():
        try:
            tree = ET.parse(sitemap_path)
            ns = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
            locs = [node.text or "" for node in tree.getroot().findall("s:url/s:loc", ns)]
            if not locs:
                errors.append("sitemap.xml: нет URL")
            if len(locs) != len(set(locs)):
                errors.append("sitemap.xml: повторяющиеся URL")
            for loc in locs:
                if not loc.startswith(base + "/"):
                    errors.append(f"sitemap.xml: URL вне основного домена {loc}")
                    continue
                path = urlsplit(loc).path.lstrip("/")
                if path.startswith("stacklight/"):
                    path = path[len("stacklight/"):]
                if not path or path.endswith("/"):
                    path += "index.html"
                if not (docs / path).is_file():
                    errors.append(f"sitemap.xml: URL без файла {loc}")
            for skipped in ("404.html", "saved.html"):
                if any(loc.endswith("/" + skipped) for loc in locs):
                    errors.append(f"sitemap.xml: {skipped} не должен индексироваться")
        except ET.ParseError as exc:
            errors.append(f"sitemap.xml: {exc}")

    rss_path = docs / "rss.xml"
    if rss_path.is_file():
        try:
            tree = ET.parse(rss_path)
            items = tree.getroot().findall("./channel/item")
            if not items:
                errors.append("rss.xml: нет items")
            for item in items:
                if not item.findtext("title") or not item.findtext("link"):
                    errors.append("rss.xml: item без title/link")
        except ET.ParseError as exc:
            errors.append(f"rss.xml: {exc}")

    tools_data = docs / "assets/tools-data.js"
    if tools_data.is_file():
        text = tools_data.read_text(encoding="utf-8")
        prefix = "window.STACKLIGHT="
        if not text.startswith(prefix) or not text.strip().endswith(";"):
            errors.append("assets/tools-data.js: неожиданный формат")
        else:
            try:
                payload = json.loads(text[len(prefix):].strip().rstrip(";"))
                if len(payload.get("tools", [])) != counts["tools"]:
                    errors.append("assets/tools-data.js: число инструментов не совпадает")
            except json.JSONDecodeError as exc:
                errors.append(f"assets/tools-data.js: {exc.msg}")

    robots = docs / "robots.txt"
    if robots.is_file():
        robots_text = robots.read_text(encoding="utf-8")
        if "Sitemap:" not in robots_text:
            errors.append("robots.txt: нет строки Sitemap")
        elif f"Sitemap: {base}/sitemap.xml" not in robots_text:
            errors.append("robots.txt: Sitemap указывает не на основной домен")
        if "Disallow: /api/" not in robots_text:
            errors.append("robots.txt: API не закрыт от индексации")

    indexnow_key = str(site.get("indexNowKey", "")).strip()
    if indexnow_key:
        if not re.fullmatch(r"[A-Za-z0-9-]{8,128}", indexnow_key):
            errors.append("site.json: indexNowKey содержит недопустимые символы")
        key_file = docs / f"{indexnow_key}.txt"
        if not key_file.is_file():
            errors.append(f"docs: нет файла ключа IndexNow {key_file.name}")
        elif key_file.read_text(encoding="utf-8").strip() != indexnow_key:
            errors.append(f"docs: {key_file.name} не содержит indexNowKey")

    monetization = site.get("monetization", {})
    needs_consent = any(
        monetization.get(key)
        for key in ("consentBanner", "adsenseClient", "yandexMetrikaId", "ga4Id", "plausibleDomain")
    )
    index_html = docs / "index.html"
    if needs_consent and index_html.is_file():
        markup = index_html.read_text(encoding="utf-8")
        if "data-cookie-banner" not in markup:
            errors.append("index.html: нет cookie-баннера при включённой аналитике")
        if "data-cookie-reject" not in markup:
            errors.append("index.html: в cookie-баннере нет отказа")
        if "data-cookie-settings" not in markup:
            errors.append("index.html: нет кнопки настроек cookies в подвале")
        for marker in ("mc.yandex.ru/metrika/tag.js", "googletagmanager.com/gtag/js"):
            if marker in markup:
                errors.append(f"index.html: {marker} загружается до согласия")

    htaccess = docs / ".htaccess"
    if htaccess.is_file():
        text = htaccess.read_text(encoding="utf-8")
        host = urlsplit(base).hostname or ""
        if host.endswith(".github.io"):
            if "GitHub Pages" not in text:
                errors.append(".htaccess: для GitHub Pages ожидается заглушка без Apache-правил")
        else:
            for marker, message in (
                ("RewriteEngine On", "нет RewriteEngine On"),
                ("ErrorDocument 404 /404.html", "нет ErrorDocument 404 /404.html"),
                (f"https://{host}", f"нет переадресации на https://{host}"),
                ("application/manifest+json", "нет MIME для .webmanifest"),
                ("X-Content-Type-Options", "нет security-заголовков"),
            ):
                if marker not in text:
                    errors.append(f".htaccess: {message}")
    else:
        errors.append("docs: нет .htaccess — сайт не получит HTTPS/www-редиректы и 404")

    api_dir = docs / "api"
    if static_demo:
        if api_dir.exists() or any(path.suffix.lower() == ".php" for path in docs.rglob("*")):
            errors.append("Статическая сборка содержит PHP или каталог API.")
        if any(re.search(r'data-endpoint="[^"]+"', page.read_text(encoding="utf-8")) for page in html_files):
            errors.append("Статическая сборка содержит активный адрес API в форме.")
    elif api_dir.is_dir():
        published = {entry.name for entry in api_dir.iterdir() if entry.is_file()}
        if published != API_FILES or any(entry.is_dir() for entry in api_dir.iterdir()):
            errors.append("Состав каталога API отличается от списка файлов для публикации.")
        api_htaccess = api_dir / ".htaccess"
        if api_htaccess.is_file():
            api_rules = api_htaccess.read_text(encoding="utf-8")
            for marker in ("stacklight-data", "config", "sqlite"):
                if marker not in api_rules:
                    errors.append(f"docs/api/.htaccess: нет защиты «{marker}»")

    else:
        errors.append("В production-сборке нет каталога API.")

    if (docs / "CNAME").exists() and not static_demo:
        errors.append("docs: CNAME не нужен на hoster.by")

    index_path = docs / "index.html"
    index_text = index_path.read_text(encoding="utf-8") if index_path.is_file() else ""
    if index_text:
        if "assets/search-data.js" in index_text or "assets/interactive-data.js" in index_text:
            errors.append("index.html: полные данные каталога должны загружаться по запросу")
        if f'<link rel="canonical" href="{base}/">' not in index_text:
            errors.append("index.html: canonical не совпадает с site.json url")
        metrika = str((site.get("monetization") or {}).get("yandexMetrikaId", "")).strip()
        if metrika and f"ym({metrika}," not in index_text:
            errors.append("index.html: не найден счётчик Яндекс.Метрики")
        verification = site.get("verification") or {}
        for key, meta in (
            ("yandex", "yandex-verification"),
            ("google", "google-site-verification"),
        ):
            value = str(verification.get(key, "")).strip()
            if value and f'name="{meta}" content="{value}"' not in index_text:
                errors.append(f"index.html: нет meta {meta}")

    stale: list[str] = []
    suffixes = {".html", ".xml", ".txt", ".json", ".js", ".css", ".webmanifest"}
    for path in docs.rglob("*"):
        if not path.is_file() or path.suffix.lower() not in suffixes:
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        if "hello@stacklight.site" in text:
            stale.append(str(path.relative_to(docs)).replace("\\", "/"))
    if stale:
        errors.append(
            f"docs: старые адрес или почта остались в {len(stale)} файлах, например {stale[0]}"
        )
    return errors


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--content", default="content")
    parser.add_argument("--docs")
    args = parser.parse_args()

    content = Path(args.content).resolve()
    site, static_demo = load_site(content / "site.json")
    docs = Path(args.docs or ("docs" if static_demo else "dist")).resolve()
    errors, counts = check_content(content, site)
    errors += check_docs(docs, counts, site, static_demo)
    html_count = len(list(docs.rglob("*.html"))) if docs.is_dir() else 0
    print(
        "content: "
        f"{counts['tools']} tools | {counts['logos']} logos | {counts['categories']} categories | {counts['guides']} guides | "
        f"{counts['stacks']} stacks | {counts['comparisons']} comparisons | "
        f"{counts['alternatives']} alternatives pages | {counts['newsletter']} newsletter issues"
    )
    print(f"site: {html_count} HTML pages | problems: {len(errors)}")
    for error in errors[:60]:
        print(f"  - {error}")
    if len(errors) > 60:
        print(f"  ... and {len(errors) - 60} more")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
