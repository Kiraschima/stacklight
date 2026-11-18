"""Render the Stacklight TikTok promo (1080x1920, 30 fps).

The video is built from real mobile screenshots of the site, the project
palette and fonts, and the Russian voice-over produced by make_voice_v2.py.

Usage:
    python marketing/video/make_video.py --stills
    python marketing/video/make_video.py
    python marketing/video/make_video.py --time 17.5 --out preview.png

Requires Pillow and imageio-ffmpeg (for the bundled ffmpeg binary).
"""
from __future__ import annotations

import argparse
import json
import math
import os
import random
import subprocess
import sys
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[2]
VIDEO = ROOT / "marketing" / "video"
SHOTS = VIDEO / "shots"
AUDIO = VIDEO / "audio"
AUDIO_V2 = VIDEO / "audio-v2"
OUT = VIDEO / "output"
STILLS = VIDEO / "stills"
STATIC = ROOT / "static"

W, H = 1080, 1920
FPS = 30
# Тайминг берётся из новой озвучки, чтобы кадры и фразы не разъезжались.
TIMINGS_PATH = AUDIO_V2 / "timings.json"
TIMINGS = json.loads(TIMINGS_PATH.read_text(encoding="utf-8")) if TIMINGS_PATH.is_file() else None
DURATION = float(TIMINGS["duration"]) if TIMINGS else 29.9
VOICE = AUDIO_V2 / "voice.wav"
MUSIC = AUDIO_V2 / "music.wav"

PAPER = "#f2ede2"
PAPER_DEEP = "#e8e0cf"
CARD = "#faf6ec"
INK = "#191811"
INK_SOFT = "#454337"
MUTED = "#5f5b51"
FAINT = "#8a8375"
LINE = "#d4ccbc"
ACCENT = "#c23a16"
ACCENT_SOFT = "#f6ddd3"
ACCENT_DARK = "#ff8a66"
OLIVE = "#5e6b48"
CREAM = "#f7f1e4"
DARK = "#191811"
FRAME = "#141310"
SKIN = "#d8ad8a"
SKIN_DEEP = "#b98563"

ONEST = STATIC / "Onest.ttf"
LORA = STATIC / "Lora.ttf"
LORA_ITALIC = STATIC / "Lora-Italic.ttf"

ONEST_WEIGHTS = {
    "onest": "Regular",
    "onest-light": "Light",
    "onest-medium": "Medium",
    "onest-semibold": "SemiBold",
    "onest-bold": "Bold",
    "onest-extra": "ExtraBold",
    "onest-black": "Black",
}


# ---------------------------------------------------------------------------
# Small helpers
# ---------------------------------------------------------------------------

def clamp(value: float, low: float = 0.0, high: float = 1.0) -> float:
    return max(low, min(high, value))


def ease_out(value: float) -> float:
    p = clamp(value)
    return 1.0 - (1.0 - p) ** 3


def smooth(value: float) -> float:
    p = clamp(value)
    return p * p * (3.0 - 2.0 * p)


def hex_rgb(value: str) -> tuple[int, int, int]:
    value = value.lstrip("#")
    return tuple(int(value[i : i + 2], 16) for i in (0, 2, 4))  # type: ignore[return-value]


def mix(a: str, b: str, t: float) -> tuple[int, int, int]:
    ca, cb = hex_rgb(a), hex_rgb(b)
    return tuple(int(ca[i] + (cb[i] - ca[i]) * t) for i in range(3))  # type: ignore[return-value]


@lru_cache(maxsize=None)
def font(style: str, size: int) -> ImageFont.FreeTypeFont:
    size = max(8, int(size))
    if style in ONEST_WEIGHTS:
        face = ImageFont.truetype(str(ONEST), size)
        try:
            face.set_variation_by_name(ONEST_WEIGHTS[style])
        except Exception:
            pass
        return face
    if style == "lora":
        return ImageFont.truetype(str(LORA), size)
    if style == "lora-bold":
        face = ImageFont.truetype(str(LORA), size)
        try:
            face.set_variation_by_name("Bold")
        except Exception:
            pass
        return face
    if style == "lora-italic":
        face = ImageFont.truetype(str(LORA_ITALIC), size)
        try:
            face.set_variation_by_name("Italic")
        except Exception:
            pass
        return face
    if style == "lora-italic-bold":
        face = ImageFont.truetype(str(LORA_ITALIC), size)
        try:
            face.set_variation_by_name("Bold Italic")
        except Exception:
            pass
        return face
    raise ValueError(f"Unknown font style: {style}")


_MEASURE = Image.new("RGBA", (4, 4), (0, 0, 0, 0))
_MEASURE_DRAW = ImageDraw.Draw(_MEASURE)


def text_width(text: str, style: str, size: int, tracking: float = 0.0) -> float:
    face = font(style, size)
    if tracking:
        return sum(_MEASURE_DRAW.textlength(ch, font=face) for ch in text) + tracking * max(0, len(text) - 1)
    return _MEASURE_DRAW.textlength(text, font=face)


def fit_size(text: str, style: str, size: int, max_width: float, tracking: float = 0.0) -> int:
    current = size
    while current > 18 and text_width(text, style, current, tracking) > max_width:
        current -= 2
    return current


