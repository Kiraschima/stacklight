from __future__ import annotations

import datetime as dt
import html
import json
import re
from pathlib import Path
from typing import Iterable
from urllib.parse import quote

MONTHS = {
    1: "января",
    2: "февраля",
    3: "марта",
    4: "апреля",
    5: "мая",
    6: "июня",
    7: "июля",
    8: "августа",
    9: "сентября",
    10: "октября",
    11: "ноября",
    12: "декабря",
}

ICONS = {
    "sparkles": '<path d="M12 3l1.9 5.1L19 10l-5.1 1.9L12 17l-1.9-5.1L5 10l5.1-1.9L12 3z"/><path d="M19 15l.8 2.2L22 18l-2.2.8L19 21l-.8-2.2L16 18l2.2-.8L19 15z"/>',
    "pen": '<path d="M12 20h9"/><path d="M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4L16.5 3.5z"/>',
    "palette": '<circle cx="12" cy="12" r="9"/><circle cx="8" cy="10" r="1"/><circle cx="12" cy="8" r="1"/><circle cx="16" cy="10" r="1"/><path d="M12 21a3 3 0 0 1 0-6c1.7 0 2 1 3.5 1A3.5 3.5 0 0 0 21 12"/>',
    "play": '<circle cx="12" cy="12" r="9"/><path d="M10 8.5l6 3.5-6 3.5z"/>',
    "workflow": '<rect x="3" y="3" width="6" height="6" rx="1"/><rect x="15" y="15" width="6" height="6" rx="1"/><path d="M9 6h4a2 2 0 0 1 2 2v4"/><path d="M15 18h-4a2 2 0 0 1-2-2v-4"/>',
    "megaphone": '<path d="M3 11v2a1 1 0 0 0 1 1h2l4 4V6L6 10H4a1 1 0 0 0-1 1z"/><path d="M14 7a5 5 0 0 1 0 10"/><path d="M17 4a9 9 0 0 1 0 16"/>',
    "headset": '<path d="M4 14v-2a8 8 0 0 1 16 0v2"/><rect x="2" y="14" width="4" height="6" rx="2"/><rect x="18" y="14" width="4" height="6" rx="2"/><path d="M20 20a4 4 0 0 1-4 4h-2"/>',
    "check": '<circle cx="12" cy="12" r="9"/><path d="m8.5 12.5 2.3 2.3 4.9-5.2"/>',
    "arrow-right": '<path d="M5 12h14"/><path d="m13 6 6 6-6 6"/>',
    "arrow-up-right": '<path d="M7 17L17 7"/><path d="M8 7h9v9"/>',
    "arrow-left": '<path d="M19 12H5"/><path d="m11 18-6-6 6-6"/>',
    "search": '<circle cx="11" cy="11" r="7"/><path d="m20 20-4-4"/>',
    "sun": '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/>',
    "moon": '<path d="M20 14.5A8 8 0 1 1 9.5 4a6.5 6.5 0 0 0 10.5 10.5z"/>',
    "bookmark": '<path d="M6 3h12a1 1 0 0 1 1 1v17l-7-4-7 4V4a1 1 0 0 1 1-1z"/>',
    "bookmark-filled": '<path d="M6 3h12a1 1 0 0 1 1 1v17l-7-4-7 4V4a1 1 0 0 1 1-1z" fill="currentColor"/>',
    "plus": '<path d="M12 5v14M5 12h14"/>',
    "x": '<path d="M6 6l12 12M18 6 6 18"/>',
    "menu": '<path d="M4 7h16M4 12h16M4 17h16"/>',
    "star": '<path d="m12 3 2.8 5.7 6.2.9-4.5 4.4 1.1 6.2-5.6-3-5.6 3 1.1-6.2L3 9.6l6.2-.9L12 3z"/>',
    "mail": '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="m3 7 9 6 9-6"/>',
    "rss": '<path d="M5 19a1 1 0 1 0 0-2 1 1 0 0 0 0 2z"/><path d="M4 11a9 9 0 0 1 9 9M4 4a16 16 0 0 1 16 16"/>',
    "send": '<path d="m22 2-7 20-4-9-9-4 20-7z"/><path d="M22 2 11 13"/>',
    "external": '<path d="M14 4h6v6"/><path d="M20 4 10 14"/><path d="M20 14v5a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V5a1 1 0 0 1 1-1h5"/>',
    "clock": '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
    "filter": '<path d="M3 5h18l-7 8v6l-4 2v-8L3 5z"/>',
    "reset": '<path d="M3 12a9 9 0 1 0 3-6.7L3 8"/><path d="M3 3v5h5"/>',
    "check-circle": '<circle cx="12" cy="12" r="9"/><path d="m8 12 2.5 2.5L16 9"/>',
    "alert": '<path d="M12 3 2.5 20h19L12 3z"/><path d="M12 9v5M12 17.5v.5"/>',
    "chevron-down": '<path d="m6 9 6 6 6-6"/>',
    "chevron-up": '<path d="m6 15 6-6 6 6"/>',
    "layers": '<path d="m12 3 9 5-9 5-9-5 9-5z"/><path d="m3 12 9 5 9-5"/><path d="m3 16 9 5 9-5"/>',
    "telegram": '<path d="m21 4-3 16-6-4-3 3-1-6 10-7-12 6-4-1 19-7z"/>',
    "instagram": '<rect x="3" y="3" width="18" height="18" rx="5"/><circle cx="12" cy="12" r="4"/><path d="M17.5 7h.01"/>',
    "link": '<path d="M10 13a5 5 0 0 0 7.1 0l2-2a5 5 0 0 0-7.1-7.1l-1.1 1.1"/><path d="M14 11a5 5 0 0 0-7.1 0l-2 2A5 5 0 0 0 12 20.1l1.1-1.1"/>',
    "copy": '<rect x="9" y="9" width="11" height="11" rx="2"/><path d="M5 15H4a1 1 0 0 1-1-1V4a1 1 0 0 1 1-1h10a1 1 0 0 1 1 1v1"/>',
}


def icon(name: str, cls: str = "icon") -> str:
    body = ICONS.get(name, ICONS["sparkles"])
    return (
        f'<svg class="{cls}" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        f'stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{body}</svg>'
    )


def esc(value: object) -> str:
    return html.escape(str(value), quote=True)


def logo_mark(cls: str = "brand-mark") -> str:
    return (
        f'<svg class="{cls}" viewBox="0 0 32 32" aria-hidden="true">'
        '<path d="M16 1.5l2.9 11.6L30.5 16l-11.6 2.9L16 30.5l-2.9-11.6L1.5 16l11.6-2.9z" fill="currentColor"/>'
        "</svg>"
    )


def date_ru(iso: str) -> str:
    try:
        d = dt.date.fromisoformat(iso)
        return f"{d.day} {MONTHS[d.month]} {d.year}"
    except Exception:
        return iso


def reading_label(minutes: int | str) -> str:
    return f"{minutes} мин чтения"


