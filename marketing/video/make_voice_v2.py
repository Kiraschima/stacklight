"""Generate the improved Russian voice-over and its exact timeline.

The text is matched to the on-screen headlines and cards. The first line is
the story intro (a person choosing an AI tool and looking for a place to
compare them), then the five original scenes follow. Edge TTS gives a natural
neural voice; per-line tempo and pitch changes plus punctuation make the
delivery more emotional and less metronomic. Each synthesized clip is trimmed
of its lead/tail silence before assembly: Edge TTS leaves about 0.75 s of dead
air at the end of every line, which otherwise turns five short pauses into
five long ones. The script also writes a 48 kHz `voice.wav` and `timings.json`,
so the video can be rebuilt against the new scene boundaries.
"""
from __future__ import annotations

import asyncio
import array
import json
import subprocess
import wave
from pathlib import Path

import edge_tts

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "audio-v2"
SEGMENTS = OUT / "segments"
VOICE = "ru-RU-SvetlanaNeural"
# A real narrator does not hold one tempo for the whole video. These small
# per-line differences keep the delivery alive without sounding rushed:
# thoughtful intro, confident hook, serious problem, warm solution, energetic
# features and a calm CTA.
RATES = ("+5%", "+9%", "+10%", "+3%", "+7%", "+5%")
# Pitch is the second emotional lever: a little lower on the problem, lighter
# on the hook and features. Edge TTS accepts signed Hz values.
PITCHES = ("-2Hz", "+2Hz", "-3Hz", "-1Hz", "+2Hz", "+0Hz")
INTRO = 0.30
GAP = 0.30
OUTRO = 0.70
# Edge TTS returns 24 kHz; keeping 48 kHz avoids an extra downsample before
# the final mix.
RATE_HZ = 48000
# Edge TTS pads every clip with silence. Keep only a tiny breathing room around
# the actual speech, then add the intentional GAPS between lines.
TRIM_PAD = 0.05
TRIM_RELATIVE = 0.002
TRIM_MIN = 16

SCENES = ("story", "hook", "problem", "solution", "features", "cta")
# The story gets a small visual tail for the camera push-in. The old 0.75 s
# gap made the pause before the hook feel like dead air.
GAPS = (0.38, GAP, GAP, GAP, GAP)

try:
    import imageio_ffmpeg

    FFMPEG = Path(imageio_ffmpeg.get_ffmpeg_exe())
except Exception:
    FFMPEG = Path(
        r"C:\Users\divak\AppData\Local\Programs\Python\Python312\Lib\site-packages"
        r"\imageio_ffmpeg\binaries\ffmpeg-win-x86_64-v9.0.2.exe"
    )

LINES = [
    line.strip()
    for line in (ROOT / "voice-lines.txt").read_text(encoding="utf-8").splitlines()
    if line.strip()
]
if len(LINES) != len(SCENES):
    raise SystemExit(f"В voice-lines.txt должно быть {len(SCENES)} строк, найдено {len(LINES)}")
if len(RATES) != len(SCENES):
    raise SystemExit("Количество RATES должно совпадать с количеством сцен")
if len(PITCHES) != len(SCENES):
    raise SystemExit("Количество PITCHES должно совпадать с количеством сцен")
if len(GAPS) != len(LINES) - 1:
    raise SystemExit("Количество пауз GAPS должно быть на одну меньше количества строк")


def read_wav(path: Path) -> array.array:
    with wave.open(str(path), "rb") as handle:
        if handle.getnchannels() != 1 or handle.getsampwidth() != 2:
            raise SystemExit(f"{path.name}: нужен моно 16 бит")
        if handle.getframerate() != RATE_HZ:
            raise SystemExit(f"{path.name}: нужна частота {RATE_HZ}")
        return array.array("h", handle.readframes(handle.getnframes()))


def trim_silence(samples: array.array) -> array.array:
    """Remove Edge TTS lead/tail padding while keeping a short natural pad."""
    peak = max((abs(value) for value in samples), default=0)
    threshold = max(TRIM_MIN, int(peak * TRIM_RELATIVE))
    first = next((index for index, value in enumerate(samples) if abs(value) > threshold), 0)
    last = next(
        (index for index in range(len(samples) - 1, -1, -1) if abs(samples[index]) > threshold),
        len(samples) - 1,
    )
    pad = int(TRIM_PAD * RATE_HZ)
    first = max(0, first - pad)
    last = min(len(samples) - 1, last + pad)
    return samples[first : last + 1]