@lru_cache(maxsize=4096)
def _line(text: str, style: str, size: int, color: str, tracking: float) -> tuple[Image.Image, int, int, int, int]:
    face = font(style, size)
    ascent, descent = face.getmetrics()
    pad = max(10, size // 6)
    if tracking:
        widths = [_MEASURE_DRAW.textlength(ch, font=face) for ch in text]
        width = int(sum(widths) + tracking * max(0, len(text) - 1))
    else:
        widths = []
        width = int(_MEASURE_DRAW.textlength(text, font=face))
    height = ascent + descent
    layer = Image.new("RGBA", (width + pad * 2, height + pad * 2), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    baseline = pad + ascent
    if tracking:
        x = float(pad)
        for ch, char_width in zip(text, widths):
            draw.text((x, baseline), ch, font=face, fill=color, anchor="ls")
            x += char_width + tracking
    else:
        draw.text((pad, baseline), text, font=face, fill=color, anchor="ls")
    return layer, width, ascent, height, pad


def paste_line(
    canvas: Image.Image,
    text: str,
    style: str,
    size: int,
    color: str,
    x: float,
    y: float,
    *,
    opacity: float = 1.0,
    anchor: str = "left",
    tracking: float = 0.0,
    scale: float = 1.0,
) -> float:
    layer, width, ascent, height, pad = _line(text, style, size, color, tracking)
    if scale != 1.0:
        layer = layer.resize((max(1, int(layer.width * scale)), max(1, int(layer.height * scale))), Image.Resampling.LANCZOS)
        width = int(width * scale)
        pad = int(pad * scale)
    if opacity < 1.0:
        alpha = layer.getchannel("A").point(lambda value: int(value * clamp(opacity)))
        layer = layer.copy()
        layer.putalpha(alpha)
    if anchor == "center":
        x -= width / 2
    elif anchor == "right":
        x -= width
    canvas.alpha_composite(layer, (int(x - pad), int(y - pad)))
    return float(width)


def paste_para(
    canvas: Image.Image,
    lines: list[str],
    style: str,
    size: int,
    color: str,
    x: float,
    y: float,
    *,
    gap: float,
    opacity: float = 1.0,
    start: float = 0.0,
    t: float = 99.0,
    stagger: float = 0.06,
    slide: float = 28.0,
) -> float:
    for index, line in enumerate(lines):
        p = ease_out(clamp((t - start - index * stagger) / 0.42))
        paste_line(canvas, line, style, size, color, x, y + index * gap + (1 - p) * slide, opacity=opacity * p)
    return y + (len(lines) - 1) * gap + size


# ---------------------------------------------------------------------------
# Reusable graphics
# ---------------------------------------------------------------------------

@lru_cache(maxsize=None)
def rounded_mask(size: tuple[int, int], radius: int) -> Image.Image:
    mask = Image.new("L", size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, size[0] - 1, size[1] - 1), radius=radius, fill=255)
    return mask


@lru_cache(maxsize=None)
def radial_glow(size: int, color: str, opacity: int = 60) -> Image.Image:
    gradient = Image.radial_gradient("L").resize((size, size), Image.Resampling.BILINEAR)
    alpha = gradient.point(lambda value: int(((255 - value) / 255) ** 2.1 * opacity))
    glow = Image.new("RGBA", (size, size), hex_rgb(color))
    glow.putalpha(alpha)
    return glow


def composite_at(canvas: Image.Image, layer: Image.Image, x: int, y: int) -> None:
    if -layer.width < x < canvas.width and -layer.height < y < canvas.height:
        tmp = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
        tmp.paste(layer, (x, y), layer)
        canvas.alpha_composite(tmp)


@lru_cache(maxsize=None)
def grain() -> Image.Image:
    noise = Image.effect_noise((W, H), 15).convert("L")
    alpha = noise.point(lambda value: int(abs(value - 128) * 0.075))
    layer = Image.new("RGBA", (W, H), (78, 68, 50))
    layer.putalpha(alpha)
    return layer


@lru_cache(maxsize=None)
def paper_bg() -> Image.Image:
    bg = Image.new("RGB", (W, H), PAPER)
    draw = ImageDraw.Draw(bg)
    top = hex_rgb(PAPER)
    bottom = hex_rgb(PAPER_DEEP)
    for y in range(H):
        p = y / (H - 1)
        color = tuple(int(top[i] + (bottom[i] - top[i]) * (0.06 + 0.5 * p)) for i in range(3))
        draw.line([(0, y), (W, y)], fill=color)
    canvas = bg.convert("RGBA")
    composite_at(canvas, radial_glow(1600, ACCENT, 30), 360, -760)
    composite_at(canvas, radial_glow(1000, OLIVE, 16), -420, 1170)
    canvas.alpha_composite(grain())
    return canvas


@lru_cache(maxsize=None)
def dark_bg() -> Image.Image:
    bg = Image.new("RGB", (W, H), DARK)
    draw = ImageDraw.Draw(bg)
    top = hex_rgb("#1d1c18")
    bottom = hex_rgb("#0e0e0c")
    for y in range(H):
        p = y / (H - 1)
        color = tuple(int(top[i] + (bottom[i] - top[i]) * p) for i in range(3))
        draw.line([(0, y), (W, y)], fill=color)
    canvas = bg.convert("RGBA")
    composite_at(canvas, radial_glow(1500, ACCENT, 58), 300, -620)
    composite_at(canvas, radial_glow(1200, OLIVE, 26), -520, 1080)
    canvas.alpha_composite(grain())
    return canvas


@lru_cache(maxsize=None)
def spark(size: int, color: str = ACCENT) -> Image.Image:
    scale = 4
    n = max(8, int(size * scale))
    layer = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    cx = cy = n / 2
    radius = n * 0.49
    points = []
    for index in range(8):
        angle = -math.pi / 2 + index * math.pi / 4
        r = radius if index % 2 == 0 else radius * 0.16
        points.append((cx + r * math.cos(angle), cy + r * math.sin(angle)))
    draw.polygon(points, fill=color)
    return layer.resize((size, size), Image.Resampling.LANCZOS)


@lru_cache(maxsize=None)
def shadow_layer(width: int, height: int, radius: int, blur: int = 34, opacity: int = 88) -> Image.Image:
    layer = Image.new("RGBA", (width + blur * 2, height + blur * 2), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    draw.rounded_rectangle((blur, blur, blur + width, blur + height), radius=radius, fill=(24, 19, 12, opacity))
    return layer.filter(ImageFilter.GaussianBlur(blur))


def draw_check(draw: ImageDraw.ImageDraw, cx: float, cy: float, size: float, color: str, width: int = 5) -> None:
    draw.line(
        [(cx - size * 0.42, cy + size * 0.02), (cx - size * 0.1, cy + size * 0.34), (cx + size * 0.46, cy - size * 0.35)],
        fill=color,
        width=width,
        joint="curve",
    )


def draw_arrow(draw: ImageDraw.ImageDraw, x: float, y: float, size: float, color: str, width: int = 4) -> None:
    draw.line([(x, y), (x + size, y)], fill=color, width=width)
    draw.line([(x + size - size * 0.36, y - size * 0.34), (x + size, y), (x + size - size * 0.36, y + size * 0.34)], fill=color, width=width, joint="curve")


def draw_icon(draw: ImageDraw.ImageDraw, kind: str, cx: float, cy: float, size: float, color: str) -> None:
    half = size / 2
    width = max(3, int(size * 0.075))
    if kind == "globe":
        draw.ellipse((cx - half, cy - half, cx + half, cy + half), outline=color, width=width)
        draw.ellipse((cx - half * 0.48, cy - half, cx + half * 0.48, cy + half), outline=color, width=width)
        draw.line((cx - half, cy, cx + half, cy), fill=color, width=width)
    elif kind == "card":
        draw.rounded_rectangle((cx - half, cy - half * 0.68, cx + half, cy + half * 0.68), radius=int(size * 0.13), outline=color, width=width)
        draw.line((cx - half, cy - half * 0.22, cx + half, cy - half * 0.22), fill=color, width=width)
        draw.rounded_rectangle((cx - half * 0.62, cy + half * 0.12, cx - half * 0.18, cy + half * 0.36), radius=2, fill=color)
    elif kind == "ruble":
        face = font("onest-bold", int(size * 1.02))
        draw.text((cx, cy + size * 0.02), "₽", font=face, fill=color, anchor="mm")
    elif kind == "refresh":
        draw.arc((cx - half, cy - half, cx + half, cy + half), start=35, end=320, fill=color, width=width)
        draw.polygon(
            [(cx + half * 0.62, cy - half * 0.82), (cx + half * 0.94, cy - half * 0.16), (cx + half * 0.28, cy - half * 0.2)],
            fill=color,
        )
    elif kind == "clock":
        draw.ellipse((cx - half, cy - half, cx + half, cy + half), outline=color, width=width)
        draw.line((cx, cy, cx, cy - half * 0.52), fill=color, width=width)
        draw.line((cx, cy, cx + half * 0.42, cy + half * 0.16), fill=color, width=width)
    elif kind == "search":
        draw.ellipse((cx - half * 0.8, cy - half * 0.8, cx + half * 0.25, cy + half * 0.25), outline=color, width=width)
        draw.line((cx + half * 0.08, cy + half * 0.08, cx + half * 0.82, cy + half * 0.82), fill=color, width=width)


# ---------------------------------------------------------------------------
# Screens
# ---------------------------------------------------------------------------

@lru_cache(maxsize=None)
def header_strip() -> Image.Image:
    shot = Image.open(SHOTS / "home_top.png").convert("RGB")
    return shot.crop((0, 0, 1170, 150))


@lru_cache(maxsize=None)
def screen_source(name: str, crop_top: int = 150, prepend_header: bool = True) -> Image.Image:
    shot = Image.open(SHOTS / f"{name}.png").convert("RGB")
    if crop_top >= shot.height:
        crop_top = 0
    body = shot.crop((0, crop_top, shot.width, shot.height))
    canvas = Image.new("RGB", (1170, 2532), hex_rgb(PAPER))
    y = 0
    if prepend_header:
        canvas.paste(header_strip(), (0, 0))
        y = 150
    canvas.paste(body, (0, y))
    return canvas


@lru_cache(maxsize=None)
def checked_filters() -> Image.Image:
    shot = screen_source("tools_filters", 320, True).copy()
    draw = ImageDraw.Draw(shot)
    for cx, cy in ((101, 1197), (365, 1197), (101, 1320)):
        box = (cx - 27, cy - 27, cx + 27, cy + 27)
        draw.rounded_rectangle(box, radius=15, fill=ACCENT)
        draw_check(draw, cx, cy, 32, "#fff8ee", 6)
    return shot


@lru_cache(maxsize=None)
def screen_rgb(name: str) -> Image.Image:
    settings = {
        "tools_filters": (320, True),
        "tools_cards": (230, True),
        "stacks_cards": (240, True),
        "comparison_table": (150, True),
        "calc_result": (230, True),
        "home_top": (0, False),
        "tool_top": (0, False),
    }
    crop_top, header = settings.get(name, (150, True))
    return screen_source(name, crop_top, header)


# ---------------------------------------------------------------------------
# Reusable cards and widgets
# ---------------------------------------------------------------------------

@lru_cache(maxsize=None)
def logo_tile(slug: str, size: int = 128) -> Image.Image:
    canvas = Image.new("RGBA", (size + 28, size + 28), (0, 0, 0, 0))
    shadow = Image.new("RGBA", (size + 28, size + 28), (0, 0, 0, 0))
    ImageDraw.Draw(shadow).rounded_rectangle((18, 20, 18 + size, 20 + size), radius=30, fill=(35, 28, 18, 60))
    shadow = shadow.filter(ImageFilter.GaussianBlur(10))
    canvas.alpha_composite(shadow)
    draw = ImageDraw.Draw(canvas)
    draw.rounded_rectangle((14, 14, 14 + size, 14 + size), radius=30, fill="#fffdf7", outline="#ded6c6", width=2)
    logo_path = ROOT / "assets" / "logos" / f"{slug}.png"
    logo = Image.open(logo_path).convert("RGBA")
    bbox = logo.getbbox()
    if bbox:
        logo = logo.crop(bbox)
    logo.thumbnail((int(size * 0.6), int(size * 0.6)), Image.Resampling.LANCZOS)
    canvas.alpha_composite(logo, (14 + (size - logo.width) // 2, 14 + (size - logo.height) // 2))
    return canvas


HOOK_LOGOS = ("chatgpt", "canva", "claude", "gemini", "notion-ai", "elevenlabs", "make", "n8n", "framer", "deepseek")
HOOK_TILE = 112
HOOK_GAP = 20
HOOK_CELL = HOOK_TILE + 28


@lru_cache(maxsize=None)
def hook_logo_grid() -> Image.Image:
    columns, rows = 5, 2
    canvas = Image.new(
        "RGBA",
        (columns * HOOK_CELL + (columns - 1) * HOOK_GAP, rows * HOOK_CELL + (rows - 1) * HOOK_GAP),
        (0, 0, 0, 0),
    )
    for index, slug in enumerate(HOOK_LOGOS):
        row, col = divmod(index, columns)
        canvas.alpha_composite(logo_tile(slug, HOOK_TILE), (col * (HOOK_CELL + HOOK_GAP), row * (HOOK_CELL + HOOK_GAP)))
    return canvas


@lru_cache(maxsize=None)
def question_card(kind: str, text: str) -> Image.Image:
    width, height = 900, 150
    canvas = Image.new("RGBA", (width + 60, height + 60), (0, 0, 0, 0))
    shadow = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    ImageDraw.Draw(shadow).rounded_rectangle((30, 32, 30 + width, 32 + height), radius=28, fill=(35, 28, 18, 55))
    shadow = shadow.filter(ImageFilter.GaussianBlur(14))
    canvas.alpha_composite(shadow)
    draw = ImageDraw.Draw(canvas)
    draw.rounded_rectangle((30, 30, 30 + width, 30 + height), radius=28, fill=CARD, outline=LINE, width=2)
    draw.ellipse((58, 60, 138, 140), fill=ACCENT_SOFT)
    draw_icon(draw, kind, 98, 100, 44, ACCENT)
    paste_line(canvas, text, "onest-semibold", 36, INK, 168, 80)
    paste_line(canvas, "?", "lora-italic", 62, ACCENT, 860, 76, anchor="center")
    return canvas


@lru_cache(maxsize=None)
def problem_example() -> Image.Image:
    """A real catalog card: ChatGPT is unavailable in Russia and costs ≈2000 ₽."""
    width, height = 900, 196
    canvas = Image.new("RGBA", (width + 60, height + 60), (0, 0, 0, 0))
    shadow = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    ImageDraw.Draw(shadow).rounded_rectangle((30, 34, 30 + width, 34 + height), radius=30, fill=(35, 28, 18, 55))
    shadow = shadow.filter(ImageFilter.GaussianBlur(14))
    canvas.alpha_composite(shadow)
    draw = ImageDraw.Draw(canvas)
    draw.rounded_rectangle((30, 30, 30 + width, 30 + height), radius=30, fill=CARD, outline=LINE, width=2)

    paste_line(canvas, "ПРИМЕР ИЗ КАТАЛОГА", "onest-semibold", 20, FAINT, 60, 48, tracking=3)
    tile = logo_tile("chatgpt", 84)
    canvas.alpha_composite(tile, (48, 78))
    paste_line(canvas, "ChatGPT", "onest-bold", 38, INK, 174, 86)
    paste_line(canvas, "AI-ассистент", "onest", 24, MUTED, 174, 136)

    draw.line((570, 82, 570, 190), fill=LINE, width=2)
    draw.rounded_rectangle((600, 84, 860, 132), radius=24, fill=ACCENT_SOFT)
    paste_line(canvas, "Недоступен из РФ", "onest-semibold", 23, ACCENT, 618, 93)
    paste_line(canvas, "≈ 2000 ₽/мес", "onest-semibold", 28, INK_SOFT, 600, 148)
    return canvas


def caption_pill(text: str, *, dark: bool = True, size: int = 34) -> Image.Image:
    width = int(text_width(text, "onest-semibold", size)) + 118
    height = 76
    canvas = Image.new("RGBA", (width + 40, height + 40), (0, 0, 0, 0))
    shadow = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    ImageDraw.Draw(shadow).rounded_rectangle((20, 24, 20 + width, 24 + height), radius=38, fill=(30, 24, 14, 60))
    shadow = shadow.filter(ImageFilter.GaussianBlur(12))
    canvas.alpha_composite(shadow)
    draw = ImageDraw.Draw(canvas)
    fill = INK if dark else CARD
    txt = CREAM if dark else INK
    draw.rounded_rectangle((20, 20, 20 + width, 20 + height), radius=38, fill=fill, outline=LINE if not dark else None, width=1)
    canvas.alpha_composite(spark(34, ACCENT), (42, 41))
    paste_line(canvas, text, "onest-semibold", size, txt, 92, 41)
    return canvas


@lru_cache(maxsize=None)
def trust_card() -> Image.Image:
    width, height = 920, 112
    canvas = Image.new("RGBA", (width + 50, height + 50), (0, 0, 0, 0))
    shadow = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    ImageDraw.Draw(shadow).rounded_rectangle((25, 27, 25 + width, 27 + height), radius=30, fill=(35, 28, 18, 45))
    shadow = shadow.filter(ImageFilter.GaussianBlur(12))
    canvas.alpha_composite(shadow)
    draw = ImageDraw.Draw(canvas)
    draw.rounded_rectangle((25, 25, 25 + width, 25 + height), radius=30, fill=CARD, outline=LINE, width=2)
    draw.ellipse((53, 55, 113, 115), fill=ACCENT_SOFT)
    draw_check(draw, 83, 85, 34, ACCENT, 5)
    paste_line(canvas, "Партнёрские ссылки не влияют на оценку", "onest-semibold", 31, INK, 140, 67)
    return canvas


@lru_cache(maxsize=None)
def stat_card(number: str, label: str) -> Image.Image:
    width, height = 280, 180
    canvas = Image.new("RGBA", (width + 40, height + 40), (0, 0, 0, 0))
    shadow = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    ImageDraw.Draw(shadow).rounded_rectangle((20, 22, 20 + width, 22 + height), radius=28, fill=(35, 28, 18, 40))
    shadow = shadow.filter(ImageFilter.GaussianBlur(10))
    canvas.alpha_composite(shadow)
    draw = ImageDraw.Draw(canvas)
    draw.rounded_rectangle((20, 20, 20 + width, 20 + height), radius=28, fill=CARD, outline=LINE, width=2)
    paste_line(canvas, number, "lora-italic", 76, ACCENT, 40, 40)
    paste_line(canvas, label, "onest-medium", 25, MUTED, 40, 132)
    return canvas


@lru_cache(maxsize=None)
def feature_chip(text: str) -> Image.Image:
    width = int(text_width(text, "onest-semibold", 25)) + 76
    height = 48
    canvas = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(canvas)
    draw.rounded_rectangle((0, 0, width - 1, height - 1), radius=24, fill=CARD, outline=LINE, width=2)
    draw_check(draw, 28, 24, 20, OLIVE, 4)
    paste_line(canvas, text, "onest-semibold", 25, INK, 52, 10)
    return canvas


@lru_cache(maxsize=None)
def hook_badge() -> Image.Image:
    text = "0 платных мест в рейтинге"
    width = int(text_width(text, "onest-semibold", 30)) + 112
    height = 64
    canvas = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(canvas)
    draw.rounded_rectangle((0, 0, width - 1, height - 1), radius=32, fill=ACCENT_SOFT)
    draw.ellipse((20, 12, 60, 52), fill=ACCENT)
    draw_check(draw, 40, 32, 24, "#fff8ee", 5)
    paste_line(canvas, text, "onest-semibold", 30, ACCENT, 76, 15)
    return canvas


@lru_cache(maxsize=None)
def hook_cta() -> Image.Image:
    width, height = 920, 122
    canvas = Image.new("RGBA", (width + 50, height + 50), (0, 0, 0, 0))
    shadow = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    ImageDraw.Draw(shadow).rounded_rectangle((25, 30, 25 + width, 30 + height), radius=61, fill=(30, 22, 14, 100))
    shadow = shadow.filter(ImageFilter.GaussianBlur(18))
    canvas.alpha_composite(shadow)
    draw = ImageDraw.Draw(canvas)
    draw.rounded_rectangle((25, 25, 25 + width, 25 + height), radius=61, fill=INK)
    canvas.alpha_composite(spark(34, ACCENT_DARK), (65, 69))
    paste_line(canvas, "Скоро выйдет", "onest-semibold", 36, CREAM, 116, 60)
    paste_line(canvas, "@stacklight", "onest-semibold", 28, ACCENT_DARK, 440, 67)
    draw_arrow(draw, 885, 86, 34, CREAM, 4)
    return canvas


@lru_cache(maxsize=None)
def cta_url_pill() -> Image.Image:
    width, height = 780, 136
    canvas = Image.new("RGBA", (width + 70, height + 70), (0, 0, 0, 0))
    shadow = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    ImageDraw.Draw(shadow).rounded_rectangle((35, 40, 35 + width, 40 + height), radius=68, fill=(0, 0, 0, 130))
    shadow = shadow.filter(ImageFilter.GaussianBlur(22))
    canvas.alpha_composite(shadow)
    draw = ImageDraw.Draw(canvas)
    draw.rounded_rectangle((35, 35, 35 + width, 35 + height), radius=68, fill=CREAM)
    draw_icon(draw, "clock", 120, 103, 42, ACCENT)
    paste_line(canvas, "Скоро выйдет", "onest-semibold", 54, INK, 172, 65)
    draw.ellipse((683, 70, 775, 162), fill=ACCENT)
    draw_arrow(draw, 706, 116, 44, CREAM, 5)
    return canvas


# ---------------------------------------------------------------------------
# Phone
# ---------------------------------------------------------------------------

PHONE_W, PHONE_H = 540, 1169


@lru_cache(maxsize=None)
def phone_bezel(width: int = PHONE_W, height: int = PHONE_H) -> Image.Image:
    layer = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    draw.rounded_rectangle((0, 0, width - 1, height - 1), radius=58, outline=FRAME, width=18)
    draw.rounded_rectangle((7, 7, width - 8, height - 8), radius=51, outline=(255, 255, 255, 26), width=2)
    island_w, island_h = 112, 30
    draw.rounded_rectangle(
        ((width - island_w) // 2, 19, (width + island_w) // 2, 19 + island_h),
        radius=15,
        fill=(8, 8, 7, 255),
    )
    draw.ellipse(((width + island_w) // 2 - 25, 26, (width + island_w) // 2 - 17, 34), fill=(54, 50, 44, 255))
    draw.rounded_rectangle((width // 2 - 55, height - 13, width // 2 + 55, height - 8), radius=3, fill=(245, 239, 226, 180))
    return layer


@lru_cache(maxsize=None)
def phone_shadow(width: int = PHONE_W, height: int = PHONE_H) -> Image.Image:
    return shadow_layer(width - 18, height - 18, 54, 40, 92)


def phone_screen(name: str, width: int, height: int) -> Image.Image:
    return screen_rgb(name).resize((width, height), Image.Resampling.LANCZOS)


def draw_phone(canvas: Image.Image, screen: Image.Image, x: int, y: int, *, opacity: float = 1.0) -> None:
    width, height = screen.size
    composite_at(canvas, phone_shadow(width, height), x - 40, y - 40)
    layer = screen.convert("RGBA")
    layer.putalpha(rounded_mask((width, height), 40))
    if opacity < 1.0:
        alpha = layer.getchannel("A").point(lambda value: int(value * clamp(opacity)))
        layer.putalpha(alpha)
    canvas.alpha_composite(layer, (x, y))
    bezel = phone_bezel(width, height)
    if opacity < 1.0:
        bezel = bezel.copy()
        bezel.putalpha(bezel.getchannel("A").point(lambda value: int(value * clamp(opacity))))
    canvas.alpha_composite(bezel, (x, y))


@lru_cache(maxsize=None)
def cta_phone() -> Image.Image:
    width, height = 480, 1000
    screen = screen_rgb("home_top").resize((width, height), Image.Resampling.LANCZOS)
    layer = screen.convert("RGBA")
    layer.putalpha(rounded_mask((width, height), 40))
    layer.alpha_composite(phone_bezel(width, height))
    shadow = phone_shadow(width, height)
    canvas = Image.new("RGBA", (width + 220, height + 220), (0, 0, 0, 0))
    canvas.alpha_composite(shadow, (60, 60))
    canvas.alpha_composite(layer, (118, 118))
    rotated = canvas.rotate(-6, resample=Image.Resampling.BICUBIC, expand=True)
    bbox = rotated.getbbox()
    return rotated.crop(bbox) if bbox else rotated


# ---------------------------------------------------------------------------
# Scene 0 — story intro
# ---------------------------------------------------------------------------

STORY_BUBBLE_XY = (408, 330)
STORY_BUBBLE_PAD = 30
STORY_BUBBLE_W = 500
STORY_BUBBLE_H = 350


@lru_cache(maxsize=None)
def story_bubble_shell() -> Image.Image:
    pad = STORY_BUBBLE_PAD
    width, height = STORY_BUBBLE_W, STORY_BUBBLE_H
    canvas = Image.new("RGBA", (width + pad * 2, height + pad * 2 + 160), (0, 0, 0, 0))

    shadow = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow)
    sd.rounded_rectangle(
        (pad + 10, pad + 14, pad + width - 10, pad + height - 10),
        radius=46,
        fill=(35, 28, 18, 70),
    )
    sd.polygon(
        [
            (pad + 150, pad + height - 20),
            (pad + 260, pad + height - 20),
            (pad + 130, pad + height + 120),
        ],
        fill=(35, 28, 18, 55),
    )
    canvas.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(18)))

    draw = ImageDraw.Draw(canvas)
    # Tail first; the bubble is painted over its base so the two shapes merge.
    draw.polygon(
        [
            (pad + 150, pad + height - 12),
            (pad + 250, pad + height - 12),
            (pad + 130, pad + height + 115),
        ],
        fill=CARD,
        outline=LINE,
        width=3,
    )
    draw.rounded_rectangle(
        (pad, pad, pad + width, pad + height),
        radius=46,
        fill=CARD,
        outline=LINE,
        width=3,
    )
    draw.polygon(
        [
            (pad + 150, pad + height - 4),
            (pad + 250, pad + height - 4),
            (pad + 130, pad + height + 115),
        ],
        fill=CARD,
    )
    draw.line(
        [(pad + 150, pad + height - 4), (pad + 130, pad + height + 115)],
        fill=LINE,
        width=3,
    )
    draw.line(
        [(pad + 250, pad + height - 4), (pad + 130, pad + height + 115)],
        fill=LINE,
        width=3,
    )

    # Thought circles walking from the bubble to the person's headphones.
    draw.ellipse((pad + 96, pad + height + 100, pad + 132, pad + height + 136), fill=CARD, outline=LINE, width=3)
    draw.ellipse((pad + 66, pad + height + 136, pad + 92, pad + height + 162), fill=CARD, outline=LINE, width=3)
    draw.ellipse((pad + 44, pad + height + 165, pad + 62, pad + height + 183), fill=CARD, outline=LINE, width=3)
    return canvas


@lru_cache(maxsize=None)
def story_stack_card() -> Image.Image:
    width, height = 440, 260
    pad = 30
    canvas = Image.new("RGBA", (width + pad * 2, height + pad * 2), (0, 0, 0, 0))

    shadow = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    ImageDraw.Draw(shadow).rounded_rectangle(
        (pad + 8, pad + 12, pad + width - 8, pad + height - 8),
        radius=30,
        fill=(35, 28, 18, 60),
    )
    canvas.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(16)))

    draw = ImageDraw.Draw(canvas)
    draw.rounded_rectangle(
        (pad, pad, pad + width, pad + height),
        radius=30,
        fill="#fffdf7",
        outline=LINE,
        width=2,
    )
    draw.rounded_rectangle((pad + 16, pad + 22, pad + 22, pad + height - 22), radius=3, fill=ACCENT)
    canvas.alpha_composite(spark(46, ACCENT), (pad + 34, pad + 34))
    paste_line(canvas, "stacklight", "lora-bold", 52, INK, pad + 96, pad + 26)
    paste_line(canvas, "AI-каталог", "onest-medium", 24, MUTED, pad + 36, pad + 120)
    paste_line(canvas, "40 инструментов · 8 стеков", "onest-semibold", 23, INK_SOFT, pad + 36, pad + 158)
    draw_check(draw, pad + 44, pad + 214, 18, OLIVE, 4)
    paste_line(canvas, "Без платных мест", "onest-medium", 22, OLIVE, pad + 64, pad + 199)
    return canvas


def story_bubble(t: float) -> tuple[Image.Image, int, int] | None:
    p_appear = ease_out(clamp((t - 0.28) / 0.45))
    if p_appear <= 0.0:
        return None

    shell = story_bubble_shell().copy()
    pad = STORY_BUBBLE_PAD
    p_out = smooth(clamp((t - 2.35) / 0.26))
    p_in = ease_out(clamp((t - 2.55) / 0.38))

    if p_out < 1.0:
        logos = (("chatgpt", 0.55), ("claude", 0.66), ("gemini", 0.77), ("notion-ai", 0.88))
        for index, (slug, start) in enumerate(logos):
            p_logo = ease_out(clamp((t - start) / 0.32)) * (1.0 - p_out)
            if p_logo <= 0.01:
                continue
            tile = logo_tile(slug, 92).copy()
            if p_logo < 1.0:
                tile.putalpha(tile.getchannel("A").point(lambda value: int(value * p_logo)))
            x = pad + 52 + (index % 2) * 126
            y = pad + 64 + (index // 2) * 126
            shell.alpha_composite(tile, (x, y))

        p_question = ease_out(clamp((t - 1.05) / 0.35)) * (1.0 - p_out)
        if p_question > 0.01:
            pulse = 1.0 + 0.06 * math.sin((t - 1.2) * 7.0)
            paste_line(
                shell,
                "?",
                "lora-italic",
                148,
                ACCENT,
                pad + 410,
                pad + 150,
                opacity=p_question,
                anchor="center",
                scale=pulse,
            )

    if p_in > 0.01:
        card = story_stack_card()
        card_w, card_h = card.size
        scale = 0.88 + 0.12 * p_in
        if scale != 1.0:
            card = card.resize((max(1, int(card_w * scale)), max(1, int(card_h * scale))), Image.Resampling.LANCZOS)
        if p_in < 1.0:
            card.putalpha(card.getchannel("A").point(lambda value: int(value * p_in)))
        card_x = pad + (card_w - card.width) // 2
        card_y = pad + 30 + (card_h - card.height) // 2
        shell.alpha_composite(card, (card_x, card_y))

    x, y = STORY_BUBBLE_XY
    if p_appear < 1.0:
        scale = 0.86 + 0.14 * p_appear
        width, height = shell.size
        shell = shell.resize((max(1, int(width * scale)), max(1, int(height * scale))), Image.Resampling.LANCZOS)
        shell.putalpha(shell.getchannel("A").point(lambda value: int(value * p_appear)))
        x += (width - shell.width) // 2
        y += (height - shell.height) // 2
    return shell, x, y


def story_person(idea: float) -> Image.Image:
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)

    # Soft floor shadow.
    shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(shadow).ellipse((140, 1330, 950, 1450), fill=(31, 26, 18, 35))
    layer.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(26)))

    # Chair, including the legs that stay visible under the desk.
    draw.rounded_rectangle((244, 900, 646, 1420), radius=72, fill="#465039")
    draw.rounded_rectangle((270, 930, 620, 1390), radius=60, fill=OLIVE)
    draw.line((310, 1320, 292, 1452), fill=OLIVE, width=17)
    draw.line((580, 1320, 602, 1452), fill=OLIVE, width=17)

    # Back-view torso.
    draw.ellipse((270, 950, 620, 1260), fill=INK)
    draw.rounded_rectangle((300, 1010, 590, 1340), radius=80, fill=INK)
    draw.arc((300, 970, 590, 1220), start=205, end=335, fill="#2e2c24", width=5)

    # Head: back of the head, ears, bun and headphones. The head tilts up when
    # the Stacklight thought arrives.
    hy = -18.0 * idea
    draw.rounded_rectangle((392, 910 + hy, 468, 1000), radius=24, fill=SKIN_DEEP)
    draw.ellipse((330, 726 + hy, 526, 922 + hy), fill=INK)
    draw.ellipse((340, 742 + hy, 516, 918 + hy), fill=INK)
    draw.ellipse((320, 820 + hy, 348, 872 + hy), fill=SKIN)
    draw.ellipse((508, 820 + hy, 536, 872 + hy), fill=SKIN)
    draw.ellipse((400, 690 + hy, 456, 746 + hy), fill=INK)
    draw.arc((312, 730 + hy, 544, 930 + hy), start=195, end=345, fill=ACCENT, width=16)
    draw.rounded_rectangle((300, 806 + hy, 342, 884 + hy), radius=20, fill=ACCENT)
    draw.rounded_rectangle((514, 806 + hy, 556, 884 + hy), radius=20, fill=ACCENT)
    draw.arc((360, 760 + hy, 500, 900 + hy), start=210, end=330, fill="#302e26", width=4)

    # Desk.
    draw.rounded_rectangle((90, 1268, 990, 1332), radius=26, fill=CARD, outline=LINE, width=3)
    draw.line((112, 1300, 968, 1300), fill=LINE, width=2)

    # Laptop: the viewer sees the back of the lid with a Stacklight sticker.
    draw.rounded_rectangle((620, 1016, 940, 1232), radius=26, fill="#24231e", outline="#0c0c0a", width=4)
    layer.alpha_composite(spark(42, ACCENT), (748, 1070))
    paste_line(layer, "stacklight", "lora-bold", 26, "#e9e2d4", 780, 1140, anchor="center")
    draw.polygon(
        [(596, 1232), (964, 1232), (1002, 1298), (558, 1298)],
        fill="#2c2a24",
        outline="#0c0c0a",
        width=4,
    )
    draw.line((600, 1250, 970, 1250), fill="#4a463b", width=3)

    # Arms and hands over the laptop base.
    draw.line([(330, 1048), (430, 1198), (610, 1258)], fill=INK, width=58, joint="curve")
    draw.line([(560, 1048), (660, 1182), (780, 1252)], fill=INK, width=58, joint="curve")
    draw.ellipse((588, 1232, 650, 1284), fill=SKIN)
    draw.ellipse((758, 1228, 818, 1278), fill=SKIN)

    # A mug on the left keeps the desk from feeling empty.
    draw.rounded_rectangle((170, 1206, 230, 1268), radius=16, fill=ACCENT_SOFT, outline=LINE, width=2)
    draw.arc((205, 1188, 235, 1218), start=180, end=360, fill=ACCENT, width=4)
    draw.line((198, 1206, 198, 1268), fill=ACCENT, width=3)
    return layer


@lru_cache(maxsize=None)
def story_bg(scale: int) -> Image.Image:
    base = paper_bg()
    if scale <= 1:
        return base.copy()
    return base.resize((W * scale, H * scale), Image.Resampling.LANCZOS)


SCREEN = (606, 396, 966, 1036)
SCREEN_W = SCREEN[2] - SCREEN[0]
SCREEN_H = SCREEN[3] - SCREEN[1]
FOCUS = ((SCREEN[0] + SCREEN[2]) / 2, (SCREEN[1] + SCREEN[3]) / 2)
STORY_END = float(TIMINGS["scenes"][0]["end"]) if TIMINGS else 7.50
ZOOM_END = STORY_END - 0.30
ZOOM_START = max(3.0, ZOOM_END - 2.30)


class Pen:
    """Draw in 1080x1920 coordinates onto a supersampled canvas."""

    def __init__(self, draw: ImageDraw.ImageDraw, scale: float):
        self.draw = draw
        self.s = scale

    def _box(self, box):
        return tuple(v * self.s for v in box)

    def _points(self, points):
        return [(x * self.s, y * self.s) for x, y in points]

    def _width(self, width):
        return max(1, int(round(width * self.s)))

    def rounded_rectangle(self, box, **kwargs):
        if "radius" in kwargs:
            kwargs["radius"] = int(round(kwargs["radius"] * self.s))
        if "width" in kwargs:
            kwargs["width"] = self._width(kwargs["width"])
        self.draw.rounded_rectangle(self._box(box), **kwargs)

    def ellipse(self, box, **kwargs):
        if "width" in kwargs:
            kwargs["width"] = self._width(kwargs["width"])
        self.draw.ellipse(self._box(box), **kwargs)

    def rectangle(self, box, **kwargs):
        if "width" in kwargs:
            kwargs["width"] = self._width(kwargs["width"])
        self.draw.rectangle(self._box(box), **kwargs)

    def line(self, points, fill, width=1, joint=None):
        self.draw.line(self._points(points), fill=fill, width=self._width(width), joint=joint)

    def polygon(self, points, **kwargs):
        if "width" in kwargs:
            kwargs["width"] = self._width(kwargs["width"])
        self.draw.polygon(self._points(points), **kwargs)

    def arc(self, box, start, end, fill, width=1):
        self.draw.arc(self._box(box), start, end, fill=fill, width=self._width(width))

    def text(self, xy, text, font, fill, anchor=None):
        x, y = xy
        self.draw.text((x * self.s, y * self.s), text, font=font, fill=fill, anchor=anchor)


def scaled(layer: Image.Image, scale: float) -> Image.Image:
    if scale == 1.0:
        return layer
    return layer.resize((max(1, int(layer.width * scale)), max(1, int(layer.height * scale))), Image.Resampling.LANCZOS)


def put_text(canvas, text, style, size, color, x, y, scale, **kwargs):
    return paste_line(canvas, text, style, int(round(size * scale)), color, x * scale, y * scale, **kwargs)


def bubble_shell(canvas: Image.Image, scale: float) -> None:
    x0, y0, x1, y1 = 60, 230, 580, 590
    radius = 44
    shadow = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    sp = Pen(ImageDraw.Draw(shadow), scale)
    sp.rounded_rectangle((x0 + 8, y0 + 12, x1 - 8, y1 - 6), radius=radius, fill=(35, 28, 18, 62))
    sp.polygon([(300, y1 - 8), (370, y1 - 8), (335, y1 + 58)], fill=(35, 28, 18, 48))
    canvas.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(18 * scale)))

    p = Pen(ImageDraw.Draw(canvas), scale)
    # Tail first, body over it: the two fills merge into one shape.
    p.polygon([(300, y1 - 12), (370, y1 - 12), (335, y1 + 58)], fill=CARD, outline=LINE, width=3)
    p.rounded_rectangle((x0, y0, x1, y1), radius=radius, fill=CARD, outline=LINE, width=3)
    p.polygon([(301, y1 - 4), (369, y1 - 4), (335, y1 + 52)], fill=CARD)
    p.line([(301, y1 - 4), (335, y1 + 52)], fill=LINE, width=3)
    p.line([(369, y1 - 4), (335, y1 + 52)], fill=LINE, width=3)
    # Thought circles from the tail to the headphones.
    p.ellipse((312, y1 + 52, 336, y1 + 76), fill=CARD, outline=LINE, width=3)
    p.ellipse((322, y1 + 79, 340, y1 + 97), fill=CARD, outline=LINE, width=3)
    p.ellipse((330, y1 + 99, 344, y1 + 113), fill=CARD, outline=LINE, width=3)