def rub_amount(ctx: Ctx, usd: float) -> str:
    rate = float(ctx.site.get("pricing", {}).get("usdRub", 100))
    rub = int(round(float(usd) * rate / 10.0) * 10)
    return f"{rub:,}".replace(",", "\u202f") + " ₽"


def rub_price(ctx: Ctx, tool: dict) -> str:
    if tool.get("priceRub"):
        return str(tool["priceRub"])
    usd = tool.get("priceUsd")
    if usd is None:
        return ""
    if float(usd) == 0:
        return "0 ₽"
    unit = tool.get("priceUnit", "мес")
    return f"≈ {rub_amount(ctx, usd)}/{unit}"


def byn_amount(ctx: Ctx, usd: float) -> str:
    rate = float(ctx.site.get("pricing", {}).get("usdByn", 2.995))
    byn = float(usd) * rate
    if byn >= 100:
        byn = round(byn)
        value = f"{byn:,.0f}"
    elif byn >= 10:
        byn = round(byn, 1)
        value = f"{byn:,.1f}"
    else:
        byn = round(byn, 2)
        value = f"{byn:,.2f}"
    return value.replace(",", "\u202f").replace(".", ",") + " BYN"


def byn_price(ctx: Ctx, tool: dict) -> str:
    if tool.get("priceByn"):
        return str(tool["priceByn"])
    usd = tool.get("priceUsd")
    if usd is None:
        return ""
    if float(usd) == 0:
        return "0 BYN"
    unit = tool.get("priceUnit", "мес")
    return f"≈ {byn_amount(ctx, usd)}/{unit}"


def price_line(ctx: Ctx, tool: dict) -> str:
    rub = rub_price(ctx, tool)
    byn = byn_price(ctx, tool)
    if rub and byn and rub != byn:
        return f"{rub} · {byn}"
    return rub or byn


PLAN_LABELS = {
    "free": "Бесплатный тариф",
    "trial": "Пробный период",
    "none": "Только платный тариф",
    "unknown": "Требует проверки",
}


def plan_kind(tool: dict) -> str:
    evidence = tool.get("pricingEvidence") or {}
    if evidence.get("freeKind") in PLAN_LABELS:
        return evidence["freeKind"]
    if tool.get("freePlan"):
        return "free"
    return "trial" if tool.get("pricingType") == "trial" else "none"


ACCESS_LABELS = {
    "without_vpn": "Без VPN",
    "vpn": "Нужен VPN",
    "blocked": "Недоступен из РФ",
}


def access_pills(tool: dict) -> str:
    pills = []
    access = tool.get("russiaAccess", "")
    if access == "without_vpn":
        pills.append('<span class="access-pill is-ok">Без VPN в РФ</span>')
    elif access == "vpn":
        pills.append('<span class="access-pill is-warn">Нужен VPN в РФ</span>')
    elif access == "blocked":
        pills.append('<span class="access-pill is-bad">Недоступен из РФ</span>')
    if tool.get("russianUI"):
        pills.append('<span class="access-pill is-ok">RU</span>')
    if tool.get("ruCard"):
        pills.append('<span class="access-pill is-ok">Карта РФ</span>')
    return f'<div class="tool-access">{"".join(pills)}</div>' if pills else ""


def access_fact_rows(ctx: Ctx, tool: dict) -> str:
    access = tool.get("russiaAccess", "")
    access_label = ACCESS_LABELS.get(access, "Уточняйте")
    rows = [
        ("Доступ из РФ", access_label),
        ("Русский интерфейс", "Да" if tool.get("russianUI") else "Нет"),
        ("Оплата картой РФ", "Да" if tool.get("ruCard") else "Нет"),
        ("Цена", price_line(ctx, tool) or "Уточняйте"),
        ("Проверено", date_ru(tool.get("checked", tool.get("updated", "")))),
    ]
    return "".join(f"<div><dt>{esc(label)}</dt><dd>{esc(value)}</dd></div>" for label, value in rows)


def plural(n: int, forms: tuple[str, str, str]) -> str:
    n = abs(int(n))
    if n % 10 == 1 and n % 100 != 11:
        return forms[0]
    if 2 <= n % 10 <= 4 and not (12 <= n % 100 <= 14):
        return forms[1]
    return forms[2]


def contrast_ink(hex_color: str) -> str:
    value = hex_color.lstrip("#")
    if len(value) == 3:
        value = "".join(ch * 2 for ch in value)
    try:
        r, g, b = (int(value[i : i + 2], 16) for i in (0, 2, 4))
    except Exception:
        return "#ffffff"
    luminance = (0.2126 * r + 0.7152 * g + 0.0722 * b) / 255
    return "#11130f" if luminance > 0.68 else "#ffffff"


class Ctx:
    def __init__(
        self,
        root: Path,
        out: Path,
        site: dict,
        categories: list[dict],
        tools: list[dict],
        guides: list[dict],
        pages: list[dict],
        glossary: list[dict] | None = None,
        changelog: list[dict] | None = None,
        stacks: list[dict] | None = None,
        comparisons: list[dict] | None = None,
        newsletters: list[dict] | None = None,
    ):
        self.root = root
        self.out = out
        self.site = site
        self.categories = categories
        self.tools = tools
        self.guides = guides
        self.pages = pages
        self.glossary = glossary or []
        self.changelog = changelog or []
        self.stacks = stacks or []
        self.comparisons = comparisons or []
        self.newsletters = newsletters or []
        self.tool_map = {t["slug"]: t for t in tools}
        self.category_map = {c["slug"]: c for c in categories}
        self.guide_map = {g["slug"]: g for g in guides}
        self.page_map = {p["slug"]: p for p in pages}
        self.glossary_map = {g["slug"]: g for g in (glossary or [])}
        self.stack_map = {s["slug"]: s for s in (stacks or [])}
        self.newsletter_map = {n["slug"]: n for n in (newsletters or [])}
        self.prefix = ""
        self.page_path = "index.html"
        self.active = ""

    def set_page(self, path: str, active: str = "") -> None:
        self.page_path = path
        self.prefix = "../" * path.count("/")
        self.active = active

    def u(self, path: str) -> str:
        if path.startswith("http") or path.startswith("#") or path.startswith("mailto:"):
            return path
        return f"{self.prefix}{path}"

    def canonical(self, path: str | None = None) -> str:
        base = str(self.site["url"]).rstrip("/")
        path = path or self.page_path
        if path == "index.html":
            return base + "/"
        return f"{base}/{path}"

    def tool(self, slug: str) -> dict:
        return self.tool_map[slug]

    def category(self, slug: str) -> dict:
        return self.category_map[slug]

    def guide(self, slug: str) -> dict:
        return self.guide_map[slug]

    def category_name(self, slug: str) -> str:
        return self.category_map.get(slug, {}).get("name", "Категория")

    def tools_in_category(self, slug: str) -> list[dict]:
        return [t for t in self.tools if t["category"] == slug]

    def featured_tools(self) -> list[dict]:
        ranked = sorted(self.tools, key=lambda t: (-int(bool(t.get("featured"))), -float(t["rating"]), t["name"].lower()))
        return ranked

    def latest_guides(self) -> list[dict]:
        return sorted(self.guides, key=lambda g: g.get("date", ""), reverse=True)

    def new_tools(self, limit: int = 6) -> list[dict]:
        """Curated new arrivals for the home page, newest first.

        ``newToolSlugs`` in site.json lets the editor choose the six cards
        without duplicating tool data. Unknown slugs are skipped.
        """
        slugs = [str(slug) for slug in self.site.get("newToolSlugs", []) if slug]
        picked = [self.tool_map[slug] for slug in slugs if slug in self.tool_map]
        if picked:
            return picked[:limit]
        ranked = sorted(
            (tool for tool in self.tools if tool.get("added")),
            key=lambda tool: (tool.get("added", ""), float(tool.get("rating", 0))),
            reverse=True,
        )
        return ranked[:limit]


