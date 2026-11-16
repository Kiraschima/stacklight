"""Generate Stacklight raster assets (favicon, app icons, Open Graph image).

Run from the project root:  python scripts/generate_images.py
Requires Pillow. Fonts are taken from static/.
"""
from __future__ import annotations

import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
FONT_SANS = ROOT / "static" / "Onest.ttf"
FONT_SERIF = ROOT / "static" / "Lora.ttf"
FONT_SERIF_IT = ROOT / "static" / "Lora-Italic.ttf"

PAPER = (242, 237, 226)
CARD = (250, 246, 236)
INK = (25, 24, 17)
SOFT = (69, 67, 55)
MUTED = (119, 114, 102)
LINE = (210, 203, 188)
ACCENT = (239, 79, 38)
OLIVE = (94, 107, 72)
DARK = (25, 24, 17)
CREAM = (246, 241, 230)


def font(path: Path, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(path), size)


def star(draw: ImageDraw.ImageDraw, cx: float, cy: float, outer: float, inner: float, fill, points: int = 8) -> None:
    coords = []
    for i in range(points * 2):
        radius = outer if i % 2 == 0 else inner
        angle = -math.pi / 2 + i * math.pi / points
        coords.append((cx + radius * math.cos(angle), cy + radius * math.sin(angle)))
    draw.polygon(coords, fill=fill)


def rounded_icon(size: int, radius_ratio: float = 0.22, bleed: bool = False) -> Image.Image:
    scale = 4
    s = size * scale
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    radius = 0 if bleed else int(s * radius_ratio)
    draw.rounded_rectangle((0, 0, s - 1, s - 1), radius=radius, fill=DARK)
    star(draw, s / 2, s / 2, s * 0.34, s * 0.105, ACCENT)
    return img.resize((size, size), Image.LANCZOS)


def draw_tracked(draw: ImageDraw.ImageDraw, xy, text: str, fnt, fill, tracking: float = 0) -> None:
    x, y = xy
    for char in text:
        draw.text((x, y), char, font=fnt, fill=fill)
        x += draw.textlength(char, font=fnt) + tracking