def bubble_content(canvas: Image.Image, t: float, scale: float, out: float) -> None:
    p1 = ease_out(clamp((t - 0.48) / 0.42)) * (1 - out)
    p2 = ease_out(clamp((t - 0.62) / 0.42)) * (1 - out)
    p3 = ease_out(clamp((t - 0.80) / 0.42)) * (1 - out)
    put_text(canvas, "Какой AI", "onest-extra", 58, INK, 100, 266 + (1 - p1) * 16, scale, opacity=p1)
    put_text(canvas, "выбрать?", "lora-italic", 78, ACCENT, 100, 333 + (1 - p2) * 16, scale, opacity=p2)
    put_text(canvas, "И где их сравнить?", "onest-semibold", 34, INK_SOFT, 100, 448 + (1 - p3) * 14, scale, opacity=p3)

    logos = ("chatgpt", "claude", "gemini", "notion-ai")
    for index, slug in enumerate(logos):
        p_logo = ease_out(clamp((t - 0.98 - index * 0.10) / 0.34)) * (1 - out)
        if p_logo <= 0.01:
            continue
        tile = scaled(logo_tile(slug, 46), scale)
        if p_logo < 1:
            tile.putalpha(tile.getchannel("A").point(lambda value: int(value * p_logo)))
        canvas.alpha_composite(tile, (int((100 + index * 78) * scale), int((502 + (1 - p_logo) * 12) * scale)))

    p_q = ease_out(clamp((t - 1.42) / 0.36)) * (1 - out)
    if p_q > 0.01:
        pulse = 1.0 + 0.06 * math.sin((t - 1.5) * 7.0)
        put_text(canvas, "?", "lora-italic", int(86 * pulse), ACCENT, 476, 500, scale, opacity=p_q, anchor="center")


