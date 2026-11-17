"""Generate social preview images (1200x630 PNG) for Stacklight.

Run after ``python build.py``: reads content JSON, markdown guides and the
generated HTML for hub titles, then writes ``assets/og/**``.

Usage:
    python scripts/build_og.py [--only tools,guides] [--force]

Requires Pillow. Fonts are resolved from the system: Segoe UI/Georgia on
Windows, DejaVu/Liberation on Linux, Helvetica/Georgia on macOS.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
CONTENT = ROOT / "content"
OUT = ROOT / "assets" / "og"
DOCS = ROOT / "docs"

W, H = 1200, 630
PAPER = "#f2ede2"
PAPER_DEEP = "#e8e0cf"
CARD = "#faf6ec"
INK = "#1c1b19"
INK_SOFT = "#454337"
MUTED = "#5f5b51"
FAINT = "#6f6a5e"
LINE = "#d4ccbc"
ACCENT = "#c23a16"
ACCENT_LIGHT = "#e8b9a8"
DARK = "#181817"
OLIVE = "#5f6444"

FONT_PATHS = {
    "sans": [
        r"C:\Windows\Fonts\segoeui.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
        "/System/Library/Fonts/Helvetica.ttc",
    ],
    "sans_bold": [
        r"C:\Windows\Fonts\seguisb.ttf",
        r"C:\Windows\Fonts\segoeuib.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "/System/Library/Fonts/Helvetica.ttc",
    ],
    "serif": [
        r"C:\Windows\Fonts\georgia.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf",
        "/System/Library/Fonts/Georgia.ttf",
    ],
    "serif_italic": [
        r"C:\Windows\Fonts\georgiai.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Italic.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSerif-Italic.ttf",
        "/System/Library/Fonts/Georgia Italic.ttf",
    ],
}

_font_cache: dict[tuple[str, int], ImageFont.FreeTypeFont] = {}


def font(kind: str, size: int) -> ImageFont.FreeTypeFont:
    key = (kind, size)
    if key in _font_cache:
        return _font_cache[key]
    for raw in FONT_PATHS[kind]:
        path = Path(raw)
        if path.exists():
            resolved = ImageFont.truetype(str(path), size)
            _font_cache[key] = resolved
            return resolved
    raise SystemExit(f"No usable font found for {kind!r}. Set up system fonts or edit FONT_PATHS.")


def blend(hex_a: str, hex_b: str, amount: float) -> str:
    """Mix hex_a over hex_b; amount is the share of hex_a (0..1)."""
    a = hex_a.lstrip("#")
    b = hex_b.lstrip("#")
    out = []
    for i in (0, 2, 4):
        ca = int(a[i : i + 2], 16)
        cb = int(b[i : i + 2], 16)
        out.append(round(ca * amount + cb * (1 - amount)))
    return "#" + "".join(f"{v:02x}" for v in out)


def luminance(hex_color: str) -> float:
    raw = hex_color.lstrip("#")
    values = [int(raw[i : i + 2], 16) / 255 for i in (0, 2, 4)]

    def linear(c: float) -> float:
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4

    r, g, b = (linear(v) for v in values)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def ink_on(hex_color: str) -> str:
    return "#ffffff" if luminance(hex_color) < 0.42 else INK


def wrap(
    draw: ImageDraw.ImageDraw,
    text: str,
    fnt: ImageFont.FreeTypeFont,
    max_width: int,
    max_lines: int,
) -> list[str]:
    words = (text or "").split()
    lines: list[str] = []
    current = ""
    for word in words:
        trial = f"{current} {word}".strip()
        if draw.textlength(trial, font=fnt) <= max_width or not current:
            current = trial
        else:
            lines.append(current)
            current = word
            if len(lines) == max_lines:
                break
    if current and len(lines) < max_lines:
        lines.append(current)
    if len(" ".join(lines).split()) < len(words):
        # Some text did not fit: trim the last visible line and add an ellipsis.
        last = lines[-1]
        while last and draw.textlength(last + "…", font=fnt) > max_width:
            last = last[:-1]
        lines[-1] = last.rstrip(" ,.;:—-") + "…"
    return lines


def fit_title(
    draw: ImageDraw.ImageDraw,
    text: str,
    max_width: int,
    max_height: int,
    start: int = 76,
    minimum: int = 46,
) -> tuple[ImageFont.FreeTypeFont, list[str], int]:
    for size in range(start, minimum - 1, -2):
        fnt = font("sans_bold", size)
        probe = wrap(draw, text, fnt, max_width, 99)
        line_height = round(size * 1.1)
        if len(probe) <= 3 and len(probe) * line_height <= max_height:
            return fnt, probe, line_height
    fnt = font("sans_bold", minimum)
    lines = wrap(draw, text, fnt, max_width, 3)
    return fnt, lines, round(minimum * 1.1)


def label_pill(draw: ImageDraw.ImageDraw, text: str) -> None:
    fnt = font("sans_bold", 17)
    text = text.upper()
    pad_x, pad_y = 18, 12
    width = int(draw.textlength(text, font=fnt)) + pad_x * 2
    height = 17 + pad_y * 2
    x1 = W - 72
    x0 = x1 - width
    y0, y1 = 50, 50 + height
    draw.rounded_rectangle((x0, y0, x1, y1), radius=height // 2, fill=CARD, outline=LINE, width=1)
    draw.text(((x0 + x1) / 2, (y0 + y1) / 2 + 1), text, font=fnt, fill=INK, anchor="mm")


def brand(draw: ImageDraw.ImageDraw) -> None:
    x, y = 72, 46
    draw.rounded_rectangle((x, y, x + 48, y + 48), radius=14, fill=DARK)
    draw.text((x + 24, y + 26), "s", font=font("sans_bold", 31), fill="#fff", anchor="mm")
    draw.text((x + 64, y + 23), "stacklight", font=font("sans_bold", 27), fill=INK)
    draw.ellipse((x + 65, y + 55, x + 73, y + 63), fill=ACCENT)


def background(draw: ImageDraw.ImageDraw) -> None:
    draw.rectangle((0, 0, W, H), fill=PAPER)
    draw.rectangle((0, 0, 12, H), fill=ACCENT)
    draw.ellipse((872, -260, 1500, 368), fill=PAPER_DEEP)
    draw.ellipse((890, 372, 1320, 802), outline=LINE, width=2)
    draw.rectangle((72, H - 88, W - 72, H - 87), fill=LINE)


def footer(draw: ImageDraw.ImageDraw, site_url: str) -> None:
    url = site_url.replace("https://", "").replace("http://", "").rstrip("/")
    draw.text((72, H - 62), url, font=font("sans", 19), fill=MUTED)
    draw.text((W - 72, H - 62), "Независимый AI-каталог", font=font("sans", 19), fill=MUTED, anchor="ra")


def content_header(draw: ImageDraw.ImageDraw, eyebrow: str, title: str, subtitle: str, max_width: int = 820) -> int:
    draw.rectangle((72, 148, 132, 154), fill=ACCENT)
    draw.text((72, 170), eyebrow.upper(), font=font("sans_bold", 18), fill=ACCENT)
    fnt, lines, line_height = fit_title(draw, title, max_width, 205)
    y = 204
    for line in lines:
        draw.text((72, y), line, font=fnt, fill=INK)
        y += line_height
    if subtitle:
        sub_font = font("sans", 24)
        sub_lines = wrap(draw, subtitle, sub_font, max_width, 3)
        y += 16
        for line in sub_lines:
            draw.text((72, y), line, font=sub_font, fill=MUTED)
            y += 34
    return y


LOGO_CACHE: dict[str, Image.Image | None] = {}


def load_logo(tool: dict) -> Image.Image | None:
    rel = str(tool.get("logo") or "").strip()
    if not rel:
        return None
    path = ROOT / rel
    key = str(path)
    if key not in LOGO_CACHE:
        try:
            LOGO_CACHE[key] = Image.open(path).convert("RGBA")
        except Exception:  # noqa: BLE001 - fall back to the letter mark
            LOGO_CACHE[key] = None
    return LOGO_CACHE[key]


def tool_tile(img: Image.Image, draw: ImageDraw.ImageDraw, tool: dict, x: int = 944, y: int = 172, size: int = 164) -> None:
    color = tool.get("color") or DARK
    draw.rounded_rectangle((x + 9, y + 9, x + size + 9, y + size + 9), radius=38, fill=DARK)
    logo = load_logo(tool)
    if logo is not None:
        draw.rounded_rectangle((x, y, x + size, y + size), radius=38, fill=CARD, outline=color, width=3)
        inner = int(size * 0.62)
        tile = logo.copy()
        tile.thumbnail((inner, inner), Image.LANCZOS)
        img.paste(tile, (x + (size - tile.width) // 2, y + (size - tile.height) // 2), tile)
        return
    draw.rounded_rectangle((x, y, x + size, y + size), radius=38, fill=color)
    mark = str(tool.get("mark") or tool["name"][:2])
    mark_size = 66 if len(mark) <= 2 else 56 if len(mark) == 3 else 44
    draw.text(
        (x + size / 2, y + size / 2 + 2),
        mark,
        font=font("sans_bold", mark_size),
        fill=ink_on(color),
        anchor="mm",
    )


def big_number(draw: ImageDraw.ImageDraw, number: str, caption: str, x: int = 1020, y: int = 300) -> None:
    draw.text((x, y), number, font=font("serif_italic", 196), fill=blend(ACCENT, PAPER, 0.45), anchor="mm")
    draw.text((x, y + 122), caption.upper(), font=font("sans_bold", 17), fill=MUTED, anchor="mm")


def stack_motif(draw: ImageDraw.ImageDraw) -> None:
    x, y = 916, 210
    draw.rounded_rectangle((x, y, x + 172, y + 72), radius=18, fill=DARK)
    draw.rounded_rectangle((x + 28, y + 82, x + 200, y + 154), radius=18, fill=ACCENT)
    draw.rounded_rectangle((x, y + 164, x + 172, y + 236), radius=18, fill=CARD, outline=LINE, width=2)
    for offset, color in ((0, "#ffffff"), (82, "#ffffff"), (164, INK)):
        draw.rectangle((x + 22, y + 34 + offset, x + 66, y + 38 + offset), fill=color)


def render_base(
    eyebrow: str,
    title: str,
    subtitle: str,
    site_url: str,
    max_width: int = 820,
    pill: str = "Stacklight · 2026",
    meta: list[str] | None = None,
) -> tuple[Image.Image, ImageDraw.ImageDraw]:
    img = Image.new("RGB", (W, H), PAPER)
    draw = ImageDraw.Draw(img)
    background(draw)
    brand(draw)
    label_pill(draw, pill)
    bottom = content_header(draw, eyebrow, title, subtitle, max_width=max_width)
    if meta:
        meta_strip(draw, meta, y=max(462, bottom + 14))
    footer(draw, site_url)
    return img, draw


def meta_strip(draw: ImageDraw.ImageDraw, items: list[str], y: int = 472) -> None:
    x = 72
    fnt = font("sans", 17)
    for item in items:
        draw.ellipse((x, y + 6, x + 7, y + 13), fill=ACCENT)
        draw.text((x + 17, y), item, font=fnt, fill=MUTED)
        x += 17 + draw.textlength(item, font=fnt) + 28


def save(img: Image.Image, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    img.save(path, "PNG", optimize=True)


def page_meta(html_path: Path) -> tuple[str, str]:
    html = html_path.read_text(encoding="utf-8", errors="ignore")
    title = ""
    description = ""
    title_match = re.search(r"<title>(.*?)</title>", html, re.S)
    if title_match:
        title = re.sub(r"\s*[—-]\s*Stacklight\s*$", "", title_match.group(1)).strip()
        title = re.sub(r"^Stacklight\s*[—-]\s*", "", title).strip()
    desc_match = re.search(r'<meta name="description" content="(.*?)">', html, re.S)
    if desc_match:
        description = desc_match.group(1).strip()
    return title, description


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--only", default="", help="comma-separated groups: tools,categories,guides,stacks,comparisons,alternatives,newsletter,pages")
    parser.add_argument("--force", action="store_true", help="regenerate existing files")
    args = parser.parse_args()
    groups = {g.strip() for g in args.only.split(",") if g.strip()}
    if not groups:
        groups = {"tools", "categories", "guides", "stacks", "comparisons", "alternatives", "newsletter", "pages"}

    site = json.loads((CONTENT / "site.json").read_text(encoding="utf-8"))
    categories = json.loads((CONTENT / "categories.json").read_text(encoding="utf-8"))
    tools = json.loads((CONTENT / "tools.json").read_text(encoding="utf-8"))
    stacks = json.loads((CONTENT / "stacks.json").read_text(encoding="utf-8"))
    comparisons = json.loads((CONTENT / "comparisons.json").read_text(encoding="utf-8"))
    newsletters = json.loads((CONTENT / "newsletter.json").read_text(encoding="utf-8"))
    site_url = str(site["url"]).rstrip("/")
    tool_map = {t["slug"]: t for t in tools}
    cat_map = {c["slug"]: c for c in categories}

    sys.path.insert(0, str(ROOT))
    import build as builder  # noqa: E402

    guides = builder.load_markdown_dir(CONTENT / "guides", required=["title", "slug", "description", "date", "tag", "reading"])

    written = 0
    skipped = 0

    def target(path: Path) -> bool:
        nonlocal written, skipped
        if path.exists() and not args.force:
            skipped += 1
            return False
        written += 1
        return True

    if "tools" in groups:
        for tool in tools:
            path = OUT / "tools" / f"{tool['slug']}.png"
            if not target(path):
                continue
            img, draw = render_base(
                cat_map[tool["category"]]["name"],
                tool["name"],
                tool.get("tagline") or tool.get("summary", ""),
                site_url,
                pill="Обзор · 2026",
                meta=["Цена в рублях", "Доступ из РФ", "Проверено вручную"],
            )
            tool_tile(img, draw, tool)
            draw.text((1026, 390), str(tool["rating"]), font=font("serif_italic", 62), fill=ACCENT, anchor="mm")
            draw.text((1096, 402), "/ 5", font=font("sans", 24), fill=MUTED, anchor="lm")
            draw.text((1026, 440), "ОЦЕНКА STACKLIGHT", font=font("sans_bold", 15), fill=MUTED, anchor="mm")
            draw.text((1026, 478), "проверено вручную", font=font("sans", 15), fill=FAINT, anchor="mm")
            save(img, path)

    if "categories" in groups:
        for cat in categories:
            path = OUT / "categories" / f"{cat['slug']}.png"
            if not target(path):
                continue
            count = len([t for t in tools if t["category"] == cat["slug"]])
            img, draw = render_base(
                "Категория каталога",
                cat["name"],
                cat.get("short") or cat.get("description", ""),
                site_url,
                pill="Каталог · 2026",
                meta=["Проверка доступа", "Цены в рублях", "Оценка редакции"],
            )
            big_number(draw, f"{count:02d}", "инструментов")
            save(img, path)

    if "guides" in groups:
        for guide in guides:
            path = OUT / "guides" / f"{guide['slug']}.png"
            if not target(path):
                continue
            img, draw = render_base(
                f"Гайд · {guide['reading']} мин чтения",
                guide["title"],
                guide["description"],
                site_url,
                pill="Гайд · 2026",
                meta=["Редакция Stacklight", "Практика, не теория", "Без pay-to-play"],
            )
            big_number(draw, str(guide["reading"]), "минут чтения")
            save(img, path)

    if "stacks" in groups:
        for stack in stacks:
            path = OUT / "stacks" / f"{stack['slug']}.png"
            if not target(path):
                continue
            number_match = re.search(r"\d+", stack.get("eyebrow", ""))
            number = number_match.group(0).zfill(2) if number_match else "01"
            img, draw = render_base(
                stack.get("eyebrow", "Готовый стек"),
                stack["title"],
                stack["deck"],
                site_url,
                pill="Стек · 2026",
                meta=[f"Бюджет {stack['budget']}", "План запуска", "Проверено вручную"],
            )
            big_number(draw, number, "стек")
            save(img, path)

    if "comparisons" in groups:
        for pair in comparisons:
            left, right = tool_map[pair["left"]], tool_map[pair["right"]]
            slug = f"{left['slug']}-vs-{right['slug']}"
            path = OUT / "comparisons" / f"{slug}.png"
            if not target(path):
                continue
            img, draw = render_base(
                "Сравнение",
                f"{left['name']} vs {right['name']}",
                pair["angle"],
                site_url,
                max_width=780,
                pill="Сравнение · 2026",
                meta=["Цена", "Доступ из РФ", "Короткий вывод"],
            )
            size = 104
            tool_tile(img, draw, left, x=892, y=178, size=size)
            tool_tile(img, draw, right, x=1020, y=178, size=size)
            draw.text((1008, 380), "vs", font=font("serif_italic", 66), fill=ACCENT, anchor="mm")
            draw.text((1008, 440), "цена · доступ · задача", font=font("sans_bold", 15), fill=MUTED, anchor="mm")
            save(img, path)

    if "alternatives" in groups:
        for tool in tools:
            path = OUT / "alternatives" / f"{tool['slug']}.png"
            if not target(path):
                continue
            img, draw = render_base(
                "Альтернативы",
                f"Чем заменить {tool['name']}",
                "Три замены по цене, доступу из РФ и задаче.",
                site_url,
                pill="Подборка · 2026",
                meta=["3 замены", "Цена и доступ", "Без воды"],
            )
            tool_tile(img, draw, tool)
            draw.text((1026, 390), "3", font=font("serif_italic", 66), fill=ACCENT, anchor="mm")
            draw.text((1026, 448), "АЛЬТЕРНАТИВЫ", font=font("sans_bold", 15), fill=MUTED, anchor="mm")
            draw.text((1026, 482), "с ценой и доступом", font=font("sans", 15), fill=FAINT, anchor="mm")
            save(img, path)

    if "newsletter" in groups:
        for issue in newsletters:
            path = OUT / "newsletter" / f"{issue['slug']}.png"
            if not target(path):
                continue
            img, draw = render_base(
                f"Рассылка · выпуск {issue['number']}",
                issue["title"],
                issue["deck"],
                site_url,
                pill="Рассылка · 2026",
                meta=["Один стек", "Один разбор", "Ноль шума"],
            )
            big_number(draw, issue["number"], "выпуск")
            save(img, path)

    if "pages" in groups:
        hub_files = {
            "index.html": ("Главная", "Stacklight — AI-каталог", ""),
            "tools/index.html": ("Каталог", "", ""),
            "categories/index.html": ("Категории", "", ""),
            "guides/index.html": ("Гайды", "", ""),
            "stacks/index.html": ("Готовые стеки", "", ""),
            "comparisons/index.html": ("Сравнения", "", ""),
            "alternatives/index.html": ("Альтернативы", "", ""),
            "newsletter/index.html": ("Рассылка", "", ""),
            "quiz.html": ("Подбор", "", ""),
            "calculator.html": ("Калькулятор", "", ""),
            "glossary.html": ("Словарь", "", ""),
            "free.html": ("Бесплатные", "", ""),
            "implementation.html": ("Внедрение", "", ""),
            "mediakit.html": ("Медиакит", "", ""),
            "methodology.html": ("Методика", "", ""),
            "partners.html": ("Партнёрам", "", ""),
            "about.html": ("О проекте", "", ""),
            "contact.html": ("Контакты", "", ""),
            "changelog.html": ("Изменения", "", ""),
            "saved.html": ("Сохранённое", "", ""),
            "compare.html": ("Сравнение", "", ""),
            "privacy.html": ("Документы", "", ""),
            "terms.html": ("Документы", "", ""),
            "disclosure.html": ("Документы", "", ""),
        }
        for rel, (eyebrow, fallback_title, fallback_desc) in hub_files.items():
            html_path = DOCS / rel
            if not html_path.exists():
                continue
            if rel == "index.html":
                slug = "home"
            elif rel.endswith("/index.html"):
                slug = rel.split("/")[0]
            else:
                slug = rel[:-5]
            path = OUT / "pages" / f"{slug}.png"
            if not target(path):
                continue
            title, description = page_meta(html_path)
            title = title or fallback_title
            description = description or fallback_desc
            img, draw = render_base(
                eyebrow,
                title,
                description,
                site_url,
                max_width=780,
                pill="Stacklight · 2026",
                meta=["40 инструментов", "8 стеков", "24 сравнения"],
            )
            if rel == "index.html":
                stack_motif(draw)
            elif rel.endswith("/index.html"):
                big_number(draw, "01", "раздел")
            else:
                stack_motif(draw)
            save(img, path)

    # Default image reused by pages without a specific card.
    default_path = ROOT / "assets" / "og.png"
    if not default_path.exists() or args.force:
        img, draw = render_base(
            "Независимый AI-каталог",
            "AI-инструменты, которые работают в России",
            "40 сервисов, честные оценки, цены в рублях и готовые стеки для малого бизнеса.",
            site_url,
            max_width=800,
            pill="Stacklight · 2026",
            meta=["Цены в ₽", "Доступ из РФ", "Без pay-to-play"],
        )
        stack_motif(draw)
        save(img, default_path)
        written += 1

    print(f"OG images: written {written}, skipped {skipped} -> {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