def theme_script() -> str:
    return """<script>
(function(){try{var k='stacklight:theme';var t=localStorage.getItem(k);if(t){t=t.replace(/^"|"$/g,'')}if(t!=='dark'&&t!=='light'){t=window.matchMedia&&window.matchMedia('(prefers-color-scheme: dark)').matches?'dark':'light'}document.documentElement.dataset.theme=t;}catch(e){}})();
document.documentElement.classList.add('js');
</script>"""


def consent_required(site: dict) -> bool:
    """True when the site loads third-party scripts or asks for a choice."""
    monetization = site.get("monetization", {})
    return bool(
        monetization.get("consentBanner")
        or monetization.get("metricsEndpoint")
        or monetization.get("adsenseClient")
        or monetization.get("yandexMetrikaId")
        or monetization.get("ga4Id")
        or monetization.get("plausibleDomain")
    )


def analytics_head(ctx: Ctx) -> str:
    """Emit analytics configuration only.

    Third-party scripts are loaded by app.js after the visitor explicitly
    accepts analytics. This keeps Metrika, GA4, Plausible and AdSense from
    setting cookies before consent.
    """
    m = ctx.site.get("monetization", {})
    config = {}
    if m.get("metricsEndpoint") == "/api/metrics.php":
        config["metrics"] = m["metricsEndpoint"]
    adsense = str(m.get("adsenseClient", "")).strip()
    if adsense:
        config["adsense"] = adsense
    plausible = str(m.get("plausibleDomain", "")).strip()
    if plausible:
        config["plausible"] = plausible
    ga4 = str(m.get("ga4Id", "")).strip()
    if ga4:
        config["ga4"] = ga4
    metrika = str(m.get("yandexMetrikaId", "")).strip()
    if metrika.isdigit():
        config["metrika"] = metrika
    if not config:
        return ""
    payload = json.dumps(config, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    return f"<script>window.__stacklightAnalytics={payload};</script>"


def verification_head(ctx: Ctx) -> str:
    verification = ctx.site.get("verification", {})
    out = []
    yandex = str(verification.get("yandex", "")).strip()
    if yandex:
        out.append(f'<meta name="yandex-verification" content="{esc(yandex)}">')
    google = str(verification.get("google", "")).strip()
    if google:
        out.append(f'<meta name="google-site-verification" content="{esc(google)}">')
    return "\n".join(out)


def seo_schema(ctx: Ctx, schemas: list[dict] | None) -> str:
    if not schemas:
        return ""
    blocks = []
    for schema in schemas:
        payload = json.dumps(schema, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
        blocks.append(f'<script type="application/ld+json">{payload}</script>')
    return "\n".join(blocks)


def social_urls(ctx: Ctx) -> list[str]:
    social = ctx.site.get("social") or {}
    candidates = [
        ctx.site.get("telegram"),
        social.get("telegram"),
        social.get("instagram"),
        social.get("youtube"),
        social.get("x"),
        social.get("linkedin"),
    ]
    urls: list[str] = []
    for value in candidates:
        url = str(value or "").strip()
        if url.startswith("https://") and url not in urls:
            urls.append(url)
    return urls


def organization_schema(ctx: Ctx) -> dict:
    base = str(ctx.site["url"]).rstrip("/")
    schema = {
        "@context": "https://schema.org",
        "@type": "Organization",
        "name": "Stacklight",
        "url": base + "/",
        "logo": base + "/assets/icon-512.png",
        "description": ctx.site["description"],
    }
    urls = social_urls(ctx)
    if urls:
        schema["sameAs"] = urls
    return schema


def website_schema(ctx: Ctx) -> dict:
    base = str(ctx.site["url"]).rstrip("/")
    return {
        "@context": "https://schema.org",
        "@type": "WebSite",
        "name": "Stacklight",
        "url": base + "/",
        "description": ctx.site["description"],
        "inLanguage": "ru-RU",
        "publisher": {"@type": "Organization", "name": "Stacklight"},
    }


def webpage_schema(ctx: Ctx, name: str, description: str, page_type: str = "WebPage") -> dict:
    base = str(ctx.site["url"]).rstrip("/")
    return {
        "@context": "https://schema.org",
        "@type": page_type,
        "name": name,
        "description": description,
        "url": ctx.canonical(),
        "isPartOf": {"@type": "WebSite", "name": "Stacklight", "url": base + "/"},
        "inLanguage": "ru-RU",
        "dateModified": ctx.site.get("pricing", {}).get("updated", "2026-11-16"),
    }


def item_list_schema(ctx: Ctx, name: str, items: list[tuple[str, str]], description: str = "") -> dict:
    base = str(ctx.site["url"]).rstrip("/")
    elements = []
    for i, (item_name, path) in enumerate(items, start=1):
        url = base + "/" if path == "index.html" else f"{base}/{path}"
        elements.append({"@type": "ListItem", "position": i, "name": item_name, "url": url})
    payload = {
        "@context": "https://schema.org",
        "@type": "ItemList",
        "name": name,
        "url": ctx.canonical(),
        "numberOfItems": len(elements),
        "itemListElement": elements,
    }
    if description:
        payload["description"] = description
    return payload


def faq_schema(items: list[tuple[str, str]]) -> dict:
    plain = lambda text: re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", text)).strip()
    return {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {
                "@type": "Question",
                "name": plain(question),
                "acceptedAnswer": {"@type": "Answer", "text": plain(answer)},
            }
            for question, answer in items
        ],
    }


def application_schema(ctx: Ctx, tool: dict) -> dict:
    base = str(ctx.site["url"]).rstrip("/")
    payload = {
        "@context": "https://schema.org",
        "@type": "SoftwareApplication",
        "name": tool["name"],
        "applicationCategory": "BusinessApplication",
        "applicationSubCategory": ctx.category_name(tool["category"]),
        "operatingSystem": "Web",
        "description": tool.get("summary", tool.get("tagline", "")),
        "url": f"{base}/tools/{tool['slug']}.html",
        "sameAs": tool.get("website", ""),
        "inLanguage": "ru-RU",
        "featureList": tool.get("useCases", []),
        "author": {"@type": "Organization", "name": "Stacklight", "url": base + "/"},
    }
    price = tool.get("priceUsd")
    if price:
        payload["offers"] = {
            "@type": "Offer",
            "price": price,
            "priceCurrency": "USD",
            "category": "subscription",
            "url": tool.get("website", ""),
        }
    return payload


def breadcrumb_schema(ctx: Ctx, items: list[tuple[str, str]]) -> dict:
    base = str(ctx.site["url"]).rstrip("/")
    elements = []
    for i, (name, path) in enumerate(items, start=1):
        url = base + "/" if path == "index.html" else f"{base}/{path}"
        elements.append({"@type": "ListItem", "position": i, "name": name, "item": url})
    return {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": elements}


def tool_review_schema(ctx: Ctx, tool: dict) -> dict:
    base = str(ctx.site["url"]).rstrip("/")
    return {
        "@context": "https://schema.org",
        "@type": "Review",
        "name": f"Обзор {tool['name']}",
        "itemReviewed": {
            "@type": "SoftwareApplication",
            "name": tool["name"],
            "applicationCategory": "BusinessApplication",
            "operatingSystem": "Web",
            "url": tool.get("affiliateUrl") or tool["website"],
            "description": tool["summary"],
        },
        "author": {"@type": "Organization", "name": "Stacklight", "url": base + "/"},
        "publisher": {"@type": "Organization", "name": "Stacklight", "url": base + "/"},
        "image": f"{base}/assets/og/tools/{tool['slug']}.png",
        "datePublished": tool.get("updated", "2026-11-16"),
        "dateModified": tool.get("updated", "2026-11-16"),
        "reviewRating": {
            "@type": "Rating",
            "ratingValue": tool["rating"],
            "bestRating": 5,
            "worstRating": 1,
        },
        "reviewBody": tool["verdict"],
    }


def article_schema(ctx: Ctx, guide: dict) -> dict:
    base = str(ctx.site["url"]).rstrip("/")
    return {
        "@context": "https://schema.org",
        "@type": "Article",
        "headline": guide["title"],
        "description": guide["description"],
        "datePublished": guide.get("date", "2026-11-01"),
        "dateModified": guide.get("updated", guide.get("date", "2026-11-01")),
        "author": {"@type": "Organization", "name": "Stacklight", "url": base + "/"},
        "publisher": {
            "@type": "Organization",
            "name": "Stacklight",
            "logo": {"@type": "ImageObject", "url": base + "/assets/icon-512.png"},
        },
        "mainEntityOfPage": f"{base}/guides/{guide['slug']}.html",
        "image": f"{base}/assets/og/guides/{guide['slug']}.png",
        "articleSection": guide.get("tag", "Гайд"),
        "keywords": ", ".join([guide.get("tag", "AI")] + [t.replace("-", " ") for t in guide.get("tools", [])]),
        "wordCount": len(str(guide.get("content", "")).split()),
        "inLanguage": "ru-RU",
    }


def og_image_for(page_path: str) -> str:
    """Return the generated social card for a page path."""
    if page_path in ("index.html", "404.html"):
        return "assets/og.png"
    if page_path.endswith("/index.html"):
        section = page_path.split("/")[0]
        return f"assets/og/pages/{section}.png"
    if "/" in page_path:
        section, name = page_path.split("/", 1)
        if section in {"tools", "categories", "guides", "stacks", "comparisons", "alternatives", "newsletter"}:
            return f"assets/og/{section}/{name.removesuffix('.html')}.png"
    stem = page_path.removesuffix(".html")
    return f"assets/og/pages/{stem}.png"


def layout(
    ctx: Ctx,
    title: str,
    description: str,
    content: str,
    *,
    body_class: str = "",
    schemas: list[dict] | None = None,
    extra_head: str = "",
    append_brand: bool = True,
    og_type: str = "website",
    og_image_path: str = "",
    robots: str = "index, follow, max-image-preview:large",
) -> str:
    full_title = f"{title} — Stacklight" if append_brand and "Stacklight" not in title else title
    canonical = ctx.canonical()
    base = str(ctx.site["url"]).rstrip("/")
    og_image = f"{base}/{(og_image_path or og_image_for(ctx.page_path)).lstrip('/')}"
    fonts = (
        f'<link rel="preload" href="{ctx.u("assets/fonts/onest-cyr.woff2")}" as="font" type="font/woff2" crossorigin>'
        f'<link rel="preload" href="{ctx.u("assets/fonts/lora-cyr.woff2")}" as="font" type="font/woff2" crossorigin>'
    )
    schemas = schemas or []
    if not any(s.get("@type") == "Organization" for s in schemas):
        schemas = [organization_schema(ctx), website_schema(ctx)] + schemas
    consent = consent_required(ctx.site)
    cookie = ""
    if consent:
        cookie = f"""
<div class="cookie-banner" data-cookie-banner hidden>
  <p><strong>Коротко о cookies.</strong> Настройки, сохранённые инструменты и сравнения хранятся локально. Обезличенная аналитика включается только после вашего согласия. Партнёрские ссылки могут ставить cookie сервисов, на которые вы переходите. <a href="{ctx.u('privacy.html')}">Подробнее</a>.</p>
  <div class="cookie-actions"><button class="btn btn-sm btn-dark" type="button" data-cookie-accept>Принять всё</button><button class="btn btn-sm btn-outline" type="button" data-cookie-reject>Только необходимое</button></div>
</div>"""
    interactive_script = ""
    if ctx.page_path in {"compare.html", "quiz.html"}:
        interactive_script = f'<script src="{ctx.u("assets/interactive-data.js")}" defer></script>'
    return f"""<!doctype html>
<html lang="ru" data-theme="light">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(full_title)}</title>
<meta name="description" content="{esc(description)}">
<link rel="canonical" href="{esc(canonical)}">
<meta name="robots" content="{esc(robots)}">
{verification_head(ctx)}
<meta name="theme-color" content="#f3efe6">
<meta property="og:type" content="{esc(og_type)}">
<meta property="og:site_name" content="Stacklight">
<meta property="og:title" content="{esc(full_title)}">
<meta property="og:description" content="{esc(description)}">
<meta property="og:url" content="{esc(canonical)}">
<meta property="og:image" content="{esc(og_image)}">
<meta property="og:image:type" content="image/png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{esc(full_title)}">
<meta property="og:locale" content="ru_RU">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{esc(full_title)}">
<meta name="twitter:description" content="{esc(description)}">
<meta name="twitter:image" content="{esc(og_image)}">
<meta name="twitter:image:alt" content="{esc(full_title)}">
<link rel="icon" href="{ctx.u('assets/favicon.svg')}" type="image/svg+xml">
<link rel="icon" href="{ctx.u('assets/favicon.ico')}" sizes="any">
<link rel="apple-touch-icon" href="{ctx.u('assets/icon-180.png')}">
<link rel="manifest" href="{ctx.u('manifest.webmanifest')}">
<link rel="alternate" type="application/rss+xml" title="Stacklight — гайды" href="{ctx.u('rss.xml')}">
{fonts}
<link rel="stylesheet" href="{ctx.u('assets/styles.css')}">
{theme_script()}
{analytics_head(ctx)}
{seo_schema(ctx, schemas)}
{extra_head}
</head>
<body class="{esc(body_class)}">
<a class="skip-link" href="#main">Перейти к содержанию</a>
<div class="page-grain" aria-hidden="true"></div>
{header(ctx)}
<main id="main">
{content}
</main>
{footer(ctx)}
{search_dialog(ctx)}
{compare_tray(ctx)}
{cookie}
<div class="toast" data-toast role="status" aria-live="polite"></div>
<script>window.STACKLIGHT_BASE="{ctx.prefix}";</script>
<script src="{ctx.u('assets/tools-data.js')}" defer></script>
{interactive_script}
<script src="{ctx.u('assets/app.js')}" defer></script>
</body>
</html>"""


def header(ctx: Ctx) -> str:
    nav_links = []
    for item in ctx.site.get("nav", []):
        href = item["href"]
        if href.endswith("/"):
            href += "index.html"
        active = item.get("match") == ctx.active
        aria = ' aria-current="page"' if active else ""
        nav_links.append(f'<a class="nav-link{" is-active" if active else ""}" href="{ctx.u(href)}"{aria}>{esc(item["label"])}</a>')
    nav_html = "\n".join(nav_links)
    return f"""
<header class="site-header" data-header>
  <div class="container header-inner">
    <a class="brand" href="{ctx.u('index.html')}" aria-label="Stacklight — на главную">
      {logo_mark()}
      <span class="brand-word">stacklight</span>
    </a>
    <nav class="main-nav" aria-label="Основная навигация">
      {nav_html}
    </nav>
    <div class="header-actions">
      <button class="icon-btn search-btn" type="button" data-search-open aria-label="Открыть поиск">
        {icon('search')}<span class="search-kbd">/</span>
      </button>
      <a class="icon-btn saved-link" href="{ctx.u('saved.html')}" aria-label="Сохранённые инструменты">
        {icon('bookmark')}<span class="saved-count" data-saved-count hidden>0</span>
      </a>
      <button class="icon-btn theme-toggle" type="button" data-theme-toggle aria-label="Включить тёмную тему" aria-pressed="false">
        <span class="theme-icon theme-icon-sun">{icon('sun')}</span>
        <span class="theme-icon theme-icon-moon">{icon('moon')}</span>
      </button>
      <a class="btn btn-sm btn-accent header-cta" href="{ctx.u('compare.html')}">Собрать стек {icon('arrow-up-right', 'icon icon-xs')}</a>
      <button class="icon-btn menu-toggle" type="button" data-menu-toggle aria-label="Открыть меню" aria-expanded="false">
        {icon('menu')}
      </button>
    </div>
  </div>
  <div class="mobile-menu" data-mobile-menu hidden>
    <nav class="mobile-nav" aria-label="Мобильная навигация">
      {nav_html}
      <a class="nav-link" href="{ctx.u('saved.html')}">Сохранённое</a>
      <a class="nav-link" href="{ctx.u('contact.html')}">Контакты</a>
    </nav>
    <div class="mobile-menu-foot">
      <a class="btn btn-accent btn-block" href="{ctx.u('compare.html')}">Собрать стек</a>
      <p>Независимый AI-каталог. Без pay-to-play.</p>
    </div>
  </div>
</header>"""


def footer(ctx: Ctx) -> str:
    cats = "".join(
        f'<a href="{ctx.u("categories/" + c["slug"] + ".html")}">{esc(c["name"])}</a>' for c in ctx.categories[:5]
    )
    guides = "".join(
        f'<a href="{ctx.u("guides/" + g["slug"] + ".html")}">{esc(g["title"])}</a>' for g in ctx.latest_guides()[:3]
    )
    year = 2026
    social = ctx.site.get("social") or {}
    telegram = str(ctx.site.get("telegram") or social.get("telegram") or "").strip()
    social_items = []
    if telegram.startswith("https://"):
        social_items.append(("telegram", "Telegram", telegram))
    instagram = str(social.get("instagram") or "").strip()
    if instagram.startswith("https://"):
        social_items.append(("instagram", "Instagram", instagram))
    social_nav = ""
    if social_items:
        social_links = "".join(
            f'<a href="{esc(url)}" target="_blank" rel="noopener">'
            f'{icon(name, "icon icon-xs")} {label}</a>'
            for name, label, url in social_items
        )
        social_nav = f'\n        <nav class="footer-social" aria-label="Stacklight в соцсетях">{social_links}</nav>'
    cookie_settings = (
        '<button type="button" class="footer-cookie-settings" data-cookie-settings>Настройки cookies</button>'
        if consent_required(ctx.site)
        else ""
    )
    return f"""
<footer class="site-footer">
  <div class="container">
    <div class="footer-top">
      <div class="footer-brand">
        <a class="brand brand-footer" href="{ctx.u('index.html')}">
          {logo_mark()}<span class="brand-word">stacklight</span>
        </a>
        <p class="footer-lead">AI-инструменты, которые окупаются. Независимые обзоры, реальные цены и готовые стеки для малого бизнеса.</p>
        <div class="footer-badges">
          <span>Без pay-to-play</span><span>Партнёрские ссылки помечены</span>
        </div>{social_nav}
        <nav class="footer-services" aria-label="Сервисы Stacklight">
          <a href="{ctx.u('quiz.html')}">Подбор стека</a>
          <a href="{ctx.u('stacks/index.html')}">Готовые стеки</a>
          <a href="{ctx.u('calculator.html')}">Калькулятор</a>
          <a href="{ctx.u('free.html')}">Бесплатные</a>
          <a href="{ctx.u('glossary.html')}">Словарь</a>
        </nav>
      </div>
      <div class="footer-col">
        <h3>Каталог</h3>
        <a href="{ctx.u('tools/index.html')}">Все инструменты</a>
        <a href="{ctx.u('categories/index.html')}">Категории</a>
        <a href="{ctx.u('alternatives/index.html')}">Альтернативы</a>
        <a href="{ctx.u('comparisons/index.html')}">Сравнения</a>
        {cats}
      </div>
      <div class="footer-col">
        <h3>Читать</h3>
        {guides}
        <a href="{ctx.u('guides/index.html')}">Все гайды</a>
        <a href="{ctx.u('newsletter/index.html')}">Рассылка</a>
      </div>
      <div class="footer-col">
        <h3>Проект</h3>
        <a href="{ctx.u('about.html')}">О Stacklight</a>
        <a href="{ctx.u('methodology.html')}">Методика оценок</a>
        <a href="{ctx.u('implementation.html')}">Внедрение AI</a>
        <a href="{ctx.u('mediakit.html')}">Медиакит</a>
        <a href="{ctx.u('changelog.html')}">Что нового</a>
        <a href="{ctx.u('partners.html')}">Реклама и партнёрство</a>
        <a href="{ctx.u('contact.html')}">Контакты</a>
        <a href="{ctx.u('rss.xml')}">RSS</a>
      </div>
    </div>
    <div class="footer-newsletter">
      <div>
        <span class="eyebrow">Письмо по понедельникам</span>
        <h2>Один стек, один разбор, ноль шума.</h2>
        <p>Короткий дайджест для тех, кто внедряет AI, а не коллекционирует подписки.</p>
        <a class="footer-newsletter-archive" href="{ctx.u('newsletter/index.html')}">Читать архив выпусков {icon('arrow-right', 'icon icon-xs')}</a>
      </div>
      {newsletter_form(ctx, compact=True)}
    </div>
    <div class="footer-bottom">
      <p>© {year} Stacklight. Независимый редакционный проект.</p>
      <div class="footer-legal">
        <a href="{ctx.u('privacy.html')}">Конфиденциальность</a>
        <a href="{ctx.u('terms.html')}">Условия</a>
        <a href="{ctx.u('disclosure.html')}">Раскрытие партнёрских ссылок</a>
        {cookie_settings}
      </div>
      <a class="back-top" href="#main">Наверх {icon('chevron-up', 'icon icon-xs')}</a>
    </div>
  </div>
  <div class="footer-word" aria-hidden="true">stacklight</div>
</footer>"""


def newsletter_form(ctx: Ctx, compact: bool = False) -> str:
    email = ctx.site.get("contactEmail", "")
    cls = "newsletter-form is-compact" if compact else "newsletter-form"
    return f"""
<form class="{cls}" method="post" data-newsletter data-endpoint="{esc(ctx.site.get('monetization', {}).get('newsletterEndpoint', ''))}" data-email="{esc(email)}" novalidate>
  <label class="sr-only" for="newsletter-email-{ 'compact' if compact else 'main' }">Email</label>
  <input id="newsletter-email-{ 'compact' if compact else 'main' }" type="email" name="email" placeholder="you@company.com" autocomplete="email" required>
  <div class="hp-field" aria-hidden="true"><label for="newsletter-site-{ 'compact' if compact else 'main' }">Сайт</label><input id="newsletter-site-{ 'compact' if compact else 'main' }" type="text" name="website" tabindex="-1" autocomplete="off"></div>
  <button class="btn btn-dark" type="submit">Подписаться {icon('arrow-right', 'icon icon-xs')}</button>
  <p class="form-note">Один выпуск в неделю. После отправки придёт письмо для подтверждения. <a href="{ctx.u('privacy.html')}">Политика</a>.</p>
</form>"""


def newsletter_inline(ctx: Ctx) -> str:
    return f"""
<div class="newsletter-inline">
  <div class="newsletter-inline-copy">
    <span class="eyebrow">Рассылка</span>
    <h2>Один стек, один разбор, ноль шума.</h2>
    <p>Короткое письмо по понедельникам. Для тех, кто внедряет AI, а не коллекционирует подписки.</p>
  </div>
  {newsletter_form(ctx)}
</div>"""


TRUST_COPY = {
    "tool": "Проверили цену, бесплатный тариф, доступ из России и сценарии использования. Оценка редакционная: партнёрство не влияет на баллы и место в каталоге.",
    "guide": "Материал подготовила редакция Stacklight. Перед публикацией проверяем ссылки, цены и доступность сервисов. Партнёрские ссылки помечаем, но они не меняют выводы.",
    "comparison": "Сравнение собрано по публичным тарифам, документации и нашей методике. Мы не продаём места в сравнениях и не скрываем ограничения инструментов.",
    "stack": "Стек собран под рабочую роль, а не под рекламный бюджет. Для каждого инструмента указаны цена, доступ из России и причина, зачем он нужен в наборе.",
}


def trust_panel(ctx: Ctx, kind: str = "guide", updated: str = "2026-11-16") -> str:
    copy = TRUST_COPY.get(kind, TRUST_COPY["guide"])
    subject = quote("Сообщить об ошибке на Stacklight")
    return f"""
<aside class="trust-panel" aria-label="Редакционная информация">
  <div class="trust-head">
    <span class="trust-avatar" aria-hidden="true">SL</span>
    <div class="trust-who"><strong>Редакция Stacklight</strong><span>Независимый AI-каталог</span></div>
    <span class="trust-badge">{icon('check', 'icon icon-xs')} Проверено вручную</span>
  </div>
  <div class="trust-body">
    <p>{esc(copy)}</p>
    <dl class="trust-facts">
      <div><dt>Обновлено</dt><dd><time datetime="{esc(updated)}">{date_ru(updated)}</time></dd></div>
      <div><dt>Что проверяем</dt><dd>Цену, доступ, функции</dd></div>
    </dl>
  </div>
  <div class="trust-links">
    <a class="text-link" href="{ctx.u('methodology.html')}">Методика оценок {icon('arrow-right', 'icon icon-xs')}</a>
    <a class="text-link" href="{ctx.u('disclosure.html')}">Как мы зарабатываем {icon('arrow-right', 'icon icon-xs')}</a>
    <a class="text-link" href="mailto:{esc(ctx.site['contactEmail'])}?subject={subject}">Сообщить об ошибке {icon('arrow-right', 'icon icon-xs')}</a>
  </div>
</aside>"""


def search_dialog(ctx: Ctx) -> str:
    return f"""
<div class="search-dialog" data-search-dialog hidden>
  <div class="search-backdrop" data-search-close></div>
  <div class="search-panel" role="dialog" aria-modal="true" aria-label="Поиск по каталогу">
    <div class="search-input-row">
      {icon('search', 'icon')}
      <input type="search" placeholder="Найти инструмент, задачу или категорию…" autocomplete="off" data-search-input aria-label="Поиск">
      <button class="search-close" type="button" data-search-close aria-label="Закрыть поиск">{icon('x', 'icon')}</button>
    </div>
    <div class="search-results" data-search-results></div>
    <div class="search-foot">
      <span><kbd>↑</kbd><kbd>↓</kbd> навигация</span>
      <span><kbd>Enter</kbd> открыть</span>
      <span><kbd>Esc</kbd> закрыть</span>
    </div>
  </div>
</div>"""


def compare_tray(ctx: Ctx) -> str:
    return f"""
<div class="compare-tray" data-compare-tray hidden>
  <div class="compare-tray-inner">
    <div class="compare-tray-label">Сравнить <span data-compare-count>0</span> из 3</div>
    <div class="compare-tray-items" data-compare-items></div>
    <div class="compare-tray-actions">
      <button class="btn btn-sm btn-ghost" type="button" data-compare-clear>Очистить</button>
      <a class="btn btn-sm btn-accent" href="{ctx.u('compare.html')}">Открыть сравнение {icon('arrow-right', 'icon icon-xs')}</a>
    </div>
  </div>
</div>"""


def ad_slot(ctx: Ctx, label: str = "Реклама") -> str:
    adsense = ctx.site.get("monetization", {}).get("adsenseClient", "")
    slot = ctx.site.get("monetization", {}).get("adsenseSlot", "")
    if adsense:
        return f"""
<aside class="ad-slot ad-slot-network" aria-label="Реклама">
  <span class="ad-label">{esc(label)}</span>
  <ins class="adsbygoogle" style="display:block" data-ad-client="{esc(adsense)}" data-ad-slot="{esc(slot)}" data-ad-format="auto" data-full-width-responsive="true"></ins>
  <script>(adsbygoogle = window.adsbygoogle || []).push({{}});</script>
</aside>"""
    if not ctx.site.get("monetization", {}).get("showHouseAds", True):
        return ""
    return f"""
<aside class="ad-slot house-ad" aria-label="Партнёрское место">
  <div class="house-ad-copy">
    <span class="ad-label">Партнёрское место</span>
    <h3>Здесь может быть ваш продукт.</h3>
    <p>Один релевантный блок без поп-апов и обмана. Читатели видят пометку «Партнёр» — и это нормально.</p>
  </div>
  <a class="btn btn-dark" href="{ctx.u('partners.html')}">Условия размещения {icon('arrow-up-right', 'icon icon-xs')}</a>
</aside>"""


def tool_mark(ctx: Ctx, tool: dict, size: str = "md") -> str:
    color = tool.get("color", "#11130f")
    ink = contrast_ink(color)
    logo = str(tool.get("logo") or "").strip()
    if logo:
        return (
            f'<span class="tool-mark tool-mark-{size} tool-mark-logo" style="--brand:{esc(color)};--brand-ink:{ink}" aria-hidden="true">'
            f'<img src="{esc(ctx.u(logo))}" alt="" loading="lazy" decoding="async"></span>'
        )
    return (
        f'<span class="tool-mark tool-mark-{size}" style="--brand:{esc(color)};--brand-ink:{ink}" aria-hidden="true">'
        f'{esc(tool.get("mark", tool["name"][:2]))}</span>'
    )


def tool_card(ctx: Ctx, tool: dict, *, compact: bool = False, show_compare: bool = True) -> str:
    cat = ctx.category_name(tool["category"])
    badges = []
    if tool.get("sponsored"):
        badges.append('<span class="badge badge-partner">Партнёр</span>')
    for b in tool.get("badges", []):
        badges.append(f'<span class="badge">{esc(b)}</span>')
    badge_html = f'\n    <div class="tool-badges">{"".join(badges)}</div>' if badges else ""
    plan = plan_kind(tool)
    free = f'<span class="meta-item{" meta-free" if plan == "free" else ""}">{PLAN_LABELS[plan]}</span>'
    belarus = (tool.get("regions") or {}).get("BY", {})
    access_badges = access_pills(tool)
    if ctx.page_path == "tools/index.html":
        by_access = {
            "without_vpn": ("is-ok", "Доступен из Беларуси"),
            "vpn": ("is-warn", "Нужен VPN в Беларуси"),
            "blocked": ("is-bad", "Недоступен из Беларуси"),
        }
        tone, label = by_access.get(belarus.get("access"), ("is-warn", "Доступ из Беларуси не проверен"))
        access_badges = (
            f'<div data-catalog-ru>{access_badges}</div>'
            f'<div class="tool-access" data-catalog-by><span class="access-pill {tone}">{label}</span></div>'
        )
    compare_btn = ""
    if show_compare:
        compare_btn = f'<button class="card-icon" type="button" data-compare="{esc(tool["slug"])}" aria-label="Добавить {esc(tool["name"])} к сравнению" title="К сравнению">{icon("plus", "icon icon-xs")}</button>'
    return f"""
<article class="tool-card{" is-compact" if compact else ""}{" is-sponsored" if tool.get("sponsored") else ""}" data-tool-card data-slug="{esc(tool["slug"])}" data-category="{esc(tool["category"])}" data-pricing="{esc(tool["pricingType"])}" data-plan="{plan}" data-free="{str(plan == 'free').lower()}" data-access="{esc(tool.get("russiaAccess", ""))}" data-ru-ui="{str(bool(tool.get("russianUI"))).lower()}" data-ru-card="{str(bool(tool.get("ruCard"))).lower()}" data-by-access="{esc(belarus.get('access', 'unknown'))}" data-by-card="{esc(belarus.get('card', 'unknown'))}" data-price-usd="{esc(tool.get("priceUsd", ""))}" data-rating="{tool["rating"]}" data-name="{esc((tool["name"] + " " + tool["tagline"] + " " + cat + " " + tool.get("bestFor", "")).lower())}">
  <div class="tool-card-head">
    {tool_mark(ctx, tool)}
    <div class="tool-score"><span>{tool["rating"]}</span><small>/5</small></div>
  </div>
  <div class="tool-card-body">
    <div class="tool-kicker"><span>{esc(cat)}</span></div>
    <h3><a href="{ctx.u('tools/' + tool['slug'] + '.html')}">{esc(tool["name"])}</a></h3>
    <p class="tool-tagline">{esc(tool["tagline"])}</p>{badge_html}
    {access_badges}
    <div class="tool-meta"><span class="meta-item">{esc(tool["pricing"])}</span>{free}</div>
    <div class="tool-rub">{price_line(ctx, tool)}</div>
  </div>
  <div class="tool-card-foot">
    <a class="text-link" href="{ctx.u('tools/' + tool['slug'] + '.html')}">Обзор {icon('arrow-right', 'icon icon-xs')}</a>
    <div class="card-actions">
      <button class="card-icon" type="button" data-save="{esc(tool["slug"])}" aria-label="Сохранить {esc(tool["name"])}" aria-pressed="false">{icon("bookmark", "icon icon-xs")}</button>
      {compare_btn}
    </div>
  </div>
</article>"""


def inline_tool_card(ctx: Ctx, tool: dict) -> str:
    cat = ctx.category_name(tool["category"])
    return f"""
<div class="inline-tool">
  <div class="inline-tool-main">
    {tool_mark(ctx, tool, "sm")}
    <div>
      <div class="inline-tool-kicker">{esc(cat)} · {tool["rating"]}/5</div>
      <a class="inline-tool-name" href="{ctx.u('tools/' + tool['slug'] + '.html')}">{esc(tool["name"])}</a>
      <p>{esc(tool["tagline"])}</p>
    </div>
  </div>
  <a class="btn btn-sm btn-outline" href="{ctx.u('tools/' + tool['slug'] + '.html')}">Разбор {icon('arrow-right', 'icon icon-xs')}</a>
</div>"""


def category_card(ctx: Ctx, cat: dict) -> str:
    count = len(ctx.tools_in_category(cat["slug"]))
    return f"""
<a class="category-card" href="{ctx.u('categories/' + cat['slug'] + '.html')}" style="--accent:{esc(cat.get('accent', '#f0522b'))}">
  <div class="category-icon">{icon(cat.get("icon", "sparkles"))}</div>
  <div class="category-copy">
    <span class="category-count">{count} {plural(count, ('инструмент', 'инструмента', 'инструментов'))}</span>
    <h3>{esc(cat["name"])}</h3>
    <p>{esc(cat["job"])}</p>
  </div>
  <span class="category-arrow">{icon('arrow-up-right', 'icon icon-sm')}</span>
</a>"""


def score_bars(tool: dict) -> str:
    labels = {
        "value": "Ценность",
        "ease": "Простота",
        "depth": "Глубина",
        "transparency": "Прозрачность",
    }
    rows = []
    for key, label in labels.items():
        value = tool.get("scores", {}).get(key, 8)
        rows.append(
            f'<div class="score-row"><span class="score-label">{label}</span><span class="score-track"><span style="width:{int(value) * 10}%"></span></span><span class="score-value">{value}/10</span></div>'
        )
    return '<div class="score-bars">' + "".join(rows) + "</div>"


# ----------------------------- Markdown -----------------------------


def safe_url(url: str, *, external_only: bool = False) -> str:
    """Allow only http(s), mailto and relative links.

    Control characters and whitespace are stripped before the scheme check so
    that tricks such as ``java\\nscript:`` cannot bypass it.
    """
    value = url.strip()
    probe = re.sub(r"[\s\x00-\x1f\x7f]+", "", value).lower()
    match = re.match(r"^([a-z][a-z0-9+.-]*):", probe)
    if match:
        scheme = match.group(1)
        allowed = {"http", "https"} if external_only else {"http", "https", "mailto"}
        if scheme not in allowed:
            return "#"
    elif external_only:
        return "#"
    return value


def inline_md(text: str) -> str:
    code_tokens: list[str] = []

    def stash_code(match: re.Match) -> str:
        code_tokens.append(f"<code>{esc(match.group(1))}</code>")
        return f"\x00CODE{len(code_tokens) - 1}\x00"

    text = re.sub(r"`([^`]+)`", stash_code, text)
    text = esc(text)
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"(?<!\*)\*([^*]+?)\*(?!\*)", r"<em>\1</em>", text)

    def link(match: re.Match) -> str:
        label = match.group(1)
        url = safe_url(match.group(2))
        return f'<a href="{url}">{label}</a>'

    text = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", link, text)
    for i, token in enumerate(code_tokens):
        text = text.replace(f"\x00CODE{i}\x00", token)
    return text


def plain_md(text: str) -> str:
    text = re.sub(r"`([^`]+)`", r"\1", text)
    text = re.sub(r"\*\*(.+?)\*\*", r"\1", text)
    text = re.sub(r"\*([^*]+?)\*", r"\1", text)
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    return text.strip()


def md_to_html(text: str, ctx: Ctx, toc: list[tuple[str, str]] | None = None) -> str:
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    out: list[str] = []
    paragraph: list[str] = []
    h2_count = 0
    h3_count = 0
    i = 0

    def flush_paragraph() -> None:
        if paragraph:
            out.append(f"<p>{inline_md(' '.join(paragraph).strip())}</p>")
            paragraph.clear()

    while i < len(lines):
        raw = lines[i]
        line = raw.strip()

        if not line:
            flush_paragraph()
            i += 1
            continue

        # tool recommendation
        m = re.fullmatch(r"\[\[tool:([a-z0-9-]+)\]\]", line)
        if m:
            flush_paragraph()
            tool = ctx.tool_map.get(m.group(1))
            if tool:
                out.append(inline_tool_card(ctx, tool))
            i += 1
            continue

        if line.startswith("```"):
            flush_paragraph()
            i += 1
            code_lines = []
            while i < len(lines) and not lines[i].strip().startswith("```"):
                code_lines.append(lines[i])
                i += 1
            if i < len(lines):
                i += 1
            out.append(f'<pre><code>{esc(chr(10).join(code_lines))}</code></pre>')
            continue

        heading = re.match(r"^(#{2,3})\s+(.+)$", line)
        if heading:
            flush_paragraph()
            level = len(heading.group(1))
            label = heading.group(2).strip()
            if level == 2:
                h2_count += 1
                h3_count = 0
                hid = f"section-{h2_count}"
                toc.append((hid, plain_md(label))) if toc is not None else None
            else:
                h3_count += 1
                hid = f"section-{h2_count}-{h3_count}"
            out.append(f'<h{level} id="{hid}">{inline_md(label)}<a class="heading-anchor" href="#{hid}" aria-hidden="true" tabindex="-1">#</a></h{level}>')
            i += 1
            continue

        if line == "---":
            flush_paragraph()
            out.append("<hr>")
            i += 1
            continue

        if line.startswith("|") and i + 1 < len(lines) and re.match(r"^\|[\s\-:|]+\|$", lines[i + 1].strip()):
            flush_paragraph()
            header_cells = [c.strip() for c in line.strip("|").split("|")]
            i += 2
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                rows.append(cells)
                i += 1
            table = ['<div class="table-wrap"><table><thead><tr>']
            table.extend(f"<th>{inline_md(c)}</th>" for c in header_cells)
            table.append("</tr></thead><tbody>")
            for row in rows:
                table.append("<tr>" + "".join(f"<td>{inline_md(c)}</td>" for c in row) + "</tr>")
            table.append("</tbody></table></div>")
            out.append("".join(table))
            continue

        if line.startswith("> "):
            flush_paragraph()
            quote = []
            while i < len(lines) and lines[i].strip().startswith(">"):
                quote.append(lines[i].strip()[1:].strip())
                i += 1
            out.append(f"<blockquote><p>{inline_md(' '.join(quote))}</p></blockquote>")
            continue

        if re.match(r"^[-*]\s+", line):
            flush_paragraph()
            items = []
            while i < len(lines) and re.match(r"^[-*]\s+", lines[i].strip()):
                item = re.sub(r"^[-*]\s+", "", lines[i].strip())
                items.append(f"<li>{inline_md(item)}</li>")
                i += 1
            out.append("<ul>" + "".join(items) + "</ul>")
            continue

        if re.match(r"^\d+\.\s+", line):
            flush_paragraph()
            items = []
            while i < len(lines) and re.match(r"^\d+\.\s+", lines[i].strip()):
                item = re.sub(r"^\d+\.\s+", "", lines[i].strip())
                items.append(f"<li>{inline_md(item)}</li>")
                i += 1
            out.append("<ol>" + "".join(items) + "</ol>")
            continue

        paragraph.append(line)
        i += 1

    flush_paragraph()
    return "\n".join(out)