def bubble(canvas: Image.Image, t: float, scale: float) -> None:
    p_in = ease_out(clamp((t - 0.30) / 0.46))
    if p_in <= 0.01:
        return
    out = smooth(clamp((t - (ZOOM_START - 0.38)) / 0.46))
    if p_in < 1.0 or out > 0.0:
        # Build the bubble on its own layer so the appear/fade is clean.
        layer = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
        bubble_shell(layer, scale)
        bubble_content(layer, t, scale, 0.0)
        alpha = p_in * (1 - out)
        if alpha < 1.0:
            layer.putalpha(layer.getchannel("A").point(lambda value: int(value * alpha)))
        if p_in < 1.0:
            x, y = 60 * scale, 230 * scale
            w, h = 520 * scale, 420 * scale
            small = layer.crop((int(x), int(y), int(x + w), int(y + h)))
            small = small.resize((max(1, int(small.width * (0.94 + 0.06 * p_in))), max(1, int(small.height * (0.94 + 0.06 * p_in)))), Image.Resampling.LANCZOS)
            layer = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
            layer.alpha_composite(small, (int(x + (w - small.width) / 2), int(y + (h - small.height) / 2)))
        canvas.alpha_composite(layer)
    else:
        bubble_shell(canvas, scale)
        bubble_content(canvas, t, scale, 0.0)


