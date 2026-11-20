"""Synthesize a soft electronic bed for the Stacklight promo.

The track is built from scratch with numpy: a warm pad, a plucked arpeggio,
a round bass and a light 96 BPM beat. It follows the timings from the new
six-scene voice-over: a soft story intro, a beat under the problem, an open
features section and a riser into the final CTA. No external samples are
used, so the file is safe to publish.

Usage:
    python marketing/video/make_music.py
"""
from __future__ import annotations

import json
import math
import os
import wave
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent
OUT = Path(os.environ.get("STACKLIGHT_MUSIC_OUT", ROOT / "audio-v2" / "music.wav"))
TIMINGS_PATH = Path(os.environ.get("STACKLIGHT_TIMINGS", ROOT / "audio-v2" / "timings.json"))

SR = 44100
BPM = 96.0
BEAT = 60.0 / BPM
BAR = 4.0 * BEAT

TIMINGS = json.loads(TIMINGS_PATH.read_text(encoding="utf-8")) if TIMINGS_PATH.is_file() else None
VOICE_DURATION = float(TIMINGS["duration"]) if TIMINGS else 38.0
SCENE_START = {item["name"]: float(item["start"]) for item in TIMINGS["scenes"]} if TIMINGS else {
    "story": 0.0,
    "hook": 5.13,
    "problem": 12.32,
    "solution": 20.90,
    "features": 24.77,
    "cta": 32.22,
}
# Keep the bed a little longer than the voice; the video fades the mix at the
# very end. Round up to a full bar so the last chord is not cut mid-phrase.
DURATION = max(30.0, math.ceil((VOICE_DURATION + 1.0) / BAR) * BAR)
HOOK = SCENE_START["hook"]
PROBLEM = SCENE_START["problem"]
SOLUTION = SCENE_START["solution"]
FEATURES = SCENE_START["features"]
CTA = SCENE_START["cta"]

# Am — F — C — G, one bar each, three passes.
CHORDS = (
    ("Am", 110.00, (220.00, 261.63, 329.63), (440.00, 523.25, 659.25)),
    ("F", 87.31, (174.61, 220.00, 261.63), (349.23, 440.00, 523.25)),
    ("C", 130.81, (261.63, 329.63, 392.00), (523.25, 659.25, 783.99)),
    ("G", 98.00, (196.00, 246.94, 293.66), (392.00, 493.88, 587.33)),
)

rng = np.random.default_rng(20261118)
N = int(round(DURATION * SR))
T = np.arange(N) / SR


def section_gain(points: list[tuple[float, float]]) -> np.ndarray:
    xs = np.array([p[0] for p in points], dtype=np.float64)
    ys = np.array([p[1] for p in points], dtype=np.float64)
    return np.interp(T, xs, ys)


def pad_note(freq: float, duration: float, detune: float = 0.0) -> np.ndarray:
    n = int(round(duration * SR))
    t = np.arange(n) / SR
    attack = np.clip(t / 0.55, 0.0, 1.0) ** 1.6
    release = np.clip((duration - t) / 0.65, 0.0, 1.0) ** 1.4
    env = attack * release
    f = freq * (1.0 + detune)
    wave = (
        np.sin(2.0 * np.pi * f * t)
        + 0.34 * np.sin(2.0 * np.pi * 2.0 * f * t + 0.35)
        + 0.13 * np.sin(2.0 * np.pi * 3.0 * f * t + 0.8)
    )
    return wave * env


def pluck_note(freq: float, duration: float = 0.42) -> np.ndarray:
    n = int(round(duration * SR))
    t = np.arange(n) / SR
    env = np.exp(-t / 0.15) * np.clip(t / 0.006, 0.0, 1.0)
    wave = (
        np.sin(2.0 * np.pi * freq * t)
        + 0.38 * np.sin(2.0 * np.pi * 2.0 * freq * t + 0.2)
        + 0.12 * np.sin(2.0 * np.pi * 3.0 * freq * t + 0.5)
    )
    return wave * env


def bass_note(freq: float, duration: float = 0.62) -> np.ndarray:
    n = int(round(duration * SR))
    t = np.arange(n) / SR
    env = np.exp(-t / 0.30) * np.clip(t / 0.012, 0.0, 1.0)
    wave = (
        np.sin(2.0 * np.pi * freq * t)
        + 0.22 * np.sin(2.0 * np.pi * 2.0 * freq * t)
        + 0.08 * np.sin(2.0 * np.pi * 3.0 * freq * t)
    )
    return wave * env