def silence(seconds: float) -> array.array:
    return array.array("h", [0] * int(seconds * RATE_HZ))


def fade_edges(samples: array.array, seconds: float = 0.012) -> None:
    count = min(int(seconds * RATE_HZ), len(samples) // 2)
    for i in range(count):
        factor = i / count
        samples[i] = int(samples[i] * factor)
        samples[-1 - i] = int(samples[-1 - i] * factor)


async def synthesize(text: str, mp3: Path, rate: str, pitch: str) -> None:
    """Edge TTS occasionally drops a request; retry a couple of times."""
    last_error: Exception | None = None
    for attempt in range(3):
        try:
            await edge_tts.Communicate(text, VOICE, rate=rate, pitch=pitch).save(str(mp3))
            return
        except Exception as error:  # pragma: no cover - network dependent
            last_error = error
            if attempt < 2:
                await asyncio.sleep(0.7 + attempt * 0.5)
    assert last_error is not None
    raise last_error


async def generate() -> list[Path]:
    SEGMENTS.mkdir(parents=True, exist_ok=True)
    files: list[Path] = []
    for index, text in enumerate(LINES, start=1):
        mp3 = SEGMENTS / f"line{index:02d}.mp3"
        wav = SEGMENTS / f"line{index:02d}.wav"
        await synthesize(text, mp3, RATES[index - 1], PITCHES[index - 1])
        subprocess.run(
            [
                str(FFMPEG), "-y", "-loglevel", "error", "-i", str(mp3),
                "-ac", "1", "-ar", str(RATE_HZ), "-sample_fmt", "s16", str(wav),
            ],
            check=True,
        )
        files.append(wav)
    return files


def main() -> None:
    files = asyncio.run(generate())
    pieces = [silence(INTRO)]
    cursor = INTRO
    timings = []
    for index, path in enumerate(files):
        samples = trim_silence(read_wav(path))
        fade_edges(samples)
        start = cursor
        end = start + len(samples) / RATE_HZ
        timings.append(
            {
                "line": index + 1,
                "name": SCENES[index],
                "start": round(start, 3),
                "end": round(end, 3),
                "duration": round(end - start, 3),
            }
        )
        pieces.append(samples)
        cursor = end
        if index < len(files) - 1:
            gap = GAPS[index]
            pieces.append(silence(gap))
            cursor += gap
    pieces.append(silence(OUTRO))

    combined = array.array("h")
    for piece in pieces:
        combined.extend(piece)

    out = OUT / "voice.wav"
    with wave.open(str(out), "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(RATE_HZ)
        handle.writeframes(combined.tobytes())

    total = len(combined) / RATE_HZ
    # Each scene starts 0.10 s before its phrase, so the picture lands first.
    # The first scene starts at zero; the last one runs through the outro.
    starts = [0.0] + [timings[i]["start"] - 0.10 for i in range(1, len(timings))]
    scenes = []
    for index, name in enumerate(SCENES):
        start = starts[index]
        end = starts[index + 1] if index + 1 < len(starts) else total
        scenes.append(
            {
                "name": name,
                "start": round(start, 3),
                "end": round(end, 3),
                "nominal": round(end - start, 3),
            }
        )

    payload = {
        "duration": round(total, 3),
        "voice": VOICE,
        "rate": list(RATES),
        "pitch": list(PITCHES),
        "lines": timings,
        "scenes": scenes,
    }
    (OUT / "timings.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"voice.wav: {total:.2f} s, {out.stat().st_size / 1024:.0f} KB")
    for item in timings:
        print(f"  line {item['line']} ({item['name']}): {item['start']:.2f}-{item['end']:.2f} ({item['duration']:.2f} s)")
    for item in scenes:
        print(f"  scene {item['name']}: {item['start']:.2f}-{item['end']:.2f} ({item['end'] - item['start']:.2f} s)")


if __name__ == "__main__":
    main()