def person(canvas: Image.Image, idea: float, scale: float) -> None:
    p = Pen(ImageDraw.Draw(canvas), scale)

    # Chair shadow and chair.
    shadow = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    sdraw = ImageDraw.Draw(shadow)
    sdraw.ellipse((90 * scale, 1400 * scale, 550 * scale, 1510 * scale), fill=(31, 26, 18, 38))
    canvas.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(24 * scale)))
    p.rounded_rectangle((68, 850, 500, 1460), radius=72, fill="#465039")
    p.rounded_rectangle((98, 882, 472, 1430), radius=60, fill=OLIVE)
    p.line([(160, 1400), (145, 1515)], fill=OLIVE, width=14)
    p.line([(420, 1400), (440, 1515)], fill=OLIVE, width=14)

    # Torso and neck.
    p.ellipse((120, 980, 490, 1240), fill=INK)
    p.rounded_rectangle((108, 1000, 500, 1360), radius=92, fill=INK)
    p.rounded_rectangle((294, 924, 384, 1030), radius=26, fill=SKIN_DEEP)
    p.arc((294, 990, 384, 1050), 200, 340, fill="#2e2c24", width=4)

    # Hair bun, hair mass and face.
    p.ellipse((176, 682, 238, 744), fill=INK)
    p.ellipse((204, 636, 466, 962), fill=INK)
    p.ellipse((230, 688, 452, 976), fill=SKIN)
    p.ellipse((208, 798, 252, 876), fill=SKIN)
    p.arc((212, 806, 246, 864), 250, 110, fill=SKIN_DEEP, width=3)

    # A swept fringe: covers the top-left, opens the forehead.
    p.polygon(
        [
            (212, 742),
            (248, 680),
            (300, 650),
            (360, 653),
            (410, 688),
            (450, 738),
            (438, 770),
            (404, 724),
            (356, 700),
            (312, 706),
            (270, 728),
            (244, 770),
        ],
        fill=INK,
    )

    # Brows, eyes, nose, mouth. The idea straightens the brows and widens the eyes.
    brow = -7 * idea
    p.line([(330, 798 + brow), (380, 793 + brow)], fill=INK, width=7, joint="curve")
    p.line([(398, 796 + brow), (433, 806 + brow)], fill=INK, width=7, joint="curve")
    eye_h = 2.0 * idea
    p.ellipse((334, 810 - eye_h, 366, 838 + eye_h), fill="#fff8ee")
    p.ellipse((398, 812 - eye_h, 426, 838 + eye_h), fill="#fff8ee")
    p.ellipse((347, 818 - eye_h, 360, 833 + eye_h), fill=INK)
    p.ellipse((408, 820 - eye_h, 420, 834 + eye_h), fill=INK)
    p.ellipse((351, 820 - eye_h, 355, 824 + eye_h), fill="#fff8ee")
    p.ellipse((412, 822 - eye_h, 416, 826 + eye_h), fill="#fff8ee")
    p.line([(334, 810 - eye_h), (366, 810 - eye_h)], fill=SKIN_DEEP, width=2)
    p.line([(398, 812 - eye_h), (426, 812 - eye_h)], fill=SKIN_DEEP, width=2)

    p.line([(433, 820), (454, 850), (437, 861)], fill=SKIN_DEEP, width=4, joint="curve")
    p.ellipse((434, 857, 442, 865), fill=SKIN_DEEP)
    if idea > 0.3:
        p.arc((386, 878, 440, 916), 20, 160, fill="#8f4c40", width=4)
        p.line([(380, 892), (392, 898)], fill="#8f4c40", width=3)
    else:
        p.line([(388, 900), (432, 902)], fill="#8f4c40", width=4, joint="curve")
    p.arc((352, 882, 444, 974), 25, 130, fill=SKIN_DEEP, width=3)

    # Headphones: far cup first (mostly hidden), then the band and near cup.
    p.rounded_rectangle((428, 786, 468, 866), radius=22, fill=ACCENT)
    p.arc((212, 632, 458, 874), 198, 342, fill=ACCENT, width=15)
    p.arc((224, 644, 446, 862), 200, 340, fill="#e2603c", width=4)
    p.rounded_rectangle((194, 788, 256, 880), radius=24, fill=ACCENT)
    p.rounded_rectangle((207, 801, 243, 867), radius=18, fill="#a52f10")
    p.ellipse((216, 820, 234, 850), fill="#7d220c")

    # Desk.
    p.rounded_rectangle((36, 1252, 1044, 1322), radius=26, fill=CARD, outline=LINE, width=3)
    p.line([(58, 1290), (1022, 1290)], fill=LINE, width=2)

    # Monitor.
    glow = radial_glow(760, ACCENT, 34)
    glow = scaled(glow, scale)
    canvas.alpha_composite(glow, (int(420 * scale), int(280 * scale)))
    p.ellipse((688, 1210, 878, 1260), fill="#2c2a24")
    p.rectangle((762, 1020, 794, 1232), fill="#2c2a24")
    p.rounded_rectangle((586, 376, 974, 1060), radius=28, fill="#1c1b17", outline="#0c0c0a", width=4)
    screen = monitor_screen()
    screen = screen.resize((int(SCREEN_W * scale), int(SCREEN_H * scale)), Image.Resampling.LANCZOS)
    screen.putalpha(rounded_mask(screen.size, int(16 * scale)))
    canvas.alpha_composite(screen, (int(SCREEN[0] * scale), int(SCREEN[1] * scale)))
    # A very light glass reflection, only on the top-left.
    reflection = Image.new("RGBA", (int(SCREEN_W * scale), int(SCREEN_H * scale)), (0, 0, 0, 0))
    rd = ImageDraw.Draw(reflection)
    rd.polygon(
        [
            (0, 0),
            (int(SCREEN_W * 0.52 * scale), 0),
            (0, int(SCREEN_H * 0.46 * scale)),
        ],
        fill=(255, 255, 255, 12),
    )
    canvas.alpha_composite(reflection, (int(SCREEN[0] * scale), int(SCREEN[1] * scale)))
    p.rounded_rectangle((586, 376, 974, 1060), radius=28, outline="#0c0c0a", width=4)
    p.ellipse((774, 1046, 786, 1058), fill=ACCENT)

    # A little idea spark at the temple once the monitor lights up.
    if idea > 0.05:
        halo = spark(46, ACCENT)
        halo = scaled(halo, scale)
        halo.putalpha(halo.getchannel("A").point(lambda value: int(value * idea)))
        canvas.alpha_composite(halo, (int(455 * scale), int(742 * scale)))

    # Thinking arm: elbow on the desk, bare forearm rising to the hand under
    # the chin. The skin edge keeps the arm readable against the black sweater.
    p.line([(382, 1096), (520, 1244)], fill=INK, width=62, joint="curve")
    p.line([(520, 1248), (466, 1038)], fill=SKIN_DEEP, width=42, joint="curve")
    p.line([(520, 1248), (466, 1038)], fill=SKIN, width=36, joint="curve")
    p.rounded_rectangle((490, 1206, 550, 1268), radius=20, fill="#2e2c24")
    p.ellipse((424, 958, 488, 1028), fill=SKIN)
    p.rounded_rectangle((452, 1014, 492, 1054), radius=18, fill=SKIN)
    fingers = (
        ((434, 974), (452, 946)),
        ((446, 972), (464, 944)),
        ((458, 974), (476, 948)),
        ((470, 980), (486, 958)),
    )
    for start, end in fingers:
        p.line([start, end], fill=SKIN_DEEP, width=13, joint="curve")
        p.line([start, end], fill=SKIN, width=9, joint="curve")
    p.line([(428, 1004), (444, 980)], fill=SKIN_DEEP, width=15, joint="curve")
    p.line([(429, 1004), (445, 981)], fill=SKIN, width=11, joint="curve")
    p.arc((426, 1006, 486, 1030), 20, 160, fill=SKIN_DEEP, width=2)

    # Other forearm on the desk.
    p.line([(158, 1100), (236, 1242)], fill=INK, width=58, joint="curve")
    p.ellipse((222, 1218, 286, 1272), fill=SKIN)

    # Mug.
    p.rounded_rectangle((126, 1168, 190, 1234), radius=16, fill=ACCENT_SOFT, outline=LINE, width=2)
    p.arc((166, 1148, 202, 1182), 180, 360, fill=ACCENT, width=4)
    p.line([(158, 1168), (158, 1234)], fill=ACCENT, width=3)