def kick(duration: float = 0.34) -> np.ndarray:
    n = int(round(duration * SR))
    t = np.arange(n) / SR
    freq = 128.0 * np.exp(-t / 0.045) + 44.0
    phase = 2.0 * np.pi * np.cumsum(freq) / SR
    env = np.exp(-t / 0.16) * np.clip(t / 0.003, 0.0, 1.0)
    click = rng.normal(0.0, 1.0, n) * np.exp(-t / 0.008) * 0.18
    return (np.sin(phase) + click) * env


def hat(duration: float = 0.08) -> np.ndarray:
    n = int(round(duration * SR))
    t = np.arange(n) / SR
    noise = rng.normal(0.0, 1.0, n)
    spec = np.fft.rfft(noise)
    freqs = np.fft.rfftfreq(n, 1.0 / SR)
    spec[freqs < 6000.0] = 0.0
    noise = np.fft.irfft(spec, n)
    env = np.exp(-t / 0.026) * np.clip(t / 0.002, 0.0, 1.0)
    return noise * env


def clap(duration: float = 0.20) -> np.ndarray:
    n = int(round(duration * SR))
    t = np.arange(n) / SR
    noise = rng.normal(0.0, 1.0, n)
    spec = np.fft.rfft(noise)
    freqs = np.fft.rfftfreq(n, 1.0 / SR)
    spec[(freqs < 1100.0) | (freqs > 3600.0)] = 0.0
    noise = np.fft.irfft(spec, n)
    env = np.exp(-t / 0.085) * np.clip(t / 0.002, 0.0, 1.0)
    body = np.sin(2.0 * np.pi * 185.0 * t) * np.exp(-t / 0.06) * 0.18
    return (noise + body) * env


def add(target: np.ndarray, source: np.ndarray, at: float, gain: float = 1.0) -> None:
    start = int(round(at * SR))
    if start >= target.size:
        return
    end = min(start + source.size, target.size)
    target[start:end] += source[: end - start] * gain