def make_og() -> Image.Image:
    W, H = 1200, 630
    img = Image.new("RGB", (W, H), PAPER)
    draw = ImageDraw.Draw(img)

    # subtle warm glows
    glow = Image.new("RGB", (W, H), PAPER)
    gdraw = ImageDraw.Draw(glow)
    for radius, alpha in ((420, 10), (320, 12), (220, 14)):
        gdraw.ellipse((W - 360 - radius, -radius + 120, W - 360 + radius, radius + 120), fill=(239, 79, 38))
    img = Image.blend(img, glow, 0.045)
    draw = ImageDraw.Draw(img)

    draw.rectangle((28, 28, W - 28, H - 28), outline=LINE, width=1)
    # corner marks
    for x, y, dx, dy in ((28, 28, 1, 1), (W - 28, 28, -1, 1), (28, H - 28, 1, -1), (W - 28, H - 28, -1, -1)):
        draw.line((x, y, x + 16 * dx, y), fill=INK, width=2)
        draw.line((x, y, x, y + 16 * dy), fill=INK, width=2)

    # brand
    star(draw, 78, 80, 17, 5.2, ACCENT)
    draw.text((103, 60), "stacklight", font=font(FONT_SERIF, 34), fill=INK)
    draw.text((104, 96), "INDEPENDENT AI DIRECTORY", font=font(FONT_SANS, 10), fill=MUTED)

    # eyebrow
    draw.ellipse((62, 166, 72, 176), fill=ACCENT)
    draw_tracked(draw, (86, 163), "НЕЗАВИСИМЫЙ AI-КАТАЛОГ  /  ВЫПУСК 01", font(FONT_SANS, 13), MUTED, 1.4)

    # headline
    draw.text((60, 196), "AI-стек,", font=font(FONT_SANS, 82), fill=INK)
    draw.text((60, 276), "в котором", font=font(FONT_SANS, 82), fill=INK)
    draw.text((60, 356), "видно", font=font(FONT_SANS, 82), fill=INK)
    italic = font(FONT_SERIF_IT, 96)
    x = 60 + draw.textlength("видно ", font=font(FONT_SANS, 82))
    draw.text((x - 8, 348), "смысл.", font=italic, fill=ACCENT)

    # footnote
    draw.text((62, 502), "26 инструментов · 8 категорий · честные цены", font=font(FONT_SANS, 16), fill=SOFT)
    draw.line((62, 542, 470, 542), fill=LINE, width=1)
    draw.text((62, 558), "Без pay-to-play. Партнёрские ссылки помечены.", font=font(FONT_SANS, 13), fill=MUTED)

    # card
    card_w, card_h = 430, 430
    card = Image.new("RGBA", (card_w, card_h), (0, 0, 0, 0))
    cdraw = ImageDraw.Draw(card)
    cdraw.rounded_rectangle((0, 0, card_w - 1, card_h - 1), radius=20, fill=CARD + (255,), outline=LINE + (255,), width=1)
    cdraw.rounded_rectangle((10, 10, card_w - 11, card_h - 11), radius=13, outline=(226, 219, 204, 255), width=1)
    draw_tracked(cdraw, (32, 34), "СТЕК НЕДЕЛИ", font(FONT_SANS, 11), MUTED, 1.2)
    cdraw.text((32, 52), "8.6", font=font(FONT_SERIF_IT, 34), fill=ACCENT)
    cdraw.text((75, 66), "/10", font=font(FONT_SANS, 11), fill=MUTED)
    cdraw.text((32, 98), "Контент-контур", font=font(FONT_SERIF, 28), fill=INK)
    cdraw.text((32, 132), "для эксперта", font=font(FONT_SERIF, 28), fill=INK)

    rows = [
        ("GPT", (16, 163, 127), "ChatGPT", "Идеи и черновики", "20 $"),
        ("Cv", (0, 196, 204), "Canva", "Визуал и обложки", "15 $"),
        ("Op", (124, 255, 107), "OpusClip", "Короткие видео", "9 $"),
        ("Bf", (22, 142, 234), "Buffer", "Публикация", "6 $"),
    ]
    y = 172
    for mark, color, name, role, price in rows:
        cdraw.line((32, y - 8, card_w - 32, y - 8), fill=LINE + (255,), width=1)
        cdraw.rounded_rectangle((32, y + 6, 64, y + 38), radius=8, fill=color + (255,))
        mark_font = font(FONT_SANS, 11)
        tw = cdraw.textlength(mark, font=mark_font)
        cdraw.text((48 - tw / 2, y + 17), mark, font=mark_font, fill=(255, 255, 255))
        cdraw.text((76, y + 6), name, font=font(FONT_SANS, 15), fill=INK)
        cdraw.text((76, y + 26), role, font=font(FONT_SANS, 10), fill=MUTED)
        pw = cdraw.textlength(price, font=font(FONT_SANS, 11))
        cdraw.text((card_w - 32 - pw, y + 16), price, font=font(FONT_SANS, 11), fill=SOFT)
        y += 46
    cdraw.line((32, y + 4, card_w - 32, y + 4), fill=LINE + (255,), width=1)
    cdraw.text((32, y + 16), "Итого", font=font(FONT_SANS, 10), fill=MUTED)
    cdraw.text((32, y + 32), "≈ 50 $ / мес", font=font(FONT_SANS, 18), fill=INK)

    card = card.rotate(-1.6, expand=True, resample=Image.BICUBIC)
    img.paste(card, (712, 126), card)

    return img


def main() -> None:
    ASSETS.mkdir(parents=True, exist_ok=True)

    for size in (180, 192, 512):
        rounded_icon(size).save(ASSETS / f"icon-{size}.png")

    rounded_icon(512, bleed=True).save(ASSETS / "icon-maskable-512.png")

    ico = rounded_icon(256)
    ico.save(ASSETS / "favicon.ico", sizes=[(16, 16), (32, 32), (48, 48), (64, 64)])

    make_og().save(ASSETS / "og.png", optimize=True)
    print("Generated icons and og.png in", ASSETS)


if __name__ == "__main__":
    main()