@lru_cache(maxsize=None)
def monitor_screen() -> Image.Image:
    shot = screen_source("home_top", 0, False)
    # 1170 x 2080 is exactly 9:16, the same aspect as the vertical monitor.
    crop = shot.crop((0, 0, 1170, min(2080, shot.height)))
    return crop.resize((SCREEN_W, SCREEN_H), Image.Resampling.LANCZOS)


def scene_story(t: float, scale: float = 2.0) -> Image.Image:
    base = story_bg(int(scale)).copy()

    p = ease_out(clamp(t / 0.45))
    put_text(base, "ЗНАКОМАЯ СИТУАЦИЯ", "onest-semibold", 27, MUTED, 88, 130 + (1 - p) * 18, scale, opacity=p, tracking=5)
    draw = ImageDraw.Draw(base)
    draw.ellipse((54 * scale, 142 * scale, 70 * scale, 158 * scale), fill=ACCENT)

    person(base, smooth(clamp((t - (ZOOM_START - 0.10)) / 0.55)), scale)
    bubble(base, t, scale)

    # Camera: a barely perceptible drift, then a push into the monitor.
    if t < ZOOM_START:
        z = 1.0 + 0.035 * smooth(t / ZOOM_START)
    else:
        z = 1.035 + (3.0 - 1.035) * smooth((t - ZOOM_START) / (ZOOM_END - ZOOM_START))
    z = min(3.0, z)
    if z > 1.001:
        cx, cy = FOCUS[0] * scale, FOCUS[1] * scale
        vw, vh = W * scale / z, H * scale / z
        x0 = min(max(0, cx - vw / 2), W * scale - vw)
        y0 = min(max(0, cy - vh / 2), H * scale - vh)
        base = base.crop((int(x0), int(y0), int(x0 + vw), int(y0 + vh)))
        base = base.resize((W, H), Image.Resampling.LANCZOS)
    elif scale != 1.0:
        base = base.resize((W, H), Image.Resampling.LANCZOS)
    return base




def _scene_story_legacy(t: float) -> Image.Image:
    canvas = paper_bg().copy()

    p = ease_out(clamp(t / 0.45))
    paste_line(canvas, "ЗНАКОМАЯ СИТУАЦИЯ", "onest-semibold", 27, MUTED, 88, 130 + (1 - p) * 22, opacity=p, tracking=5)
    draw = ImageDraw.Draw(canvas)
    draw.ellipse((54, 142, 70, 158), fill=ACCENT)

    p1 = ease_out(clamp((t - 0.08) / 0.5))
    paste_line(canvas, "Какой AI-инструмент", "onest-extra", 68, INK, 82, 194 + (1 - p1) * 28, opacity=p1)

    p2 = ease_out(clamp((t - 0.24) / 0.5))
    paste_line(canvas, "выбрать?", "lora-italic", 92, ACCENT, 82, 278 + (1 - p2) * 28, opacity=p2)

    idea = smooth(clamp((t - 2.55) / 0.35))
    canvas.alpha_composite(story_person(idea), (0, 0))

    bubble = story_bubble(t)
    if bubble is not None:
        bubble_layer, bubble_x, bubble_y = bubble
        canvas.alpha_composite(bubble_layer, (bubble_x, bubble_y))

    p_idea = ease_out(clamp((t - 2.58) / 0.35))
    if p_idea > 0.01:
        hy = -18.0 * idea
        halo = spark(52, ACCENT).copy()
        halo.putalpha(halo.getchannel("A").point(lambda value: int(value * p_idea)))
        canvas.alpha_composite(halo, (404, int(660 + hy)))
        draw = ImageDraw.Draw(canvas)
        ray = mix(PAPER, ACCENT, p_idea)
        for start, end in (((430, 650), (430, 628)), ((452, 664), (470, 646)), ((408, 664), (390, 646))):
            draw.line((start[0], start[1] + hy, end[0], end[1] + hy), fill=ray, width=4)

    p_teaser = ease_out(clamp((t - 3.45) / 0.45))
    if p_teaser > 0.01:
        draw = ImageDraw.Draw(canvas)
        draw.line((84, 1432, 996, 1432), fill=mix(PAPER, LINE, p_teaser), width=2)
        marker = spark(28, ACCENT).copy()
        marker.putalpha(marker.getchannel("A").point(lambda value: int(value * p_teaser)))
        canvas.alpha_composite(marker, (84, 1468))
        paste_line(canvas, "Скоро выйдет", "onest-semibold", 30, INK, 122, 1458, opacity=p_teaser)
        paste_line(canvas, "@stacklight", "onest-semibold", 27, ACCENT, 356, 1462, opacity=p_teaser)

    return canvas


# ---------------------------------------------------------------------------
# Scene 1 — hook
# ---------------------------------------------------------------------------

def scene_hook(t: float) -> Image.Image:
    canvas = paper_bg().copy()

    p = ease_out(clamp(t / 0.5))
    paste_line(canvas, "НЕЗАВИСИМЫЙ AI-КАТАЛОГ", "onest-semibold", 27, MUTED, 88, 130 + (1 - p) * 24, opacity=p, tracking=5)
    draw = ImageDraw.Draw(canvas)
    draw.ellipse((54, 142, 70, 158), fill=ACCENT)

    p40 = ease_out(clamp((t - 0.08) / 0.55))
    paste_line(canvas, "40", "lora-italic", 262, ACCENT, 80, 186 + (1 - p40) * 40, opacity=p40, scale=1.0 + (1 - p40) * 0.06)

    p_ai = ease_out(clamp((t - 0.28) / 0.5))
    ai_size = fit_size("AI-инструментов", "onest-extra", 90, 940)
    paste_line(canvas, "AI-инструментов", "onest-extra", ai_size, INK, 82, 466 + (1 - p_ai) * 32, opacity=p_ai)

    p_work = ease_out(clamp((t - 0.52) / 0.5))
    paste_line(canvas, "у которых есть работа.", "onest-bold", 52, INK, 82, 582 + (1 - p_work) * 30, opacity=p_work)

    p_sub = ease_out(clamp((t - 0.76) / 0.5))
    paste_para(
        canvas,
        ["Проверили доступ из России,", "оплату и реальную цену."],
        "onest",
        36,
        MUTED,
        82,
        676,
        gap=46,
        opacity=p_sub,
        start=0.76,
        t=t,
        stagger=0.08,
        slide=18,
    )

    p_badge = ease_out(clamp((t - 1.02) / 0.4))
    badge = hook_badge()
    if p_badge < 1:
        badge = badge.copy()
        badge.putalpha(badge.getchannel("A").point(lambda value: int(value * p_badge)))
    composite_at(canvas, badge, 80, int(792 + (1 - p_badge) * 24))

    p_cap = ease_out(clamp((t - 1.2) / 0.4))
    paste_line(canvas, "В КАТАЛОГЕ", "onest-semibold", 24, FAINT, 82, 898, opacity=p_cap, tracking=5)

    grid = hook_logo_grid()
    grid_x = (W - grid.width) // 2
    for index in range(len(HOOK_LOGOS)):
        start = 1.28 + index * 0.055
        p_logo = ease_out(clamp((t - start) / 0.38))
        if p_logo <= 0:
            continue
        row, col = divmod(index, 5)
        x = grid_x + col * (HOOK_CELL + HOOK_GAP)
        y = 955 + row * (HOOK_CELL + HOOK_GAP) + (1 - p_logo) * 20
        tile = logo_tile(HOOK_LOGOS[index], HOOK_TILE)
        if p_logo < 1:
            tile = tile.copy()
            tile.putalpha(tile.getchannel("A").point(lambda value: int(value * p_logo)))
        canvas.alpha_composite(tile, (int(x), int(y)))

    p_cta = ease_out(clamp((t - 2.0) / 0.5))
    cta = hook_cta()
    if p_cta < 1:
        cta = cta.copy()
        cta.putalpha(cta.getchannel("A").point(lambda value: int(value * p_cta)))
    canvas.alpha_composite(cta, (58, int(1372 + (1 - p_cta) * 30)))

    if t > 3.6:
        p_line = smooth((t - 3.6) / 0.7)
        draw = ImageDraw.Draw(canvas)
        y = 644
        draw.line((82, y, 82 + 530 * p_line, y), fill=ACCENT, width=5)
        draw.line((82, y + 7, 82 + 470 * p_line, y + 7), fill=ACCENT, width=2)

    return canvas


# ---------------------------------------------------------------------------
# Scene 2 — problem
# ---------------------------------------------------------------------------

def scene_problem(t: float) -> Image.Image:
    canvas = paper_bg().copy()

    paste_line(canvas, "?", "lora-italic", 780, ACCENT, 690, 40, opacity=0.10)

    p = ease_out(clamp(t / 0.45))
    paste_line(canvas, "ПРОБЛЕМА", "onest-semibold", 25, ACCENT, 82, 132 + (1 - p) * 20, opacity=p, tracking=6)

    p1 = ease_out(clamp((t - 0.1) / 0.45))
    headline_size = fit_size("Половина каталогов", "onest-extra", 76, 920)
    paste_line(canvas, "Половина каталогов", "onest-extra", headline_size, INK, 82, 210 + (1 - p1) * 30, opacity=p1)

    p2 = ease_out(clamp((t - 0.28) / 0.45))
    paste_line(canvas, "молчит о главном.", "lora-italic", 92, ACCENT, 82, 302 + (1 - p2) * 30, opacity=p2)

    p3 = ease_out(clamp((t - 0.5) / 0.45))
    paste_para(
        canvas,
        ["И вы узнаёте об этом", "после оплаты."],
        "onest",
        37,
        MUTED,
        82,
        440,
        gap=45,
        opacity=p3,
        start=0.5,
        t=t,
        stagger=0.07,
        slide=18,
    )

    cards = (
        ("globe", "Работает ли сервис из России?"),
        ("card", "Принимает ли карту РФ?"),
        ("ruble", "Сколько стоит на самом деле?"),
    )
    for index, (kind, text) in enumerate(cards):
        p_card = ease_out(clamp((t - 0.78 - index * 0.2) / 0.45))
        card = question_card(kind, text)
        if p_card < 1:
            card = card.copy()
            card.putalpha(card.getchannel("A").point(lambda value: int(value * p_card)))
        canvas.alpha_composite(card, (58, int(620 + index * 180 + (1 - p_card) * 38)))

    p_final = ease_out(clamp((t - 1.9) / 0.5))
    paste_line(canvas, "Мы проверяем это заранее.", "onest-semibold", 40, INK, 82, 1208 + (1 - p_final) * 24, opacity=p_final)
    draw = ImageDraw.Draw(canvas)
    line_p = smooth(clamp((t - 2.05) / 0.55))
    draw.line((84, 1268, 84 + 560 * line_p, 1268), fill=ACCENT, width=4)

    p_tags = ease_out(clamp((t - 2.2) / 0.5))
    paste_line(canvas, "ДОСТУП   ·   ОПЛАТА   ·   РЕАЛЬНАЯ ЦЕНА", "onest-medium", 25, FAINT, 84, 1328, opacity=p_tags, tracking=2)

    p_example = ease_out(clamp((t - 2.5) / 0.5))
    example = problem_example()
    if p_example < 1:
        example = example.copy()
        example.putalpha(example.getchannel("A").point(lambda value: int(value * p_example)))
    composite_at(canvas, example, 58, int(1410 + (1 - p_example) * 26))

    return canvas


