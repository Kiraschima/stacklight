"""Render the three Stacklight pre-launch shorts.

The series shares the same visual language as the main promo, but each film
has its own six-line script, timing and scene copy from ``series-content.json``.
Voice, music, stills and the final MP4 are written per slug:

    audio-v2/<slug>/voice.wav
    audio-v2/<slug>/timings.json
    audio-v2/<slug>/music.wav
    output/stacklight-<slug>.mp4
    output/cover-<slug>.png

Usage:
    python marketing/video/make_series.py --slug tri-podpiski
    python marketing/video/make_series.py --slug tri-podpiski --stills
    python marketing/video/make_series.py --slug tri-podpiski --time 7.2 --out preview.png
    python marketing/video/make_series.py
"""
from __future__ import annotations

import argparse
import array
import asyncio
import json
import math
import os
import re
import subprocess
import sys
import wave
from functools import lru_cache
from pathlib import Path

import edge_tts
from PIL import Image, ImageDraw, ImageFilter

VIDEO = Path(__file__).resolve().parent
ROOT = VIDEO.parents[1]
CONTENT_PATH = VIDEO / "series-content.json"
OUT = VIDEO / "output"
STILLS = VIDEO / "stills"
AUDIO = VIDEO / "audio-v2"

sys.path.insert(0, str(VIDEO))
import make_video as base  # noqa: E402

W, H = base.W, base.H
FPS = base.FPS
# Override with STACKLIGHT_VOICE to audition another neural voice without editing code.
VOICE_NAME = os.environ.get("STACKLIGHT_VOICE", "ru-RU-DmitryNeural")
RATE_HZ = 48000
INTRO = 0.16
GAP = 0.24
OUTRO = 0.50
TRIM_PAD = 0.05
TRIM_RELATIVE = 0.002
TRIM_MIN = 16

SCENE_KEYS = ("story", "hook", "problem", "proof", "benefit", "cta")
# Music uses the original six-section names from make_music.py.
MUSIC_NAMES = ("story", "hook", "problem", "solution", "features", "cta")


# ---------------------------------------------------------------------------
# Small drawing helpers
# ---------------------------------------------------------------------------

def alpha(layer: Image.Image, value: float) -> Image.Image | None:
    if value <= 0.001:
        return None
    if value >= 0.999:
        return layer
    layer = layer.copy()
    layer.putalpha(layer.getchannel("A").point(lambda px: int(px * base.clamp(value))))
    return layer


def put(canvas: Image.Image, text: str, style: str, size: int, color: str,
        x: float, y: float, *args, **kwargs) -> float:
    return base.paste_line(canvas, text, style, size, color, x, y, *args, **kwargs)


def header(canvas: Image.Image, text: str, t: float, color: str = base.MUTED) -> None:
    p = base.ease_out(base.clamp(t / 0.42))
    put(canvas, text, "onest-semibold", 27, color, 88, 130 + (1 - p) * 16,
        opacity=p, tracking=5)
    draw = ImageDraw.Draw(canvas)
    if p > 0.01:
        draw.ellipse((54, 142, 70, 158), fill=base.ACCENT)


def card_layer(width: int, height: int, *, radius: int = 28,
               fill: str = base.CARD, outline: str = base.LINE,
               shadow: bool = True) -> tuple[Image.Image, int]:
    pad = 36
    layer = Image.new("RGBA", (width + pad * 2, height + pad * 2), (0, 0, 0, 0))
    if shadow:
        sh = Image.new("RGBA", layer.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).rounded_rectangle(
            (pad + 8, pad + 12, pad + width - 8, pad + height - 8),
            radius=radius, fill=(35, 28, 18, 42),
        )
        layer.alpha_composite(sh.filter(ImageFilter.GaussianBlur(14)))
    ImageDraw.Draw(layer).rounded_rectangle(
        (pad, pad, pad + width, pad + height), radius=radius,
        fill=fill, outline=outline, width=2,
    )
    return layer, pad


def place(canvas: Image.Image, layer: Image.Image, x: int, y: int, p: float) -> None:
    layer = alpha(layer, p)
    if layer is not None:
        base.composite_at(canvas, layer, x, y)


def fit(text: str, style: str, size: int, width: float) -> int:
    return base.fit_size(text, style, size, width)


def wrap(text: str, limit: int = 34) -> list[str]:
    words = text.split()
    lines: list[str] = []
    current = ""
    for word in words:
        probe = f"{current} {word}".strip()
        if len(probe) <= limit:
            current = probe
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines[:3]


# ---------------------------------------------------------------------------
# Scene 0 — the problem receipt
# ---------------------------------------------------------------------------

def opening_config(video: dict) -> dict:
    cfg = video.get("opening") or {}
    return {
        "eyebrow": cfg.get("eyebrow", "ЕЖЕМЕСЯЧНО"),
        "title": cfg.get("title", ["Три подписки.", "Три списания."]),
        "items": cfg.get("items", []),
        "totalLabel": cfg.get("totalLabel", "ИТОГО"),
        "total": cfg.get("total", "$60"),
        "totalNote": cfg.get("totalNote", ""),
        "stamp": cfg.get("stamp", ""),
        "footer": cfg.get("footer", "stacklight · честные цены"),
    }


