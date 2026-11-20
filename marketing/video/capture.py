"""Capture mobile screenshots of the local Stacklight site for the promo video.

The script drives headless Chrome through the DevTools protocol, emulates an
iPhone-sized viewport, forces the light theme and saves 3x PNG screenshots.

Usage:
    python marketing/video/capture.py

Requires the local server: python -m http.server 4173 --directory docs
"""
from __future__ import annotations

import base64
import json
import os
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from smoke_test import WS  # noqa: E402

CHROME = os.environ.get("STACKLIGHT_CHROME", r"C:\Program Files\Google\Chrome\Application\chrome.exe")
BASE_URL = os.environ.get("STACKLIGHT_BASE_URL", "http://127.0.0.1:4173")
OUT = Path(__file__).resolve().parent / "shots"
PROFILE = Path(tempfile.gettempdir()) / "stacklight-video" / "chrome-profile"

SPECS = [
    ("home_top", "/", None, "start"),
    ("home_stack", "/", ".stack-board", "center"),
    ("tools_top", "/tools/", None, "start"),
    ("tools_filters", "/tools/", ".access-filters", "center"),
    ("tools_cards", "/tools/", ".tools-grid", "start"),
    ("tool_top", "/tools/chatgpt.html", None, "start"),
    ("comparison_top", "/comparisons/chatgpt-vs-claude.html", None, "start"),
    ("comparison_table", "/comparisons/chatgpt-vs-claude.html", ".vs-table-scroll", "center"),
    ("stacks_top", "/stacks/", None, "start"),
    ("stacks_cards", "/stacks/", ".stack-grid", "start"),
    ("calc_top", "/calculator.html", None, "start"),
    ("calc_result", "/calculator.html", ".calc-result", "center"),
    ("quiz_top", "/quiz.html", None, "start"),
    ("guide_belarus", "/guides/oplata-i-dostup-ai-v-belarusi.html", None, "start"),
    ("guide_belarus_table", "/guides/oplata-i-dostup-ai-v-belarusi.html", ".prose table", "center"),
    ("about_method", "/methodology.html", ".prose", "start"),
]


def free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def wait_for_chrome(port: int) -> str:
    for _ in range(120):
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/json/list", timeout=1) as response:
                targets = json.load(response)
            pages = [target for target in targets if target.get("type") == "page"]
            if pages:
                return pages[0]["webSocketDebuggerUrl"]
        except Exception:
            time.sleep(0.1)
    raise SystemExit("Chrome did not expose a debugging target")


def wait_ready(ws: WS, timeout: float = 15.0) -> None:
    end = time.time() + timeout
    while time.time() < end:
        if ws.eval("document.readyState") == "complete":
            time.sleep(0.6)
            return
        time.sleep(0.1)
    raise SystemExit("Page did not load")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    PROFILE.mkdir(parents=True, exist_ok=True)
    port = free_port()
    proc = subprocess.Popen(
        [
            CHROME,
            "--headless=new",
            "--disable-gpu",
            "--hide-scrollbars",
            "--no-first-run",
            "--no-default-browser-check",
            f"--remote-debugging-port={port}",
            f"--user-data-dir={PROFILE}",
            "--window-size=800,900",
            "about:blank",
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    try:
        ws = WS(wait_for_chrome(port))
        ws.cmd("Page.enable")
        ws.cmd("Runtime.enable")
        ws.cmd(
            "Emulation.setDeviceMetricsOverride",
            {
                "width": 390,
                "height": 844,
                "deviceScaleFactor": 3,
                "mobile": True,
            },
        )
        ws.cmd(
            "Emulation.setEmulatedMedia",
            {
                "features": [
                    {"name": "prefers-color-scheme", "value": "light"},
                    {"name": "prefers-reduced-motion", "value": "reduce"},
                ]
            },
        )

        for name, path, selector, block in SPECS:
            ws.cmd("Page.navigate", {"url": BASE_URL + path})
            wait_ready(ws)
            # The promo screenshots must show the site, not the consent banner.
            ws.eval(
                """(() => {
                  document.querySelectorAll('[data-cookie-banner]').forEach((el) => el.remove());
                  document.querySelectorAll('.toast, [data-toast]').forEach((el) => el.remove());
                  document.body.style.paddingBottom = '0';
                  return true;
                })()"""
            )
            if selector:
                ws.eval(
                    f"""(() => {{
                      const el = document.querySelector({json.dumps(selector)});
                      if (el) el.scrollIntoView({{block: {json.dumps(block)}, behavior: 'instant'}});
                      return Boolean(el);
                    }})()"""
                )
                time.sleep(0.35)
            shot = ws.cmd(
                "Page.captureScreenshot",
                {"format": "png", "fromSurface": True},
            )
            target = OUT / f"{name}.png"
            target.write_bytes(base64.b64decode(shot["data"]))
            print(f"{name}: {target.name}")
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except Exception:
            proc.kill()


if __name__ == "__main__":
    main()