# ---------------------------------------------------------------------------
# Scene 3 — solution
# ---------------------------------------------------------------------------

def scene_solution(t: float) -> Image.Image:
    canvas = paper_bg().copy()

    spark_big = spark(640, ACCENT)
    spark_big = spark_big.copy()
    spark_big.putalpha(spark_big.getchannel("A").point(lambda value: int(value * 0.10)))
    composite_at(canvas, spark_big, 650, 150)

    p_logo = ease_out(clamp(t / 0.30))
    canvas.alpha_composite(spark(76, ACCENT), (82, int(176 + (1 - p_logo) * 18)))
    paste_line(canvas, "stacklight", "lora-bold", 84, INK, 178, 172 + (1 - p_logo) * 18, opacity=p_logo)

    p1 = ease_out(clamp((t - 0.02) / 0.32))
    paste_line(canvas, "AI-стек,", "onest-extra", 100, INK, 82, 402 + (1 - p1) * 28, opacity=p1)

    p2 = ease_out(clamp((t - 0.12) / 0.32))
    paste_line(canvas, "в котором", "onest-extra", 100, INK, 82, 512 + (1 - p2) * 28, opacity=p2)

    p3 = ease_out(clamp((t - 0.22) / 0.32))
    line_size = fit_size("видно смысл.", "lora-italic", 108, 900)
    paste_line(canvas, "видно смысл.", "lora-italic", line_size, ACCENT, 82, 624 + (1 - p3) * 28, opacity=p3)

    p_sub = ease_out(clamp((t - 0.40) / 0.35))
    paste_para(
        canvas,
        ["Независимый каталог AI-инструментов", "для малого бизнеса и фрилансеров."],
        "onest",
        35,
        MUTED,
        82,
        794,
        gap=44,
        opacity=p_sub,
        start=0.40,
        t=t,
        stagger=0.06,
        slide=16,
    )

    stats = (("40", "инструментов"), ("8", "готовых стеков"), ("24", "сравнения"))
    for index, (number, label) in enumerate(stats):
        p_stat = ease_out(clamp((t - 0.55 - index * 0.10) / 0.35))
        card = stat_card(number, label)
        if p_stat < 1:
            card = card.copy()
            card.putalpha(card.getchannel("A").point(lambda value: int(value * p_stat)))
        canvas.alpha_composite(card, (70 + index * 310, int(960 + (1 - p_stat) * 34)))

    p_trust = ease_out(clamp((t - 0.95) / 0.35))
    card = trust_card()
    if p_trust < 1:
        card = card.copy()
        card.putalpha(card.getchannel("A").point(lambda value: int(value * p_trust)))
    canvas.alpha_composite(card, (55, int(1210 + (1 - p_trust) * 28)))

    p_bottom = ease_out(clamp((t - 1.25) / 0.35))
    draw = ImageDraw.Draw(canvas)
    if p_bottom > 0.01:
        draw_icon(draw, "refresh", 96, 1412, 30, mix(PAPER, OLIVE, p_bottom))
    paste_line(canvas, "Обновляем цены и доступность", "onest-medium", 27, MUTED, 126, 1398, opacity=p_bottom)

    return canvas


# ---------------------------------------------------------------------------
# Scene 4 — features
# ---------------------------------------------------------------------------

FEATURES = (
    ("tools_filters", "Фильтры по доступу и оплате", 0.0),
    ("stacks_cards", "8 готовых стеков", 1.6),
    ("comparison_table", "Сравнение по цене и доступу", 3.2),
    ("calc_result", "Калькулятор экономии", 4.6),
)
FEATURE_TRANSITION = 0.26


def feature_screen(t: float) -> tuple[Image.Image, int, int | None, float]:
    starts = [item[2] for item in FEATURES]
    index = 0
    for i, start in enumerate(starts):
        if t >= start:
            index = i
    next_index: int | None = None
    progress = 0.0
    if index < len(FEATURES) - 1 and t >= starts[index + 1] - FEATURE_TRANSITION:
        next_index = index + 1
        progress = smooth((t - (starts[index + 1] - FEATURE_TRANSITION)) / FEATURE_TRANSITION)

    current = screen_rgb(FEATURES[index][0]).resize((PHONE_W, PHONE_H), Image.Resampling.LANCZOS)
    if next_index is not None:
        incoming = screen_rgb(FEATURES[next_index][0]).resize((PHONE_W, PHONE_H), Image.Resampling.LANCZOS)
        group = Image.new("RGBA", (PHONE_W, PHONE_H), (0, 0, 0, 0))
        shift = int(PHONE_W * progress)
        group.alpha_composite(current.convert("RGBA"), (-shift, 0))
        group.alpha_composite(incoming.convert("RGBA"), (PHONE_W - shift, 0))
        group.putalpha(rounded_mask((PHONE_W, PHONE_H), 40))
        return group, index, next_index, progress

    if index == 0:
        base = current.convert("RGBA")
        checked = checked_filters().resize((PHONE_W, PHONE_H), Image.Resampling.LANCZOS).convert("RGBA")
        if t < 0.18:
            image = base
        elif t < 0.54:
            image = Image.blend(base, checked, smooth((t - 0.18) / 0.36))
        else:
            image = checked
        image.putalpha(rounded_mask((PHONE_W, PHONE_H), 40))
        return image, index, None, 0.0

    current = current.convert("RGBA")
    current.putalpha(rounded_mask((PHONE_W, PHONE_H), 40))
    return current, index, None, 0.0