@lru_cache(maxsize=None)
def receipt_shell() -> tuple[Image.Image, int, int, int]:
    width, height = 840, 900
    pad = 44
    canvas = Image.new("RGBA", (width + pad * 2, height + pad * 2 + 24), (0, 0, 0, 0))

    shadow = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow)
    sd.rounded_rectangle(
        (pad + 10, pad + 18, pad + width - 10, pad + height - 10),
        radius=30, fill=(0, 0, 0, 115),
    )
    canvas.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(24)))

    paper = Image.new("RGBA", (width, height + 16), (0, 0, 0, 0))
    draw = ImageDraw.Draw(paper)
    body = height - 26
    draw.rounded_rectangle((0, 0, width, body), radius=28, fill=base.CARD,
                           outline=base.LINE, width=2)
    step = 30
    for x in range(0, width, step):
        mid = min(width, x + step // 2)
        draw.polygon([(x, body), (mid, height + 6), (min(width, x + step), body)],
                     fill=base.CARD)
        draw.line([(x, body), (mid, height + 6)], fill=base.LINE, width=2)
        draw.line([(mid, height + 6), (min(width, x + step), body)],
                  fill=base.LINE, width=2)
    canvas.alpha_composite(paper, (pad, pad))
    return canvas, pad, width, height


@lru_cache(maxsize=None)
def opening_badge(logo: str = "", mark: str = "") -> Image.Image:
    size = 92
    if logo:
        return base.logo_tile(logo, size)
    layer = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    draw.ellipse((2, 2, size - 2, size - 2), fill=base.CARD,
                 outline=base.LINE, width=2)
    text = mark or "•"
    font_size = base.fit_size(text, "onest-bold", 34, size - 24)
    draw.text((size / 2, size / 2 + 1), text,
              font=base.font("onest-bold", font_size),
              fill=base.ACCENT, anchor="mm")
    return layer


@lru_cache(maxsize=None)
def opening_stamp(text: str) -> Image.Image:
    if not text:
        return Image.new("RGBA", (1, 1), (0, 0, 0, 0))
    font_size = base.fit_size(text, "onest-black", 54, 360)
    width = int(base.text_width(text, "onest-black", font_size)) + 56
    height = font_size + 44
    layer = Image.new("RGBA", (width + 12, height + 12), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    draw.rounded_rectangle((6, 6, width + 5, height + 5), radius=16,
                           outline=base.ACCENT, width=6)
    draw.text(((width + 12) / 2, (height + 12) / 2), text,
              font=base.font("onest-black", font_size),
              fill=base.ACCENT, anchor="mm")
    return layer.rotate(-7, expand=True, resample=Image.Resampling.BICUBIC)


def dashed_line(draw: ImageDraw.ImageDraw, x1: float, y: float,
                x2: float, color: str = base.LINE, width: int = 2,
                dash: int = 12, gap: int = 10) -> None:
    x = x1
    while x < x2:
        draw.line((x, y, min(x + dash, x2), y), fill=color, width=width)
        x += dash + gap


def scene_story(t: float, duration: float, video: dict) -> Image.Image:
    cfg = opening_config(video)
    canvas = base.dark_bg().copy()
    draw = ImageDraw.Draw(canvas)

    p_eye = base.ease_out(base.clamp((t - 0.02) / 0.34))
    if p_eye > 0.01:
        draw.ellipse((74, 106, 88, 120), fill=base.ACCENT_DARK)
    base.paste_line(canvas, cfg["eyebrow"], "onest-semibold", 25,
                    base.ACCENT_DARK, 102, 94, opacity=p_eye, tracking=5)

    for index, line in enumerate(cfg["title"][:2]):
        p = base.ease_out(base.clamp((t - 0.06 - index * 0.12) / 0.42))
        style = "onest-extra" if index == 0 else "lora-italic"
        color = base.CREAM if index == 0 else base.ACCENT_DARK
        size = fit(line, style, 78 if index == 0 else 82, 920)
        base.paste_line(canvas, line, style, size, color, 78,
                        150 + index * 98 + (1 - p) * 24, opacity=p)

    p_receipt = base.ease_out(base.clamp((t - 0.12) / 0.50))
    if p_receipt > 0.01:
        shell, pad, rw, rh = receipt_shell()
        layer = shell.copy()
        ox, oy = pad, pad

        p_head = base.ease_out(base.clamp((t - 0.30) / 0.35))
        base.paste_line(layer, "STACKLIGHT", "lora-bold", 30, base.INK,
                        ox + 44, oy + 32, opacity=p_head)
        base.paste_line(layer, "РАСХОДЫ НА AI", "onest-semibold", 19,
                        base.MUTED, ox + 44, oy + 76, tracking=3,
                        opacity=p_head)
        base.paste_line(layer, "№ 03", "onest-semibold", 19, base.MUTED,
                        ox + rw - 44, oy + 76, anchor="right",
                        opacity=p_head)
        dashed_line(ImageDraw.Draw(layer), ox + 44, oy + 108, ox + rw - 44)

        start_y = oy + 136
        row_h = 138
        for index, item in enumerate(cfg["items"][:3]):
            p_item = base.ease_out(base.clamp((t - (0.48 + index * 0.16)) / 0.34))
            if p_item <= 0.01:
                continue
            y = start_y + index * row_h + (1 - p_item) * 20
            badge = opening_badge(item.get("logo", ""), item.get("mark", ""))
            badge = alpha(badge, p_item)
            if badge is not None:
                base.composite_at(layer, badge, ox + 44, int(y) + 8)
            name = item.get("name", "")
            size_name = fit(name, "onest-bold", 33, 430)
            base.paste_line(layer, name, "onest-bold", size_name, base.INK,
                            ox + 162, y + 12, opacity=p_item)
            value = item.get("value", "")
            size_value = fit(value, "onest-semibold", 34, 220)
            base.paste_line(layer, value, "onest-semibold", size_value,
                            base.ACCENT, ox + rw - 44, y + 14,
                            anchor="right", opacity=p_item)
            dashed_line(ImageDraw.Draw(layer), ox + 44, int(y) + 112,
                        ox + rw - 44)

        p_total = base.ease_out(base.clamp((t - 1.06) / 0.42))
        if p_total > 0.01:
            base.paste_line(layer, cfg["totalLabel"], "onest-semibold", 24,
                            base.MUTED, ox + 44, oy + 584, tracking=3,
                            opacity=p_total)
            size_total = fit(cfg["total"], "lora-italic", 88, 420)
            base.paste_line(layer, cfg["total"], "lora-italic", size_total,
                            base.ACCENT, ox + rw - 44, oy + 548,
                            anchor="right", opacity=p_total)
            dashed_line(ImageDraw.Draw(layer), ox + 44, oy + 654,
                        ox + rw - 44)
            for li, line in enumerate(wrap(cfg["totalNote"], 38)[:2]):
                base.paste_line(layer, line, "onest", 21, base.MUTED,
                                ox + 44, oy + 676 + li * 28,
                                opacity=p_total)

        p_stamp = base.ease_out(base.clamp((t - 1.56) / 0.30))
        if p_stamp > 0.01 and cfg["stamp"]:
            stamp = opening_stamp(cfg["stamp"])
            scale = 1.0 + (1 - p_stamp) * 0.25
            if scale != 1.0:
                stamp = stamp.resize(
                    (max(1, int(stamp.width * scale)),
                     max(1, int(stamp.height * scale))),
                    Image.Resampling.LANCZOS,
                )
            stamp = alpha(stamp, p_stamp)
            if stamp is not None:
                base.composite_at(layer, stamp,
                                  ox + rw - stamp.width + 10, oy + 704)

        base.paste_line(layer, cfg["footer"], "onest", 20, base.MUTED,
                        ox + 44, oy + 816, opacity=p_total)

        layer = alpha(layer, p_receipt)
        if layer is not None:
            base.composite_at(canvas, layer, 120 - pad,
                              int(410 + (1 - p_receipt) * 36) - pad)

    p_prompt = base.ease_out(base.clamp((t - 1.95) / 0.45))
    base.paste_line(canvas, "Сколько ты уже заплатил?", "lora-italic", 50,
                    base.CREAM, 78, 1436, opacity=p_prompt)
    base.paste_line(canvas, "И сколько ещё заплатишь?", "onest-semibold", 40,
                    base.ACCENT_DARK, 78, 1510, opacity=p_prompt)

    p_footer = base.ease_out(base.clamp((t - 1.30) / 0.40))
    base.paste_line(canvas, "Скоро выйдет", "onest-semibold", 26, base.CREAM,
                    78, 1790, opacity=p_footer)
    base.paste_line(canvas, "@stacklight", "onest-semibold", 28,
                    base.ACCENT_DARK, W - 78, 1788, anchor="right",
                    opacity=p_footer)
    return canvas


# ---------------------------------------------------------------------------
# Scene 1 — hook
# ---------------------------------------------------------------------------

def scene_hook(t: float, cfg: dict, duration: float) -> Image.Image:
    canvas = base.paper_bg().copy()
    header(canvas, cfg["eyebrow"], t)

    big = cfg["big"]
    p_big = base.ease_out(base.clamp((t - 0.08) / 0.48))
    put(canvas, big, "lora-italic", 270, base.ACCENT, 78, 178 + (1 - p_big) * 36,
        opacity=p_big, scale=1.0 + (1 - p_big) * 0.06)

    lines = cfg["lines"]
    y = 500
    for index, line in enumerate(lines):
        p = base.ease_out(base.clamp((t - 0.22 - index * 0.16) / 0.45))
        style = "onest-extra" if index == 0 else "onest-bold"
        size = fit(line, style, 82 if index == 0 else 62, 910)
        put(canvas, line, style, size, base.INK, 82, y + index * 104 + (1 - p) * 24,
            opacity=p)

    p_sub = base.ease_out(base.clamp((t - 0.50) / 0.5))
    base.paste_para(canvas, cfg["sub"], "onest", 33, base.MUTED, 82, 760,
                    gap=44, opacity=p_sub, start=0.50, t=t, stagger=0.08, slide=16)

    logos = cfg.get("logos") or []
    chips = cfg.get("chips") or []
    if logos:
        for index, slug in enumerate(logos):
            p = base.ease_out(base.clamp((t - 0.78 - index * 0.08) / 0.4))
            place(canvas, base.logo_tile(slug, 112), 82 + index * 150,
                  1010 + int((1 - p) * 24), p)
    elif chips:
        for index, label in enumerate(chips):
            p = base.ease_out(base.clamp((t - 0.78 - index * 0.10) / 0.4))
            place(canvas, base.feature_chip(label), 82, 1010 + index * 64,
                  p)

    p_teaser = base.ease_out(base.clamp((t - 1.12) / 0.45))
    put(canvas, "Скоро выйдет", "onest-semibold", 30, base.INK, 82, 1738,
        opacity=p_teaser)
    put(canvas, "@stacklight", "onest-semibold", 28, base.ACCENT, 364, 1740,
        opacity=p_teaser)

    # A barely visible accent star gives the hook a little air on the right.
    big_spark = alpha(base.spark(420, base.ACCENT), 0.07)
    if big_spark is not None:
        base.composite_at(canvas, big_spark, 710, 135)

    return canvas


# ---------------------------------------------------------------------------
# Scene 2 — problem
# ---------------------------------------------------------------------------

def scene_problem(t: float, cfg: dict, duration: float) -> Image.Image:
    canvas = base.paper_bg().copy()
    header(canvas, cfg["eyebrow"], t, base.ACCENT)

    p1 = base.ease_out(base.clamp((t - 0.10) / 0.45))
    size = fit(cfg["title"], "onest-extra", 72, 920)
    put(canvas, cfg["title"], "onest-extra", size, base.INK, 82,
        205 + (1 - p1) * 26, opacity=p1)

    p2 = base.ease_out(base.clamp((t - 0.25) / 0.45))
    size = fit(cfg["accent"], "lora-italic", 78, 920)
    put(canvas, cfg["accent"], "lora-italic", size, base.ACCENT, 82,
        292 + (1 - p2) * 26, opacity=p2)

    for index, card in enumerate(cfg["cards"]):
        p = base.ease_out(base.clamp((t - 0.46 - index * 0.18) / 0.42))
        layer, pad = card_layer(930, 154, radius=26)
        draw = ImageDraw.Draw(layer)
        badge = card[0]
        draw.rounded_rectangle((pad + 22, pad + 30, pad + 116, pad + 124),
                               radius=26, fill=base.ACCENT_SOFT)
        bsize = fit(badge, "onest-extra", 34, 78)
        put(layer, badge, "onest-extra", bsize, base.ACCENT, pad + 69,
            pad + 48, anchor="center")
        put(layer, card[1], "onest-bold", 33, base.INK, pad + 146, pad + 28)
        put(layer, card[2], "onest", 26, base.MUTED, pad + 146, pad + 86)
        place(canvas, layer, 70 - pad, 500 + index * 180 - pad, p)

    p_line = base.smooth(base.clamp((t - 1.02) / 0.5))
    draw = ImageDraw.Draw(canvas)
    if p_line > 0.01:
        draw.line((84, 1100, 84 + 640 * p_line, 1100), fill=base.ACCENT, width=4)

    p_foot = base.ease_out(base.clamp((t - 1.12) / 0.45))
    put(canvas, cfg["footnote"], "onest-semibold", 31, base.INK, 82,
        1140 + (1 - p_foot) * 18, opacity=p_foot)

    p_solve = base.ease_out(base.clamp((t - 1.45) / 0.45))
    put(canvas, "Stacklight показывает это до оплаты.", "onest-medium", 27,
        base.MUTED, 82, 1210 + (1 - p_solve) * 16, opacity=p_solve)

    return canvas


# ---------------------------------------------------------------------------
# Scene 3 — proof screenshot
# ---------------------------------------------------------------------------

def scene_proof(t: float, cfg: dict, duration: float) -> Image.Image:
    canvas = base.paper_bg().copy()
    header(canvas, cfg["eyebrow"], t)

    for index, line in enumerate(cfg["title"]):
        p = base.ease_out(base.clamp((t - 0.08 - index * 0.12) / 0.42))
        size = fit(line, "onest-extra" if index == 0 else "lora-italic",
                   58 if index == 0 else 64, 920)
        put(canvas, line, "onest-extra" if index == 0 else "lora-italic",
            size, base.INK if index == 0 else base.ACCENT, 82,
            190 + index * 76 + (1 - p) * 22, opacity=p)

    p_phone = base.ease_out(base.clamp((t - 0.28) / 0.55))
    screen = base.screen_rgb(cfg["screen"]).resize((500, 1082), Image.Resampling.LANCZOS)
    base.draw_phone(canvas, screen, 290, 386 + int((1 - p_phone) * 38),
                    opacity=p_phone)

    for index, text in enumerate(cfg["callouts"]):
        p = base.ease_out(base.clamp((t - 0.86 - index * 0.14) / 0.4))
        layer, pad = card_layer(914, 54, radius=27, shadow=False)
        draw = ImageDraw.Draw(layer)
        draw.ellipse((pad + 14, pad + 9, pad + 50, pad + 45), fill=base.OLIVE)
        base.draw_check(draw, pad + 32, pad + 27, 20, "#fff8ee", 4)
        put(layer, text, "onest-semibold", 25, base.INK, pad + 66, pad + 10)
        place(canvas, layer, 82 - pad, 1498 + index * 66 - pad, p)

    p_note = base.ease_out(base.clamp((t - 1.34) / 0.45))
    put(canvas, cfg["note"], "onest", 25, base.MUTED, 84, 1650,
        opacity=p_note)

    return canvas


# ---------------------------------------------------------------------------
# Scene 4 — benefit
# ---------------------------------------------------------------------------

def scene_benefit(t: float, cfg: dict, duration: float) -> Image.Image:
    canvas = base.paper_bg().copy()
    header(canvas, cfg["eyebrow"], t, base.OLIVE)

    p1 = base.ease_out(base.clamp((t - 0.08) / 0.45))
    size = fit(cfg["title"], "onest-extra", 66, 920)
    put(canvas, cfg["title"], "onest-extra", size, base.INK, 82,
        200 + (1 - p1) * 26, opacity=p1)

    p2 = base.ease_out(base.clamp((t - 0.22) / 0.45))
    size = fit(cfg["accent"], "lora-italic", 72, 920)
    put(canvas, cfg["accent"], "lora-italic", size, base.ACCENT, 82,
        288 + (1 - p2) * 26, opacity=p2)

    for index, label in enumerate(cfg["chips"]):
        p = base.ease_out(base.clamp((t - 0.44 - index * 0.12) / 0.4))
        place(canvas, base.feature_chip(label), 82, 522 + index * 64, p)

    p_stat = base.ease_out(base.clamp((t - 0.62) / 0.45))
    place(canvas, base.stat_card(cfg["stat"][0], cfg["stat"][1]), 646, 500, p_stat)

    p_note = base.ease_out(base.clamp((t - 0.88) / 0.45))
    note_size = fit(cfg["note"], "onest", 30, 900)
    put(canvas, cfg["note"], "onest", note_size, base.MUTED, 82,
        930 + (1 - p_note) * 18, opacity=p_note)

    p_trust = base.ease_out(base.clamp((t - 1.14) / 0.45))
    layer, pad = card_layer(920, 100, radius=26, fill=base.ACCENT_SOFT,
                            outline=base.ACCENT_SOFT)
    draw = ImageDraw.Draw(layer)
    base.draw_check(draw, pad + 42, pad + 50, 28, base.ACCENT, 5)
    put(layer, cfg.get("banner", "Цена видна до оплаты"), "onest-semibold", 30,
        base.ACCENT, pad + 78, pad + 28)
    place(canvas, layer, 82 - pad, 1070 - pad, p_trust)

    p_teaser = base.ease_out(base.clamp((t - 1.38) / 0.45))
    put(canvas, "Скоро выйдет", "onest-semibold", 30, base.INK, 82, 1738,
        opacity=p_teaser)
    put(canvas, "@stacklight", "onest-semibold", 28, base.ACCENT, 364, 1740,
        opacity=p_teaser)

    return canvas


# ---------------------------------------------------------------------------
# Scene 5 — CTA
# ---------------------------------------------------------------------------

def dark_stat(number: str, label: str) -> Image.Image:
    width, height = 276, 132
    layer = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    draw.rounded_rectangle((0, 0, width - 1, height - 1), radius=24,
                           fill="#24231e", outline="#3a382f", width=2)
    size = fit(number, "lora-italic", 62, 220)
    put(layer, number, "lora-italic", size, base.ACCENT_DARK, 22, 14)
    put(layer, label, "onest-medium", 23, "#bdb5a6", 22, 88)
    return layer


def scene_cta(t: float, cfg: dict, duration: float) -> Image.Image:
    canvas = base.dark_bg().copy()
    big_spark = alpha(base.spark(760, base.ACCENT_DARK), 0.10)
    if big_spark is not None:
        base.composite_at(canvas, big_spark, 560, -120)

    p = base.ease_out(base.clamp(t / 0.45))
    put(canvas, "НЕЗАВИСИМЫЙ AI-КАТАЛОГ", "onest-semibold", 27,
        base.ACCENT_DARK, 84, 132 + (1 - p) * 18, opacity=p, tracking=7)

    p1 = base.ease_out(base.clamp((t - 0.10) / 0.45))
    size = fit(cfg["title"], "onest-extra", 104, 920)
    put(canvas, cfg["title"], "onest-extra", size, base.CREAM, 84,
        205 + (1 - p1) * 28, opacity=p1)

    p2 = base.ease_out(base.clamp((t - 0.24) / 0.45))
    size = fit(cfg["accent"], "lora-italic", 112, 920)
    put(canvas, cfg["accent"], "lora-italic", size, base.ACCENT_DARK, 84,
        320 + (1 - p2) * 28, opacity=p2)

    p3 = base.ease_out(base.clamp((t - 0.44) / 0.45))
    base.paste_para(canvas, cfg["sub"], "onest", 32, "#b9b1a2", 84, 492,
                    gap=42, opacity=p3, start=0.44, t=t, stagger=0.08, slide=16)

    for index, (number, label) in enumerate(cfg["stats"]):
        p_stat = base.ease_out(base.clamp((t - 0.60 - index * 0.10) / 0.4))
        place(canvas, dark_stat(number, label), 72 + index * 302, 690, p_stat)

    p_pill = base.ease_out(base.clamp((t - 0.84) / 0.5))
    place(canvas, base.cta_url_pill(), 115, 1004, p_pill)

    p_link = base.ease_out(base.clamp((t - 1.10) / 0.45))
    label_w = put(canvas, "Подписывайтесь:", "onest-medium", 28,
                  "#9c9486", 84, 1288, opacity=p_link)
    put(canvas, "@stacklight", "onest-semibold", 34, base.ACCENT_DARK,
        84 + label_w + 12, 1281, opacity=p_link)

    p_free = base.ease_out(base.clamp((t - 1.30) / 0.4))
    put(canvas, "Бесплатно. Без регистрации.", "onest-medium", 27,
        "#9c9486", 84, 1360, opacity=p_free)

    return canvas


# ---------------------------------------------------------------------------
# Cover
# ---------------------------------------------------------------------------

def cover_frame(video: dict) -> Image.Image:
    cfg = video["cover"]
    canvas = base.paper_bg().copy()
    draw = ImageDraw.Draw(canvas)
    draw.rectangle((0, 0, 14, H), fill=base.ACCENT)

    canvas.alpha_composite(base.spark(66, base.ACCENT), (84, 138))
    put(canvas, "stacklight", "lora-bold", 72, base.INK, 170, 136)

    put(canvas, "НЕЗАВИСИМЫЙ AI-КАТАЛОГ", "onest-semibold", 25,
        base.MUTED, 84, 262, tracking=5)
    draw.ellipse((54, 273, 68, 287), fill=base.ACCENT)

    put(canvas, cfg["big"], "lora-italic", 270, base.ACCENT, 80, 320)
    y = 632
    for index, line in enumerate(cfg["title"]):
        size = fit(line, "onest-extra" if index == 0 else "onest-bold", 80, 900)
        put(canvas, line, "onest-extra" if index == 0 else "onest-bold",
            size, base.INK, 84, y)
        y += 100

    for index, line in enumerate(wrap(cfg["sub"], 32)):
        put(canvas, line, "onest", 34, base.MUTED, 84, 862 + index * 44)

    draw.line((84, 1040, 996, 1040), fill=base.LINE, width=2)
    put(canvas, "60 инструментов · 34 сравнения · 0 платных мест",
        "onest-medium", 27, base.INK_SOFT, 84, 1080)
    put(canvas, "Доступ, оплата и реальная цена — до покупки.",
        "onest", 26, base.MUTED, 84, 1140)

    draw.rectangle((0, 1510, W, H), fill=base.INK)
    canvas.alpha_composite(base.spark(34, base.ACCENT_DARK), (84, 1584))
    put(canvas, "Скоро выйдет", "onest-semibold", 54, base.CREAM, 138, 1564)
    put(canvas, "@stacklight", "onest-semibold", 34, base.ACCENT_DARK, 84, 1644)
    put(canvas, "AI-каталог с честными ценами", "onest", 24,
        "#bdb5a6", 84, 1692)
    draw.ellipse((880, 1574, 972, 1666), fill=base.ACCENT)
    base.draw_arrow(draw, 903, 1620, 42, base.CREAM, 5)
    return canvas


# ---------------------------------------------------------------------------
# Voice
# ---------------------------------------------------------------------------

def read_wav(path: Path) -> array.array:
    with wave.open(str(path), "rb") as handle:
        if handle.getnchannels() != 1 or handle.getsampwidth() != 2:
            raise SystemExit(f"{path.name}: нужен моно 16 бит")
        if handle.getframerate() != RATE_HZ:
            raise SystemExit(f"{path.name}: нужна частота {RATE_HZ}")
        return array.array("h", handle.readframes(handle.getnframes()))


def trim_silence(samples: array.array) -> array.array:
    peak = max((abs(value) for value in samples), default=0)
    threshold = max(TRIM_MIN, int(peak * TRIM_RELATIVE))
    first = next((i for i, value in enumerate(samples) if abs(value) > threshold), 0)
    last = next((i for i in range(len(samples) - 1, -1, -1)
                 if abs(samples[i]) > threshold), len(samples) - 1)
    pad = int(TRIM_PAD * RATE_HZ)
    return samples[max(0, first - pad):min(len(samples) - 1, last + pad) + 1]


def silence(seconds: float) -> array.array:
    return array.array("h", [0] * int(seconds * RATE_HZ))


def fade_edges(samples: array.array, seconds: float = 0.012) -> None:
    count = min(int(seconds * RATE_HZ), len(samples) // 2)
    for i in range(count):
        factor = i / count
        samples[i] = int(samples[i] * factor)
        samples[-1 - i] = int(samples[-1 - i] * factor)


async def synthesize(text: str, mp3: Path, rate: str, pitch: str,
                    volume: str = "+0%") -> None:
    last: Exception | None = None
    delays = (3.0, 3.0, 4.0, 5.0, 6.0, 8.0, 8.0, 10.0, 10.0, 12.0, 12.0)
    for attempt in range(len(delays) + 1):
        try:
            mp3.unlink(missing_ok=True)
            await edge_tts.Communicate(text, VOICE_NAME, rate=rate, pitch=pitch,
                                       volume=volume).save(str(mp3))
            if mp3.is_file() and mp3.stat().st_size > 0:
                return
            raise RuntimeError("Edge TTS returned an empty file")
        except Exception as error:  # network dependent / rate limited
            last = error
            if attempt < len(delays):
                await asyncio.sleep(delays[attempt])
    if last is not None:
        raise last
    raise RuntimeError("Edge TTS failed")


PHRASE_SPLIT = re.compile(r"[^.!?…:;]+[.!?…:;]?")
EMOTION_STYLES = {
    "calm": {"rate": -1, "pitch": 0, "volume": "+2%", "pause": 0.14},
    "skeptic": {"rate": 1, "pitch": 3, "volume": "+4%", "pause": 0.15},
    "alarm": {"rate": 5, "pitch": 7, "volume": "+12%", "pause": 0.12},
    "concern": {"rate": -3, "pitch": -2, "volume": "+3%", "pause": 0.18},
    "frustrated": {"rate": 3, "pitch": 5, "volume": "+9%", "pause": 0.13},
    "confused": {"rate": -4, "pitch": 2, "volume": "+3%", "pause": 0.18},
    "confident": {"rate": -2, "pitch": -3, "volume": "+5%", "pause": 0.16},
}
DEFAULT_EMOTIONS = ("calm", "calm", "calm", "calm", "calm", "calm")


def parse_adjust(value: str) -> int:
    match = re.search(r"[+-]?\d+", value)
    return int(match.group()) if match else 0


def split_phrases(text: str) -> list[str]:
    parts = [part.strip() for part in PHRASE_SPLIT.findall(text) if part.strip()]
    result: list[str] = []
    for part in parts:
        words = part.split()
        if " — " in part and len(words) > 4:
            left, right = part.split(" — ", 1)
            result.extend([left.strip() + " —", right.strip()])
        elif len(words) > 7 and ", " in part:
            left, right = part.split(", ", 1)
            if len(left.split()) >= 2 and len(right.split()) >= 3:
                result.extend([left.strip() + ",", right.strip()])
            else:
                result.append(part)
        else:
            result.append(part)
    return result or [text.strip()]


def phrase_style(text: str, index: int, count: int, rate: str, pitch: str,
                 emotion: str) -> tuple[str, str, str, float]:
    style = EMOTION_STYLES.get(emotion, EMOTION_STYLES["calm"])
    rate_value = parse_adjust(rate) + style["rate"]
    pitch_value = parse_adjust(pitch) + style["pitch"]
    volume = style["volume"]
    pause = style["pause"]
    stripped = text.rstrip()
    if stripped.endswith("?"):
        rate_value -= 3
        pitch_value += 12
        volume = "+10%"
        pause = 0.18
    elif stripped.endswith("!"):
        rate_value += 4
        pitch_value += 7
        volume = "+12%"
        pause = 0.14
    elif stripped.endswith((":", ";")):
        pause = 0.16
    elif stripped.endswith(("—", "–")):
        pause = 0.22
    elif stripped.endswith(","):
        pause = 0.12
    elif stripped.endswith((".", "…")):
        pause = 0.15
    if index == count - 1 and count > 1 and not stripped.endswith(("?", "!")):
        rate_value -= 2
        pitch_value -= 3
        volume = "+3%"
    if len(stripped.split()) <= 3 and not stripped.endswith(("?", "!")):
        rate_value += 2
        pitch_value += 1
    rate_value = max(-20, min(30, rate_value))
    pitch_value = max(-40, min(40, pitch_value))
    return f"{rate_value:+d}%", f"{pitch_value:+d}Hz", volume, pause


async def _render_lines(video: dict, out_dir: Path,
                        refresh: bool) -> tuple[list[Path], list[list[dict]]]:
    segments = out_dir / "segments"
    segments.mkdir(parents=True, exist_ok=True)
    files: list[Path] = []
    phrase_timings: list[list[dict]] = []
    emotions = video.get("emotions") or DEFAULT_EMOTIONS
    for index, text in enumerate(video["voice"], start=1):
        phrases = split_phrases(text)
        emotion = emotions[index - 1] if index - 1 < len(emotions) else "calm"
        line_pieces: list[array.array] = []
        line_phrases: list[dict] = []
        cursor = 0.0
        for phrase_index, phrase in enumerate(phrases, start=1):
            rate, pitch, volume, pause = phrase_style(
                phrase, phrase_index, len(phrases),
                video["rates"][index - 1], video["pitches"][index - 1], emotion,
            )
            stem = f"line{index:02d}-p{phrase_index:02d}"
            mp3 = segments / f"{stem}.mp3"
            wav = segments / f"{stem}.wav"
            meta_path = segments / f"{stem}.json"
            signature = {
                "engine": "prosody-v2",
                "voice": VOICE_NAME,
                "text": phrase,
                "rate": rate,
                "pitch": pitch,
                "volume": volume,
            }
            cached = False
            if not refresh and mp3.is_file() and mp3.stat().st_size > 0 and wav.is_file():
                try:
                    cached = json.loads(meta_path.read_text(encoding="utf-8")) == signature
                except (OSError, ValueError):
                    cached = False
            if not cached:
                await synthesize(phrase, mp3, rate, pitch, volume)
                subprocess.run(
                    [base.ffmpeg_binary(), "-y", "-loglevel", "error", "-i", str(mp3),
                     "-ac", "1", "-ar", str(RATE_HZ), "-sample_fmt", "s16", str(wav)],
                    check=True,
                )
                meta_path.write_text(json.dumps(signature, ensure_ascii=False, indent=2),
                                     encoding="utf-8")
                await asyncio.sleep(1.2)
            samples = trim_silence(read_wav(wav))
            fade_edges(samples)
            duration = len(samples) / RATE_HZ
            line_phrases.append({
                "text": phrase,
                "start": round(cursor, 3),
                "end": round(cursor + duration, 3),
                "rate": rate,
                "pitch": pitch,
                "volume": volume,
            })
            line_pieces.append(samples)
            cursor += duration
            if phrase_index < len(phrases):
                line_pieces.append(silence(pause))
                cursor += pause
        line = array.array("h")
        for piece in line_pieces:
            line.extend(piece)
        line_wav = segments / f"line{index:02d}.wav"
        with wave.open(str(line_wav), "wb") as handle:
            handle.setnchannels(1)
            handle.setsampwidth(2)
            handle.setframerate(RATE_HZ)
            handle.writeframes(line.tobytes())
        files.append(line_wav)
        phrase_timings.append(line_phrases)
    return files, phrase_timings


def make_voice(video: dict, out_dir: Path, refresh: bool = False) -> dict:
    files, phrase_timings = asyncio.run(_render_lines(video, out_dir, refresh))
    gaps = (0.30, GAP, GAP, GAP, GAP)
    pieces = [silence(INTRO)]
    cursor = INTRO
    timings = []
    for index, path in enumerate(files):
        samples = read_wav(path)
        fade_edges(samples)
        start = cursor
        end = start + len(samples) / RATE_HZ
        phrases = []
        for phrase in phrase_timings[index]:
            phrases.append({
                "text": phrase["text"],
                "start": round(start + float(phrase["start"]), 3),
                "end": round(start + float(phrase["end"]), 3),
                "rate": phrase["rate"],
                "pitch": phrase["pitch"],
                "volume": phrase["volume"],
            })
        timings.append({
            "line": index + 1,
            "name": SCENE_KEYS[index],
            "start": round(start, 3),
            "end": round(end, 3),
            "duration": round(end - start, 3),
            "phrases": phrases,
        })
        pieces.append(samples)
        cursor = end
        if index < len(files) - 1:
            pieces.append(silence(gaps[index]))
            cursor += gaps[index]
    pieces.append(silence(OUTRO))

    combined = array.array("h")
    for piece in pieces:
        combined.extend(piece)
    voice_path = out_dir / "voice.wav"
    with wave.open(str(voice_path), "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(RATE_HZ)
        handle.writeframes(combined.tobytes())

    total = len(combined) / RATE_HZ
    starts = [0.0] + [timings[i]["start"] - 0.10 for i in range(1, len(timings))]
    scenes = []
    for index, key in enumerate(SCENE_KEYS):
        start = starts[index]
        end = starts[index + 1] if index + 1 < len(starts) else total
        scenes.append({
            "name": MUSIC_NAMES[index],
            "key": key,
            "start": round(start, 3),
            "end": round(end, 3),
            "nominal": round(end - start, 3),
        })

    payload = {
        "slug": video["slug"],
        "duration": round(total, 3),
        "voice": VOICE_NAME,
        "rate": video["rates"],
        "pitch": video["pitches"],
        "emotions": video.get("emotions", list(DEFAULT_EMOTIONS)),
        "lines": timings,
        "scenes": scenes,
    }
    (out_dir / "timings.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"{video['slug']}: voice {total:.2f} s -> {voice_path}")
    for scene in scenes:
        print(f"  {scene['key']:<8} {scene['start']:5.2f}-{scene['end']:5.2f}")
    return payload


# ---------------------------------------------------------------------------
# Music
# ---------------------------------------------------------------------------

def make_music(video: dict, out_dir: Path, timings: dict) -> None:
    env = os.environ.copy()
    env["STACKLIGHT_TIMINGS"] = str(out_dir / "timings.json")
    env["STACKLIGHT_MUSIC_OUT"] = str(out_dir / "music.wav")
    subprocess.run([sys.executable, str(VIDEO / "make_music.py")],
                   env=env, cwd=str(VIDEO), check=True)
    print(f"{video['slug']}: music -> {out_dir / 'music.wav'}")


# ---------------------------------------------------------------------------
# Rendering
# ---------------------------------------------------------------------------

def scene_frame(video: dict, index: int, local: float, duration: float) -> Image.Image:
    if index == 0:
        return scene_story(local, duration, video)
    key = SCENE_KEYS[index]
    cfg = video[key]
    if index == 1:
        return scene_hook(local, cfg, duration)
    if index == 2:
        return scene_problem(local, cfg, duration)
    if index == 3:
        return scene_proof(local, cfg, duration)
    if index == 4:
        return scene_benefit(local, cfg, duration)
    return scene_cta(local, cfg, duration)


def frame_at(video: dict, timings: dict, t: float) -> Image.Image:
    scenes = timings["scenes"]
    total = float(timings["duration"])
    t = base.clamp(t, 0.0, total - 1e-6)
    for index, scene in enumerate(scenes):
        start, end = float(scene["start"]), float(scene["end"])
        if start <= t < end:
            local = t - start
            current = scene_frame(video, index, local, end - start)
            if index == 5 and local < 0.36:
                prev_scene = scenes[index - 1]
                previous = scene_frame(video, index - 1,
                                       float(prev_scene["end"]) - float(prev_scene["start"]),
                                       float(prev_scene["end"]) - float(prev_scene["start"]))
                p = base.smooth(local / 0.36)
                dark = Image.new("RGBA", (W, H), base.DARK)
                if p < 0.5:
                    return Image.blend(previous, dark, p * 2)
                return Image.blend(dark, current, (p - 0.5) * 2)
            return current
    last = scenes[-1]
    return scene_frame(video, 5, float(last["end"]) - float(last["start"]),
                       float(last["end"]) - float(last["start"]))


def render_video(video: dict, out_dir: Path, timings: dict) -> Path:
    OUT.mkdir(parents=True, exist_ok=True)
    slug = video["slug"]
    target = OUT / f"stacklight-{slug}.mp4"
    silent = OUT / f"stacklight-{slug}-silent.mp4"
    voice = out_dir / "voice.wav"
    music = out_dir / "music.wav"
    if not voice.is_file():
        raise SystemExit(f"Нет озвучки: {voice}")
    if not music.is_file():
        raise SystemExit(f"Нет музыки: {music}")

    duration = float(timings["duration"])
    total = int(round(duration * FPS))
    fade_start = max(0.0, duration - 0.85)
    audio_filter = (
        "[1:a]aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo,"
        "highpass=f=70,lowpass=f=12000,"
        "equalizer=f=240:t=q:w=1.0:g=-1.2,"
        "equalizer=f=3000:t=q:w=1.2:g=1.2,"
        "acompressor=threshold=0.08:ratio=2:attack=8:release=120,"
        "volume=1.0[voice0];"
        "[voice0]asplit=2[voice][sc];"
        "[2:a]aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo,"
        "volume=0.16[music];"
        "[music][sc]sidechaincompress=threshold=0.035:ratio=5:attack=20:release=300[ducked];"
        "[voice][ducked]amix=inputs=2:duration=first:dropout_transition=0:normalize=0,"
        f"loudnorm=I=-16:TP=-1.5:LRA=11,aresample=48000,afade=t=out:st={fade_start:.2f}:d=0.85[a]"
    )
    cmd = [
        base.ffmpeg_binary(), "-y", "-loglevel", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
        "-i", "-", "-i", str(voice), "-i", str(music),
        "-filter_complex", audio_filter,
        "-map", "0:v:0", "-map", "[a]",
        "-c:v", "libx264", "-preset", "medium", "-crf", "18",
        "-profile:v", "high", "-level", "4.1", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-shortest",
        "-movflags", "+faststart", str(target),
    ]
    print(f"\n{slug}: {total} кадров, {duration:.1f} с, {W}x{H} @ {FPS} fps")
    process = subprocess.Popen(cmd, stdin=subprocess.PIPE,
                               stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    assert process.stdin is not None
    try:
        for index in range(total):
            image = frame_at(video, timings, index / FPS)
            process.stdin.write(image.convert("RGB").tobytes())
            if index % 60 == 0 or index == total - 1:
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
        [base.ffmpeg_binary(), "-y", "-i", str(target), "-an",
         "-c:v", "copy", "-movflags", "+faststart", str(silent)],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    cover = OUT / f"cover-{slug}.png"
    cover_frame(video).save(cover)
    print(f"Готово: {target}")
    print(f"Без звука: {silent}")
    print(f"Обложка: {cover}")
    return target


def render_stills(video: dict, timings: dict) -> None:
    folder = STILLS / video["slug"]
    folder.mkdir(parents=True, exist_ok=True)
    scenes = timings["scenes"]
    times = [1.0]
    for scene in scenes:
        start, end = float(scene["start"]), float(scene["end"])
        times.append(start + min(1.4, (end - start) * 0.45))
    for t in times:
        frame_at(video, timings, t).convert("RGB").save(folder / f"frame-{t:04.1f}.png")
        print(f"stills/{video['slug']}/frame-{t:04.1f}.png")
    cover_frame(video).convert("RGB").save(folder / "cover.png")
    print(f"stills/{video['slug']}/cover.png")


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def load_videos() -> list[dict]:
    payload = json.loads(CONTENT_PATH.read_text(encoding="utf-8"))
    videos = payload["videos"]
    if len(videos) != 3:
        raise SystemExit("series-content.json должен содержать 3 ролика")
    for video in videos:
        if len(video["voice"]) != 6:
            raise SystemExit(f"{video['slug']}: нужно 6 строк озвучки")
        if len(video["rates"]) != 6 or len(video["pitches"]) != 6:
            raise SystemExit(f"{video['slug']}: нужно 6 rates и 6 pitches")
        if video.get("emotions") and len(video["emotions"]) != 6:
            raise SystemExit(f"{video['slug']}: нужно 6 emotions или поле без него")
    return videos


def main() -> int:
    parser = argparse.ArgumentParser(description="Stacklight pre-launch shorts")
    parser.add_argument("--slug", default="all",
                        help="tri-podpiski, oplata-belarus, doverie или all")
    parser.add_argument("--skip-voice", action="store_true")
    parser.add_argument("--skip-music", action="store_true")
    parser.add_argument("--refresh-voice", action="store_true")
    parser.add_argument("--voice-only", action="store_true",
                        help="render voice.wav and timings.json, skip music and video")
    parser.add_argument("--stills", action="store_true")
    parser.add_argument("--cover-only", action="store_true")
    parser.add_argument("--time", type=float, default=None)
    parser.add_argument("--out", default=None)
    args = parser.parse_args()

    videos = load_videos()
    if args.slug != "all":
        videos = [video for video in videos if video["slug"] == args.slug]
        if not videos:
            raise SystemExit(f"Неизвестный ролик: {args.slug}")

    for video in videos:
        out_dir = AUDIO / video["slug"]
        out_dir.mkdir(parents=True, exist_ok=True)
        timings_path = out_dir / "timings.json"
        if args.time is not None:
            if not timings_path.is_file():
                raise SystemExit(f"Сначала озвучьте {video['slug']}")
            timings = json.loads(timings_path.read_text(encoding="utf-8"))
            target = Path(args.out) if args.out else VIDEO / f"preview-{video['slug']}.png"
            frame_at(video, timings, args.time).convert("RGB").save(target)
            print(target)
            return 0

        if args.cover_only:
            target = OUT / f"cover-{video['slug']}.png"
            OUT.mkdir(parents=True, exist_ok=True)
            cover_frame(video).save(target)
            print(target)
            continue

        if args.skip_voice:
            if not timings_path.is_file():
                raise SystemExit(f"Нет {timings_path}")
            timings = json.loads(timings_path.read_text(encoding="utf-8"))
        else:
            timings = make_voice(video, out_dir, refresh=args.refresh_voice)
        if args.voice_only:
            continue
        if not args.skip_music:
            make_music(video, out_dir, timings)

        if args.stills:
            render_stills(video, timings)
        else:
            render_video(video, out_dir, timings)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