def main() -> None:
    pad_l = np.zeros(N)
    pad_r = np.zeros(N)
    arp_l = np.zeros(N)
    arp_r = np.zeros(N)
    bass = np.zeros(N)
    drums = np.zeros(N)
    hats_l = np.zeros(N)
    hats_r = np.zeros(N)
    claps = np.zeros(N)

    bars = int(np.ceil(DURATION / BAR))
    for bar in range(bars):
        _, root, chord, arp_notes = CHORDS[bar % len(CHORDS)]
        start = bar * BAR

        # Warm pad, slightly detuned between the channels.
        for index, freq in enumerate(chord):
            detune = 0.0016 * (1 if index % 2 == 0 else -1)
            add(pad_l, pad_note(freq, BAR + 0.5, detune), start)
            add(pad_r, pad_note(freq, BAR + 0.5, -detune), start)

        # Plucked arpeggio: eight notes per bar.
        pattern = (0, 1, 2, 1, 0, 2, 1, 2)
        for step in range(8):
            freq = arp_notes[pattern[step]]
            note = pluck_note(freq)
            at = start + step * BEAT / 2.0
            pan = 0.5 + 0.22 * np.sin(step * 1.7)
            add(arp_l, note, at, 1.0 - pan)
            add(arp_r, note, at, pan)

        # Round bass on the first and third beat.
        for beat in (0, 2):
            add(bass, bass_note(root), start + beat * BEAT, 1.0)
        if bar >= 4:
            add(bass, bass_note(root * 1.4983), start + 3.5 * BEAT, 0.55)

        # Light beat: kick on 1 and 3, an extra push in the second half.
        for beat in (0, 2):
            add(drums, kick(), start + beat * BEAT, 1.0)
        if bar >= 6:
            add(drums, kick(), start + 3.5 * BEAT, 0.55)

        # Off-beat hats, split across the stereo field.
        for beat in range(4):
            add(hats_l, hat(), start + (beat + 0.5) * BEAT, 0.9)
            add(hats_r, hat(), start + (beat + 0.5) * BEAT + 0.006, 0.9)

        # Clap on 2 and 4.
        for beat in (1, 3):
            add(claps, clap(), start + beat * BEAT, 1.0)

    # Ping-pong delay for the arpeggio.
    delay = int(round(BEAT / 2.0 * SR))
    echo_l = np.zeros(N)
    echo_r = np.zeros(N)
    for step, gain in ((1, 0.26), (2, 0.11)):
        shift = step * delay
        echo_l[shift:] += arp_r[:-shift] * gain
        echo_r[shift:] += arp_l[:-shift] * gain
    arp_l += echo_l
    arp_r += echo_r

    # Scene-aware arrangement. The story and hook are carried by the pad and
    # arpeggio; the beat arrives with the problem and opens up on the features.
    pad_gain = section_gain([(0.0, 0.0), (0.45, 1.0), (CTA + 4.0, 1.0), (DURATION, 0.0)])
    arp_gain = section_gain([(0.0, 0.35), (2.0, 0.55), (HOOK, 0.72), (PROBLEM, 0.95), (FEATURES, 0.90), (DURATION, 0.35)])
    bass_gain = section_gain([(0.0, 0.0), (PROBLEM - 0.9, 0.0), (PROBLEM + 0.1, 0.9), (SOLUTION, 1.0), (DURATION, 0.55)])
    drum_gain = section_gain([(0.0, 0.0), (PROBLEM - 0.8, 0.0), (PROBLEM + 0.2, 0.85), (SOLUTION, 0.9), (SOLUTION + 0.6, 1.0), (DURATION, 0.5)])
    hat_gain = section_gain([(0.0, 0.0), (PROBLEM - 0.5, 0.0), (PROBLEM + 0.2, 0.65), (SOLUTION, 0.8), (DURATION, 0.35)])
    clap_gain = section_gain([(0.0, 0.0), (SOLUTION - 0.3, 0.0), (SOLUTION + 0.3, 0.75), (DURATION, 0.45)])

    # Riser into the CTA and a soft impact on the cut.
    riser = np.zeros(N)
    rise_start = int(round((CTA - 1.35) * SR))
    rise_end = int(round(CTA * SR))
    rise_t = np.arange(rise_end - rise_start) / SR
    rise_env = (rise_t / rise_t[-1]) ** 2.4
    rise_noise = rng.normal(0.0, 1.0, rise_end - rise_start)
    spec = np.fft.rfft(rise_noise)
    freqs = np.fft.rfftfreq(rise_noise.size, 1.0 / SR)
    spec[freqs < 2500.0] = 0.0
    rise_noise = np.fft.irfft(spec, rise_noise.size)
    riser[rise_start:rise_end] += rise_noise * rise_env
    impact = np.zeros(N)
    add(impact, kick(0.9), CTA, 1.4)
    add(impact, clap(0.8), CTA, 0.5)

    music_l = (
        pad_l * pad_gain * 0.12
        + arp_l * arp_gain * 0.16
        + (bass + drums) * bass_gain * 0.30
        + hats_l * hat_gain * 0.075
        + claps * clap_gain * 0.13
        + riser * 0.045
        + impact * 0.18
    )
    music_r = (
        pad_r * pad_gain * 0.12
        + arp_r * arp_gain * 0.16
        + (bass + drums) * bass_gain * 0.30
        + hats_r * hat_gain * 0.075
        + claps * clap_gain * 0.13
        + riser * 0.045
        + impact * 0.18
    )

    # Gentle high-pass to remove DC and sub rumble below the kick.
    for channel in (music_l, music_r):
        spec = np.fft.rfft(channel)
        freqs = np.fft.rfftfreq(channel.size, 1.0 / SR)
        spec[freqs < 28.0] = 0.0
        channel[:] = np.fft.irfft(spec, channel.size)

    mix = np.stack([music_l, music_r], axis=1)
    peak = float(np.max(np.abs(mix)))
    if peak > 0:
        mix = mix / peak * 0.82
    # Soft saturation rounds off the kick and keeps the bed warm.
    mix = np.tanh(mix * 1.05) / np.tanh(1.05)
    mix *= 0.82

    OUT.parent.mkdir(parents=True, exist_ok=True)
    pcm = np.clip(mix * 32767.0, -32768.0, 32767.0).astype("<i2")
    with wave.open(str(OUT), "wb") as handle:
        handle.setnchannels(2)
        handle.setsampwidth(2)
        handle.setframerate(SR)
        handle.writeframes(pcm.tobytes())

    rms = float(np.sqrt(np.mean(mix**2)))
    print(f"music.wav: {DURATION:.2f} s, {OUT.stat().st_size / 1024:.0f} KB")
    print(f"  peak: {20 * np.log10(max(peak, 1e-9)):.1f} dBFS, RMS: {20 * np.log10(max(rms, 1e-9)):.1f} dBFS")


if __name__ == "__main__":
    main()