def scene_features(t: float) -> Image.Image:
    canvas = paper_bg().copy()

    p1 = ease_out(clamp(t / 0.45))
    paste_line(canvas, "Всё, чтобы", "onest-extra", 74, INK, 82, 104 + (1 - p1) * 24, opacity=p1)

    p2 = ease_out(clamp((t - 0.12) / 0.45))
    paste_line(canvas, "выбрать.", "lora-italic", 86, ACCENT, 82, 184 + (1 - p2) * 24, opacity=p2)

    chips = ("Без VPN", "Карта РФ", "Русский")
    x = 82
    for index, label in enumerate(chips):
        p_chip = ease_out(clamp((t - 0.3 - index * 0.08) / 0.35))
        chip = feature_chip(label)
        if p_chip < 1:
            chip = chip.copy()
            chip.putalpha(chip.getchannel("A").point(lambda value: int(value * p_chip)))
        canvas.alpha_composite(chip, (x, int(287 + (1 - p_chip) * 14)))
        x += chip.width + 12

    phone_y = 350 + int(44 * (1 - ease_out(clamp(t / 0.5))))
    screen, index, next_index, progress = feature_screen(t)
    draw_phone(canvas, screen, (W - PHONE_W) // 2, phone_y)

    # Caption crossfade.
    y_caption = 1542
    if next_index is None:
        pill = caption_pill(FEATURES[index][1])
        canvas.alpha_composite(pill, ((W - (pill.width - 40)) // 2 - 20, y_caption))
    else:
        old_pill = caption_pill(FEATURES[index][1])
        new_pill = caption_pill(FEATURES[next_index][1])
        old_pill = old_pill.copy()
        old_pill.putalpha(old_pill.getchannel("A").point(lambda value: int(value * (1 - progress))))
        new_pill = new_pill.copy()
        new_pill.putalpha(new_pill.getchannel("A").point(lambda value: int(value * progress)))
        offset = int(24 * (1 - progress))
        canvas.alpha_composite(old_pill, ((W - (old_pill.width - 40)) // 2 - 20 - offset, y_caption))
        canvas.alpha_composite(new_pill, ((W - (new_pill.width - 40)) // 2 - 20 + offset, y_caption))

    # Progress dots.
    dot_y = 1658
    dot_x = (W - (4 * 14 + 3 * 10 + 18)) // 2
    active = next_index if (next_index is not None and progress > 0.5) else index
    for i in range(4):
        if i == active:
            draw = ImageDraw.Draw(canvas)
            draw.rounded_rectangle((dot_x, dot_y, dot_x + 34, dot_y + 8), radius=4, fill=ACCENT)
            dot_x += 44
        else:
            draw = ImageDraw.Draw(canvas)
            draw.ellipse((dot_x, dot_y + 1, dot_x + 7, dot_y + 8), fill="#c9c0b0")
            dot_x += 17

    return canvas


# ---------------------------------------------------------------------------
# Scene 5 — CTA
# ---------------------------------------------------------------------------

def scene_cta(t: float) -> Image.Image:
    canvas = dark_bg().copy()

    big = spark(760, ACCENT_DARK)
    big = big.copy()
    big.putalpha(big.getchannel("A").point(lambda value: int(value * 0.09)))
    composite_at(canvas, big, 560, -120)

    p = ease_out(clamp(t / 0.5))
    paste_line(canvas, "НЕЗАВИСИМЫЙ AI-КАТАЛОГ", "onest-semibold", 27, ACCENT_DARK, 84, 132 + (1 - p) * 22, opacity=p, tracking=7)

    p1 = ease_out(clamp((t - 0.12) / 0.5))
    paste_line(canvas, "Выберите", "onest-extra", 116, CREAM, 84, 214 + (1 - p1) * 32, opacity=p1)

    p2 = ease_out(clamp((t - 0.28) / 0.5))
    paste_line(canvas, "свой стек.", "lora-italic", 126, ACCENT_DARK, 84, 344 + (1 - p2) * 32, opacity=p2)

    p3 = ease_out(clamp((t - 0.5) / 0.5))
    paste_para(
        canvas,
        ["40 инструментов. 8 готовых стеков.", "Честные цены и доступ из России."],
        "onest",
        35,
        "#b9b1a2",
        84,
        528,
        gap=44,
        opacity=p3,
        start=0.5,
        t=t,
        stagger=0.08,
        slide=18,
    )

    # Rotated phone.
    phone = cta_phone()
    phone_alpha = ease_out(clamp((t - 0.45) / 0.7))
    phone = phone.copy()
    phone.putalpha(phone.getchannel("A").point(lambda value: int(value * phone_alpha)))
    composite_at(canvas, phone, 560, 920)

    # URL pill.
    p_pill = ease_out(clamp((t - 0.62) / 0.5))
    pill = cta_url_pill()
    if t > 5.1:
        pulse = math.sin(clamp((t - 5.1) / 0.55) * math.pi)
        pulse = max(0.0, pulse)
    else:
        pulse = 0.0
    scale = 1.0 + 0.025 * pulse
    if scale != 1.0:
        pill = pill.resize((int(pill.width * scale), int(pill.height * scale)), Image.Resampling.LANCZOS)
    if p_pill < 1:
        pill = pill.copy()
        pill.putalpha(pill.getchannel("A").point(lambda value: int(value * p_pill)))
    canvas.alpha_composite(pill, (84 - int((pill.width - 850) / 2), int(666 + (1 - p_pill) * 30)))

    p_free = ease_out(clamp((t - 0.95) / 0.5))
    paste_line(canvas, "Бесплатно. Без регистрации.", "onest-medium", 27, "#9c9486", 90, 846 + (1 - p_free) * 18, opacity=p_free)

    p_link = ease_out(clamp((t - 1.35) / 0.5))
    label_width = paste_line(
        canvas,
        "Подписывайтесь:",
        "onest-medium",
        27,
        "#9c9486",
        90,
        1444 + (1 - p_link) * 18,
        opacity=p_link,
    )
    handle_width = paste_line(
        canvas,
        "@stacklight",
        "onest-semibold",
        33,
        ACCENT_DARK,
        90 + label_width + 12,
        1438 + (1 - p_link) * 18,
        opacity=p_link,
    )
    draw = ImageDraw.Draw(canvas)
    draw_arrow(draw, 90 + label_width + handle_width + 28, 1458, 30, mix(DARK, ACCENT_DARK, p_link), 3)

    # Fade the bottom of the phone into the background.
    gradient = Image.linear_gradient("L").resize((W, 440), Image.Resampling.BILINEAR)
    fade_alpha = gradient.point(lambda value: int((value / 255) ** 1.2 * 245))
    fade = Image.new("RGBA", (W, 440), hex_rgb(DARK))
    fade.putalpha(fade_alpha)
    canvas.alpha_composite(fade, (0, H - 440))

    return canvas


# ---------------------------------------------------------------------------
# Timeline and rendering
# ---------------------------------------------------------------------------

SCENE_FUNCS = {
    "story": scene_story,
    "hook": scene_hook,
    "problem": scene_problem,
    "solution": scene_solution,
    "features": scene_features,
    "cta": scene_cta,
}

if TIMINGS:
    SCENES = tuple(
        (float(item["start"]), float(item["end"]), float(item["nominal"]), SCENE_FUNCS[item["name"]])
        for item in TIMINGS["scenes"]
    )
else:
    SCENES = (
        (0.0, 4.49, 4.49, scene_story),
        (4.49, 8.06, 3.57, scene_hook),
        (8.06, 14.26, 6.20, scene_problem),
        (14.26, 18.70, 4.44, scene_solution),
        (18.70, 24.42, 5.72, scene_features),
        (24.42, DURATION, DURATION - 24.42, scene_cta),
    )


def frame_at(t: float) -> Image.Image:
    t = clamp(t, 0.0, DURATION - 1e-6)
    last_index = len(SCENES) - 1
    for index, (start, end, nominal, scene) in enumerate(SCENES):
        if start <= t < end:
            local = t - start
            # The scene timings already match the new voice-over; nominal is
            # kept in timings.json so older animations can still be stretched.
            scale = nominal / (end - start)
            current = scene(local * scale)
            # Hard cuts into the first scenes keep two headlines from meeting.
            # Only the final CTA gets a soft dip through dark.
            fade = 0.42 if index == last_index else 0.0
            if index > 0 and fade and local < fade:
                _, _, prev_nominal, prev_scene = SCENES[index - 1]
                previous = prev_scene(prev_nominal)
                p = smooth(local / fade)
                if index == last_index:
                    # Уходим в тёмную паузу, затем проявляем финальную карточку:
                    # два заголовка не встречаются в одном кадре.
                    dark = Image.new("RGBA", (W, H), DARK)
                    if p < 0.5:
                        return Image.blend(previous, dark, p * 2)
                    return Image.blend(dark, current, (p - 0.5) * 2)
                return Image.blend(previous, current, p)
            return current
    return SCENES[-1][3](SCENES[-1][2])


def cover_frame() -> Image.Image:
    canvas = paper_bg().copy()
    draw = ImageDraw.Draw(canvas)
    draw.rectangle((0, 0, 14, H), fill=ACCENT)

    canvas.alpha_composite(spark(66, ACCENT), (84, 138))
    paste_line(canvas, "stacklight", "lora-bold", 72, INK, 170, 136)

    paste_line(canvas, "НЕЗАВИСИМЫЙ AI-КАТАЛОГ", "onest-semibold", 25, MUTED, 84, 262, tracking=5)
    draw.ellipse((54, 273, 68, 287), fill=ACCENT)

    paste_line(canvas, "40", "lora-italic", 276, ACCENT, 80, 320)
    paste_line(canvas, "AI-инструментов", "onest-extra", 88, INK, 84, 620)
    paste_line(canvas, "у которых есть работа.", "onest-bold", 50, INK, 84, 736)

    badge = hook_badge()
    canvas.alpha_composite(badge, (84, 854))

    paste_line(canvas, "В КАТАЛОГЕ", "onest-semibold", 23, FAINT, 84, 978, tracking=5)

    for index, slug in enumerate(HOOK_LOGOS[:5]):
        canvas.alpha_composite(logo_tile(slug, 112), (150 + index * 160, 1032))

    draw.line((84, 1234, 996, 1234), fill=LINE, width=2)
    paste_line(canvas, "8 категорий · 8 стеков · 24 сравнения", "onest-medium", 28, INK_SOFT, 84, 1266)
    draw_icon(draw, "refresh", 100, 1344, 28, OLIVE)
    paste_line(canvas, "Обновляем цены и доступность", "onest-medium", 27, MUTED, 126, 1330)
    draw_check(draw, 100, 1406, 22, OLIVE, 4)
    paste_line(canvas, "Партнёрские ссылки не влияют на оценку", "onest-medium", 24, FAINT, 126, 1392)

    draw.rectangle((0, 1588, W, H), fill=INK)
    canvas.alpha_composite(spark(34, ACCENT_DARK), (84, 1662))
    paste_line(canvas, "Скоро выйдет", "onest-semibold", 54, CREAM, 138, 1642)
    paste_line(canvas, "@stacklight", "onest-semibold", 34, ACCENT_DARK, 84, 1722)
    paste_line(canvas, "AI-каталог с честными ценами", "onest", 24, "#bdb5a6", 84, 1770)
    draw.ellipse((880, 1652, 972, 1744), fill=ACCENT)
    draw_arrow(draw, 903, 1698, 42, CREAM, 5)
    return canvas


def ffmpeg_binary() -> str:
    env = os.environ.get("STACKLIGHT_FFMPEG")
    if env and Path(env).is_file():
        return env
    try:
        import imageio_ffmpeg

        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        pass
    candidates = [
        Path.home() / "AppData" / "Local" / "Programs" / "Python" / "Python312" / "Lib" / "site-packages" / "imageio_ffmpeg" / "binaries" / "ffmpeg-win-x86_64-v9.0.2.exe",
        Path("ffmpeg"),
    ]
    for candidate in candidates:
        if candidate.is_file():
            return str(candidate)
    raise SystemExit("ffmpeg не найден. Установите imageio-ffmpeg или задайте STACKLIGHT_FFMPEG.")


def render_video() -> Path:
    OUT.mkdir(parents=True, exist_ok=True)
    target = OUT / "stacklight-tiktok-story.mp4"
    silent = OUT / "stacklight-tiktok-story-silent.mp4"
    if not VOICE.is_file():
        raise SystemExit(f"Нет озвучки: {VOICE}. Сначала запустите make_voice_v2.py.")
    if not MUSIC.is_file():
        raise SystemExit(f"Нет музыки: {MUSIC}. Сначала запустите make_music.py.")
    total = int(round(DURATION * FPS))
    fade_start = max(0.0, DURATION - 0.85)
    audio_filter = (
        "[1:a]aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo,"
        "highpass=f=70,lowpass=f=12000,"
        "equalizer=f=240:t=q:w=1.0:g=-1.2,"
        "equalizer=f=3000:t=q:w=1.2:g=1.2,"
        "acompressor=threshold=0.08:ratio=2:attack=8:release=120,"
        "volume=1.0[voice0];"
        "[voice0]asplit=2[voice][sc];"
        "[2:a]aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo,volume=0.18[music];"
        "[music][sc]sidechaincompress=threshold=0.035:ratio=5:attack=20:release=300[ducked];"
        "[voice][ducked]amix=inputs=2:duration=first:dropout_transition=0:normalize=0,"
        f"loudnorm=I=-16:TP=-1.5:LRA=11,aresample=48000,afade=t=out:st={fade_start:.2f}:d=0.85[a]"
    )
    cmd = [
        ffmpeg_binary(),
        "-y",
        "-loglevel", "error",
        "-f", "rawvideo",
        "-pix_fmt", "rgb24",
        "-s", f"{W}x{H}",
        "-r", str(FPS),
        "-i", "-",
        "-i", str(VOICE),
        "-i", str(MUSIC),
        "-filter_complex", audio_filter,
        "-map", "0:v:0",
        "-map", "[a]",
        "-c:v", "libx264",
        "-preset", "medium",
        "-crf", "18",
        "-profile:v", "high",
        "-level", "4.1",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac",
        "-b:a", "192k",
        "-ar", "48000",
        "-shortest",
        "-movflags", "+faststart",
        str(target),
    ]
    print(f"Рендер: {total} кадров, {DURATION:.1f} с, {W}x{H} @ {FPS} fps")
    process = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    assert process.stdin is not None
    try:
        for index in range(total):
            image = frame_at(index / FPS)
            process.stdin.write(image.convert("RGB").tobytes())
            if index % 30 == 0 or index == total - 1:
                print(f"  {index + 1:>4}/{total}  {index / FPS:5.1f} с")
        process.stdin.close()
    except BrokenPipeError:
        pass
    stderr = process.stderr.read().decode("utf-8", "replace") if process.stderr else ""
    code = process.wait()
    if code != 0:
        print(stderr[-3000:], file=sys.stderr)
        raise SystemExit(f"ffmpeg завершился с кодом {code}")

    subprocess.run(
        [ffmpeg_binary(), "-y", "-i", str(target), "-an", "-c:v", "copy", "-movflags", "+faststart", str(silent)],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    cover = OUT / "cover-story.png"
    cover_frame().save(cover)
    print(f"Готово: {target}")
    print(f"Без звука: {silent}")
    print(f"Обложка: {cover}")
    return target


def render_stills() -> None:
    STILLS.mkdir(parents=True, exist_ok=True)
    times = [0.8, 2.2, 3.2, 4.4, 5.4, 7.0, 12.6, 14.0, 17.5, 21.2, 23.2, 25.2, 27.0, 29.0, 31.0, 32.6, 34.0, 36.6]
    for t in times:
        frame_at(t).convert("RGB").save(STILLS / f"frame-{t:04.1f}.png")
        print(f"stills/frame-{t:04.1f}.png")
    cover_frame().convert("RGB").save(STILLS / "cover.png")
    print("stills/cover.png")


def main() -> int:
    parser = argparse.ArgumentParser(description="Stacklight TikTok render")
    parser.add_argument("--stills", action="store_true", help="только ключевые кадры")
    parser.add_argument("--time", type=float, default=None, help="один кадр в секундах")
    parser.add_argument("--out", default=None, help="куда сохранить один кадр")
    args = parser.parse_args()
    if args.time is not None:
        target = Path(args.out) if args.out else VIDEO / "preview.png"
        frame_at(args.time).convert("RGB").save(target)
        print(target)
        return 0
    if args.stills:
        render_stills()
        return 0
    render_video()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
