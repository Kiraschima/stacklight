"""Headless Chrome smoke test for Stacklight using the DevTools protocol.

This is a development helper, not part of the site build. It launches Chrome,
checks core interactions, captures screenshots and prints a report.
"""
from __future__ import annotations

import base64
import hashlib
import json
import os
import random
import shutil
import socket
import struct
import subprocess
import tempfile
import time
import urllib.request
from pathlib import Path

CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
BASE_URL = "http://127.0.0.1:4173"
SHOTS = Path(tempfile.gettempdir()) / "stacklight-shots"
PORT = 9333 + random.randint(0, 200)
ROOT = Path(__file__).resolve().parent.parent
CHANGELOG_COUNT = len(json.loads((ROOT / "content" / "changelog.json").read_text(encoding="utf-8")))
TOOLS = json.loads((ROOT / "content" / "tools.json").read_text(encoding="utf-8"))
COMPARISONS = json.loads((ROOT / "content" / "comparisons.json").read_text(encoding="utf-8"))


class WS:
    def __init__(self, url: str):
        _, rest = url.split("://", 1)
        hostport, path = rest.split("/", 1)
        host, port = hostport.split(":")
        self.sock = socket.create_connection((host, int(port)), timeout=30)
        key = base64.b64encode(os.urandom(16)).decode()
        req = (
            f"GET /{path} HTTP/1.1\r\n"
            f"Host: {host}:{port}\r\n"
            "Upgrade: websocket\r\n"
            "Connection: Upgrade\r\n"
            f"Sec-WebSocket-Key: {key}\r\n"
            "Sec-WebSocket-Version: 13\r\n\r\n"
        )
        self.sock.sendall(req.encode())
        response = b""
        while b"\r\n\r\n" not in response:
            response += self.sock.recv(4096)
        if b"101" not in response.split(b"\r\n", 1)[0]:
            raise RuntimeError(response.decode(errors="replace"))
        self.next_id = 0

    def _send_frame(self, payload: bytes, opcode: int = 1) -> None:
        mask = os.urandom(4)
        header = bytearray([0x80 | opcode])
        length = len(payload)
        if length < 126:
            header.append(0x80 | length)
        elif length < 65536:
            header.append(0x80 | 126)
            header += struct.pack(">H", length)
        else:
            header.append(0x80 | 127)
            header += struct.pack(">Q", length)
        header += mask
        masked = bytes(b ^ mask[i % 4] for i, b in enumerate(payload))
        self.sock.sendall(bytes(header) + masked)

    def _read_exact(self, n: int) -> bytes:
        data = b""
        while len(data) < n:
            chunk = self.sock.recv(n - len(data))
            if not chunk:
                raise RuntimeError("socket closed")
            data += chunk
        return data

    def recv(self) -> dict:
        data = b""
        while True:
            first, second = self._read_exact(2)
            fin = bool(first & 0x80)
            opcode = first & 0x0F
            length = second & 0x7F
            if length == 126:
                length = struct.unpack(">H", self._read_exact(2))[0]
            elif length == 127:
                length = struct.unpack(">Q", self._read_exact(8))[0]
            if second & 0x80:
                mask = self._read_exact(4)
                payload = bytes(b ^ mask[i % 4] for i, b in enumerate(self._read_exact(length)))
            else:
                payload = self._read_exact(length)
            if opcode == 9:
                self._send_frame(payload, opcode=10)
                continue
            if opcode == 10:
                continue
            data += payload
            if fin:
                break
        return json.loads(data.decode())

    def cmd(self, method: str, params: dict | None = None) -> dict:
        self.next_id += 1
        msg = {"id": self.next_id, "method": method, "params": params or {}}
        self._send_frame(json.dumps(msg).encode())
        while True:
            reply = self.recv()
            if reply.get("id") == self.next_id:
                if "error" in reply:
                    raise RuntimeError(f"{method}: {reply['error']}")
                return reply.get("result", {})

    def eval(self, expression: str, await_promise: bool = False):
        result = self.cmd(
            "Runtime.evaluate",
            {
                "expression": expression,
                "returnByValue": True,
                "awaitPromise": await_promise,
                "userGesture": True,
            },
        )
        if "exceptionDetails" in result:
            raise RuntimeError(result["exceptionDetails"].get("text") or result)
        return result.get("result", {}).get("value")


def wait_ready(ws: WS, timeout: float = 15.0) -> None:
    end = time.time() + timeout
    while time.time() < end:
        try:
            if ws.eval("document.readyState") == "complete":
                time.sleep(0.45)
                return
        except Exception:
            pass
        time.sleep(0.1)
    raise RuntimeError("page did not load")


def navigate(ws: WS, url: str) -> None:
    ws.cmd("Page.navigate", {"url": url})
    wait_ready(ws)


def shot(ws: WS, name: str, width: int = 1440, height: int = 900, full: bool = False) -> str:
    ws.cmd("Emulation.setDeviceMetricsOverride", {"width": width, "height": height, "deviceScaleFactor": 1, "mobile": width < 600})
    time.sleep(0.3)
    params = {"format": "png", "fromSurface": True, "captureBeyondViewport": full}
    if full:
        metrics = ws.cmd("Page.getLayoutMetrics")
        size = metrics["cssContentSize"]
        params["clip"] = {"x": 0, "y": 0, "width": width, "height": min(size["height"], 8000), "scale": 1}
    data = ws.cmd("Page.captureScreenshot", params)["data"]
    SHOTS.mkdir(parents=True, exist_ok=True)
    target = SHOTS / f"{name}.png"
    target.write_bytes(base64.b64decode(data))
    return str(target)


def shot_section(ws: WS, name: str, selector: str, width: int = 390) -> str:
    """Capture one element at full width, even below the viewport."""
    rect = ws.eval(
        "(() => { const el = document.querySelector(" + json.dumps(selector) + ");"
        " if (!el) return null; const r = el.getBoundingClientRect();"
        " return { x: r.left + window.scrollX, y: r.top + window.scrollY, w: r.width, h: r.height }; })()"
    )
    if not rect:
        raise RuntimeError(f"section not found: {selector}")
    x = max(0, rect["x"] - 12)
    y = max(0, rect["y"] - 12)
    clip_width = min(width, rect["w"] + 24)
    params = {
        "format": "png",
        "fromSurface": True,
        "captureBeyondViewport": True,
        "clip": {"x": x, "y": y, "width": clip_width, "height": min(rect["h"] + 24, 6000), "scale": 1},
    }
    data = ws.cmd("Page.captureScreenshot", params)["data"]
    SHOTS.mkdir(parents=True, exist_ok=True)
    target = SHOTS / f"{name}.png"
    target.write_bytes(base64.b64decode(data))
    return str(target)


def main() -> None:
    profile = Path(tempfile.mkdtemp(prefix="stacklight-cdp-"))
    proc = subprocess.Popen(
        [
            CHROME,
            "--headless=new",
            "--no-first-run",
            "--disable-gpu",
            f"--remote-debugging-port={PORT}",
            f"--user-data-dir={profile}",
            "--window-size=1440,900",
            "about:blank",
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        for _ in range(80):
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json/list", timeout=1) as r:
                    tabs = json.load(r)
                if tabs:
                    break
            except Exception:
                time.sleep(0.15)
        else:
            raise RuntimeError("Chrome did not start")
        ws = WS(tabs[0]["webSocketDebuggerUrl"])
        ws.cmd("Page.enable")
        ws.cmd("Runtime.enable")
        ws.cmd(
            "Page.addScriptToEvaluateOnNewDocument",
            {
                "source": "window.__errors=[];addEventListener('error',function(e){window.__errors.push(String(e.message))});addEventListener('unhandledrejection',function(e){window.__errors.push(String(e.reason))});"
            },
        )

        results: list[tuple[bool, str, str]] = []

        def check(name: str, condition: bool, extra: str = "") -> None:
            results.append((bool(condition), name, extra))

        # Home
        navigate(ws, BASE_URL + "/")
        check("home: title", "Stacklight" in (ws.eval("document.title") or ""))
        check("home: cards", ws.eval("document.querySelectorAll('.section-shortlist .tool-card').length") == 6)
        check("home: search data loads on demand", ws.eval(
            "!window.STACKLIGHT_SEARCH && !performance.getEntriesByType('resource').some(entry => entry.name.endsWith('/search-data.js'))"
        ) is True)
        check("home: no js errors", ws.eval("window.__errors.length") == 0, str(ws.eval("window.__errors")))
        shot(ws, "home-light-full", full=True)

        # Theme toggle persists
        ws.eval("document.querySelector('[data-theme-toggle]').click()")
        theme_after = ws.eval("document.documentElement.dataset.theme")
        stored = ws.eval("localStorage.getItem('stacklight:theme')")
        check("theme: toggles", theme_after in ("dark", "light"), str(theme_after))
        check("theme: stores raw value", stored in ("dark", "light"), str(stored))
        check(
            "theme: aria-pressed sync",
            ws.eval("document.querySelector('[data-theme-toggle]').getAttribute('aria-pressed')") == ("true" if theme_after == "dark" else "false"),
        )
        check(
            "theme: label sync",
            ("светлую" if theme_after == "dark" else "тёмную")
            in (ws.eval("document.querySelector('[data-theme-toggle]').getAttribute('aria-label')") or ""),
        )
        navigate(ws, BASE_URL + "/about.html")
        check("theme: persists after reload", ws.eval("document.documentElement.dataset.theme") == theme_after)
        ws.eval("localStorage.removeItem('stacklight:theme')")

        # Light screenshot of tool page
        ws.cmd("Emulation.setEmulatedMedia", {"features": [{"name": "prefers-color-scheme", "value": "light"}]})
        navigate(ws, BASE_URL + "/tools/chatgpt.html")
        shot(ws, "tool-light", full=True)
        check("tool: no js errors", ws.eval("window.__errors.length") == 0, str(ws.eval("window.__errors")))
        check("tool: alternatives link", ws.eval("document.querySelector('a[href$=\"alternatives/chatgpt.html\"]') !== null"))
        check("tool: trust panel", ws.eval("document.querySelector('.trust-panel') !== null"))
        check(
            "tool: logo",
            (ws.eval("(document.querySelector('.tool-detail-title img') || {}).getAttribute('src')") or "").endswith("/assets/logos/chatgpt.png"),
        )
        check(
            "tool: og image",
            (ws.eval("(document.querySelector('meta[property=\"og:image\"]') || {}).content") or "").endswith("/assets/og/tools/chatgpt.png"),
        )
        check(
            "tool: twitter card",
            ws.eval("(document.querySelector('meta[name=\"twitter:card\"]') || {}).content") == "summary_large_image",
        )
        check("tool: json-ld", (ws.eval("document.querySelectorAll('script[type=\"application/ld+json\"]').length") or 0) >= 3)

        # Save from detail page
        ws.eval("document.querySelector('.sidebar-actions [data-save]').click()")
        check("save: stored", "chatgpt" in (ws.eval("localStorage.getItem('stacklight:saved')") or ""))
        check("save: label", "Сохранено" in (ws.eval("document.querySelector('.sidebar-actions [data-save]').textContent") or ""))

        # Catalog filters
        navigate(ws, BASE_URL + "/tools/index.html")
        ws.eval(
            "var i=document.querySelector('[data-directory-search]');i.value='chatgpt';i.dispatchEvent(new Event('input',{bubbles:true}));"
        )
        time.sleep(0.4)
        matches = ws.eval("[...document.querySelectorAll('.tool-card:not(.is-filtered)')].map(card => card.dataset.slug)")
        check("catalog: search", "chatgpt" in matches and len(matches) < len(TOOLS))
        ws.eval("document.querySelector('[data-category-filter=\"design\"]').click()")
        time.sleep(0.3)
        check("catalog: category", ws.eval("document.querySelectorAll('.tool-card:not(.is-filtered)').length") == 0)
        ws.eval("document.querySelector('[data-reset-filters]').click()")
        time.sleep(0.3)
        total = ws.eval("document.querySelectorAll('[data-tool-card]').length")
        check("catalog: reset", ws.eval("document.querySelectorAll('.tool-card:not(.is-filtered)').length") == total)
        check("catalog: logos", ws.eval("document.querySelectorAll('.tool-card .tool-mark-logo img').length") == total)
        ws.eval("var c=document.querySelector('[data-country-filter]');c.value='BY';c.dispatchEvent(new Event('change'));")
        check("catalog: Belarus price options", "BYN" in ws.eval("document.querySelector('[data-price-filter] option[value=under2000]').textContent"))
        check("catalog: Belarus filter appears in the share URL", ws.eval("new URLSearchParams(location.search).get('country')") == "BY")
        ws.eval("document.querySelector('[data-reset-filters]').click()")
        ws.eval("document.querySelector('[data-price-filter]').value='paid';document.querySelector('[data-price-filter]').dispatchEvent(new Event('change',{bubbles:true}));")
        time.sleep(0.3)
        paid = ws.eval("document.querySelectorAll('.tool-card:not(.is-filtered)').length")
        check("catalog: paid filter", isinstance(paid, int) and 0 < paid < total, str(paid))
        shot(ws, "catalog-light", full=False)

        # Saved page
        ws.eval("localStorage.setItem('stacklight:saved', JSON.stringify(['chatgpt','canva']))")
        navigate(ws, BASE_URL + "/saved.html")
        check("saved: cards", ws.eval("document.querySelectorAll('.saved-card').length") == 2)
        check("saved: logos", ws.eval("document.querySelectorAll('.saved-card .tool-mark-logo img').length") == 2)
        check("saved: empty hidden", ws.eval("document.querySelector('[data-saved-empty]').hidden") is True)
        ws.eval("document.querySelector('.saved-card [data-save]').click()")
        time.sleep(0.3)
        check("saved: remove", ws.eval("document.querySelectorAll('.saved-card').length") == 1)
        shot(ws, "saved-light", full=False)

        # Compare page from query
        navigate(ws, BASE_URL + "/compare.html?tools=chatgpt,claude")
        check("compare: columns", ws.eval("document.querySelectorAll('.compare-table thead th').length") == 3)
        check("compare: logos", ws.eval("document.querySelectorAll('.compare-table .tool-mark-logo img').length") == 2)
        check("compare: rows", ws.eval("document.querySelectorAll('.compare-table tbody tr').length") == 9)
        check("compare: caption", ws.eval("document.querySelectorAll('.compare-table caption').length") == 1)
        check("compare: column scope", ws.eval("document.querySelectorAll('.compare-table thead th[scope=\"col\"]').length") == 3)
        check("compare: row scope", ws.eval("document.querySelectorAll('.compare-table tbody th[scope=\"row\"]').length") == 9)
        check("compare: tray hidden", ws.eval("document.querySelector('[data-compare-tray]').hidden") is True)
        shot(ws, "compare-light", full=False)
        ws.eval("document.querySelector('.compare-th-tool .compare-remove').click()")
        time.sleep(0.3)
        check("compare: remove", ws.eval("document.querySelectorAll('.compare-table thead th').length") == 2)
        ws.eval("localStorage.removeItem('stacklight:compare')")

        # Quiz: five steps and three recommendations
        navigate(ws, BASE_URL + "/quiz.html")
        check("quiz: five steps", ws.eval("document.querySelectorAll('[data-quiz-step]').length") == 5)
        check("quiz: one visible step", ws.eval("document.querySelectorAll('[data-quiz-step].is-active').length") == 1)
        check("quiz: next disabled first", ws.eval("document.querySelector('[data-quiz-next]').disabled") is True)
        for step in range(5):
            ws.eval(
                f"document.querySelector('[data-quiz-step=\"{step}\"] .quiz-option input').click()"
            )
            time.sleep(0.15)
            if step == 0:
                check("quiz: next enabled after choice", ws.eval("document.querySelector('[data-quiz-next]').disabled") is False)
            ws.eval("document.querySelector('[data-quiz-next]').click()")
            time.sleep(0.2)
        check("quiz: result visible", ws.eval("!document.querySelector('[data-quiz-result]').hidden"))
        check("quiz: three tools", ws.eval("document.querySelectorAll('.quiz-result-card').length") == 3)
        check("quiz: restart", ws.eval("document.querySelector('[data-quiz-restart]') !== null"))
        check("quiz: no js errors", ws.eval("window.__errors.length") == 0, str(ws.eval("window.__errors")))
        shot(ws, "quiz-light", full=True)

        # Calculator
        navigate(ws, BASE_URL + "/calculator.html?budget=126000&people=40")
        check("calculator: retains large stack budget", ws.eval("document.querySelector('[data-calc=budget]').value") == "126000")
        check("calculator: retains stack headcount", ws.eval("document.querySelector('[data-calc=people]').value") == "40")
        ws.eval(
            "['hours','people','share','rate','budget'].forEach(function(n){"
            "var e=document.querySelector('[data-calc=\"'+n+'\"]');"
            "if(!e)return;e.value={hours:10,people:3,share:40,rate:2000,budget:4000}[n];"
            "e.dispatchEvent(new Event('input',{bubbles:true}));});"
        )
        time.sleep(0.25)
        saved_text = ws.eval("document.querySelector('[data-calc-output=\"saved\"]').textContent")
        check("calculator: recalculates", "103" in (saved_text or ""), str(saved_text))
        check(
            "calculator: verdict",
            "окупаются" in (ws.eval("document.querySelector('[data-calc-output=\"verdict\"]').textContent") or ""),
        )
        check("calculator: no js errors", ws.eval("window.__errors.length") == 0, str(ws.eval("window.__errors")))
        shot(ws, "calculator-light", full=True)

        # Glossary search
        navigate(ws, BASE_URL + "/glossary.html")
        check("glossary: terms", ws.eval("document.querySelectorAll('[data-glossary-term]').length") == 24)
        ws.eval(
            "var i=document.querySelector('[data-glossary-search]');i.value='RAG';i.dispatchEvent(new Event('input',{bubbles:true}));"
        )
        time.sleep(0.3)
        visible_terms = ws.eval("document.querySelectorAll('[data-glossary-term]:not([hidden])').length")
        check("glossary: search", isinstance(visible_terms, int) and 0 < visible_terms < 24, str(visible_terms))
        check(
            "glossary: search match",
            "rag" in (ws.eval("document.querySelector('[data-glossary-term]:not([hidden])').getAttribute('data-search')") or "").lower(),
        )
        ws.eval(
            "var i=document.querySelector('[data-glossary-search]');i.value='zzzzzz';i.dispatchEvent(new Event('input',{bubbles:true}));"
        )
        time.sleep(0.3)
        check("glossary: empty state", ws.eval("!document.querySelector('[data-glossary-empty]').hidden"))
        check("glossary: terms hidden", ws.eval("document.querySelector('[data-glossary-list]').hidden") is True)
        check("glossary: no js errors", ws.eval("window.__errors.length") == 0, str(ws.eval("window.__errors")))
        shot(ws, "glossary-light", full=True)

        # Free tools page
        navigate(ws, BASE_URL + "/free.html")
        check("free: table rows", ws.eval("document.querySelectorAll('.free-table tbody tr').length") == sum(bool(tool.get("freePlan")) for tool in TOOLS))
        check("free: table caption", ws.eval("document.querySelectorAll('.free-table caption').length") == 1)
        check("free: column scope", ws.eval("document.querySelectorAll('.free-table thead th[scope=\"col\"]').length") == 5)
        check("free: top cards", ws.eval("document.querySelectorAll('.tools-grid .tool-card').length") == 6)
        check("free: no js errors", ws.eval("window.__errors.length") == 0, str(ws.eval("window.__errors")))
        shot(ws, "free-light", full=True)

        # Implementation lead form
        navigate(ws, BASE_URL + "/implementation.html")
        check("implementation: packages", ws.eval("document.querySelectorAll('.impl-package').length") == 3)
        check("implementation: faq", ws.eval("document.querySelectorAll('.faq-item').length") == 4)
        ws.eval("document.querySelector('[data-lead-form] button[type=\"submit\"]').click()")
        time.sleep(0.3)
        check(
            "implementation: form validation",
            "Укажите имя" in (ws.eval("document.querySelector('[data-toast]').textContent") or ""),
        )
        check("implementation: no js errors", ws.eval("window.__errors.length") == 0, str(ws.eval("window.__errors")))
        shot(ws, "implementation-light", full=True)

        # Media kit and changelog
        navigate(ws, BASE_URL + "/mediakit.html")
        check("mediakit: formats", ws.eval("document.querySelectorAll('.mediakit-format').length") == 3)
        check("mediakit: no js errors", ws.eval("window.__errors.length") == 0, str(ws.eval("window.__errors")))
        shot(ws, "mediakit-light", full=True)
        navigate(ws, BASE_URL + "/changelog.html")
        check("changelog: entries", ws.eval("document.querySelectorAll('.changelog-entry').length") == CHANGELOG_COUNT)
        check("changelog: no js errors", ws.eval("window.__errors.length") == 0, str(ws.eval("window.__errors")))
        shot(ws, "changelog-light", full=True)

        # 404 page
        navigate(ws, BASE_URL + "/404.html")
        check("404: popular cards", ws.eval("document.querySelectorAll('.not-found-popular .tool-card').length") == 3)
        check(
            "404: noindex",
            "noindex" in (ws.eval("document.querySelector('meta[name=\"robots\"]').getAttribute('content')") or ""),
        )
        check("404: search action", ws.eval("document.querySelector('.not-found-actions [data-search-open]') !== null"))
        check("404: no js errors", ws.eval("window.__errors.length") == 0, str(ws.eval("window.__errors")))
        shot(ws, "404-light", full=True)

        # Alternatives index and detail
        navigate(ws, BASE_URL + "/alternatives/index.html")
        check("alternatives: groups", ws.eval("document.querySelectorAll('.alt-index-group').length") == 8)
        check("alternatives: links", ws.eval("document.querySelectorAll('.alt-index-link').length") == len(TOOLS))
        check("alternatives: no js errors", ws.eval("window.__errors.length") == 0, str(ws.eval("window.__errors")))
        shot(ws, "alternatives-light", full=True)
        navigate(ws, BASE_URL + "/alternatives/chatgpt.html")
        check("alternative detail: cards", ws.eval("document.querySelectorAll('.alt-card').length") == 3)
        check("alternative detail: table rows", ws.eval("document.querySelectorAll('.alt-table tbody tr').length") == 7)
        check("alternative detail: table caption", ws.eval("document.querySelectorAll('.alt-table caption').length") == 1)
        check("alternative detail: row scope", ws.eval("document.querySelectorAll('.alt-table tbody th[scope=\"row\"]').length") == 7)
        check("alternative detail: faq", ws.eval("document.querySelectorAll('.faq-item').length") == 3)
        check(
            "alternative detail: compare link",
            ws.eval("document.querySelector('a[href*=\"compare.html?tools=chatgpt\"]') !== null"),
        )
        check("alternative detail: no js errors", ws.eval("window.__errors.length") == 0, str(ws.eval("window.__errors")))
        shot(ws, "alternative-light", full=True)

        # Comparisons index and detail
        navigate(ws, BASE_URL + "/comparisons/index.html")
        check("comparisons: cards", ws.eval("document.querySelectorAll('.vs-index-card').length") == len(COMPARISONS))
        check("comparisons: no js errors", ws.eval("window.__errors.length") == 0, str(ws.eval("window.__errors")))
        shot(ws, "comparisons-light", full=True)
        navigate(ws, BASE_URL + "/comparisons/chatgpt-vs-claude.html")
        check("comparison detail: sides", ws.eval("document.querySelectorAll('.vs-answer-side').length") == 2)
        check("comparison detail: table rows", ws.eval("document.querySelectorAll('.vs-table tbody tr').length") == 9)
        check("comparison detail: pros/cons", ws.eval("document.querySelectorAll('.vs-deep-col').length") == 2)
        check("comparison detail: table caption", ws.eval("document.querySelectorAll('.vs-table caption').length") == 1)
        check("comparison detail: row scope", ws.eval("document.querySelectorAll('.vs-table tbody th[scope=\"row\"]').length") == 9)
        check("comparison detail: trust panel", ws.eval("document.querySelector('.trust-panel') !== null"))
        check("comparison detail: faq", ws.eval("document.querySelectorAll('.faq-item').length") == 4)
        check("comparison detail: no js errors", ws.eval("window.__errors.length") == 0, str(ws.eval("window.__errors")))
        shot(ws, "comparison-light", full=True)

        # Stacks index and detail
        navigate(ws, BASE_URL + "/stacks/index.html")
        check("stacks: cards", ws.eval("document.querySelectorAll('.stack-card').length") == 8)
        check("stacks: no js errors", ws.eval("window.__errors.length") == 0, str(ws.eval("window.__errors")))
        shot(ws, "stacks-light", full=True)
        navigate(ws, BASE_URL + "/stacks/freelancer.html")
        check("stack detail: tools", ws.eval("document.querySelectorAll('.stack-tool').length") == 6)
        check("stack detail: steps", ws.eval("document.querySelectorAll('.stack-step').length") == 4)
        check("stack detail: metrics", ws.eval("document.querySelectorAll('.stack-metrics > div').length") == 3)
        check("stack detail: trust panel", ws.eval("document.querySelector('.trust-panel') !== null"))
        check(
            "stack detail: og image",
            (ws.eval("(document.querySelector('meta[property=\"og:image\"]') || {}).content") or "").endswith("/assets/og/stacks/freelancer.png"),
        )
        check("stack detail: no js errors", ws.eval("window.__errors.length") == 0, str(ws.eval("window.__errors")))
        shot(ws, "stack-light", full=True)

        # Newsletter archive and issue
        navigate(ws, BASE_URL + "/newsletter/index.html")
        check("newsletter: issues", ws.eval("document.querySelectorAll('.issue-card').length") == 3)
        check("newsletter: form", ws.eval("document.querySelector('.newsletter-page-form .newsletter-form') !== null"))
        check("newsletter: no js errors", ws.eval("window.__errors.length") == 0, str(ws.eval("window.__errors")))
        shot(ws, "newsletter-light", full=True)
        navigate(ws, BASE_URL + "/newsletter/vypusk-03.html")
        check("issue: sections", ws.eval("document.querySelectorAll('.issue-section').length") == 2)
        check("issue: picks", ws.eval("document.querySelectorAll('.issue-pick').length") == 3)
        check("issue: guide", ws.eval("document.querySelector('.issue-guide') !== null"))
        check("issue: no js errors", ws.eval("window.__errors.length") == 0, str(ws.eval("window.__errors")))
        shot(ws, "issue-light", full=True)

        # Search dialog
        navigate(ws, BASE_URL + "/")
        ws.eval("document.querySelector('[data-search-open]').click()")
        time.sleep(0.3)
        check("search: opens", ws.eval("!document.querySelector('[data-search-dialog]').hidden"))
        ws.eval(
            "var i=document.querySelector('[data-search-input]');i.value='claude';i.dispatchEvent(new Event('input',{bubbles:true}));"
        )
        time.sleep(0.3)
        check("search: finds", ws.eval("document.querySelectorAll('.search-result').length") >= 1)
        check("search: name", "Claude" in (ws.eval("document.querySelector('.search-result').textContent") or ""))
        check("search: loads index when opened", ws.eval("Boolean(window.STACKLIGHT_SEARCH)") is True)
        ws.eval(
            "var i=document.querySelector('[data-search-input]');i.value='готовые сравнения';i.dispatchEvent(new Event('input',{bubbles:true}));"
        )
        time.sleep(0.3)
        check("search: current comparison count", str(len(COMPARISONS)) in ws.eval("document.querySelector('[data-search-results]').textContent"))
        ws.eval(
            "var i=document.querySelector('[data-search-input]');i.value='фрилансер';i.dispatchEvent(new Event('input',{bubbles:true}));"
        )
        time.sleep(0.3)
        check(
            "search: finds stack",
            "фрилансер" in (ws.eval("document.querySelector('[data-search-results]').textContent") or "").lower(),
        )
        shot(ws, "search-light", full=False)
        ws.eval("document.querySelector('[data-search-close]').click()")

        # Mobile layout and overflow
        ws.cmd("Emulation.setEmulatedMedia", {"features": [{"name": "prefers-color-scheme", "value": "light"}]})
        ws.cmd("Emulation.setDeviceMetricsOverride", {"width": 390, "height": 844, "deviceScaleFactor": 1, "mobile": True})
        navigate(ws, BASE_URL + "/")
        check(
            "mobile: no horizontal overflow",
            ws.eval("document.documentElement.scrollWidth <= (window.visualViewport ? window.visualViewport.width : window.innerWidth) + 1"),
            str(ws.eval("[document.documentElement.scrollWidth, window.visualViewport.width, window.innerWidth]")),
        )
        check("mobile: menu button visible", ws.eval("getComputedStyle(document.querySelector('[data-menu-toggle]')).display") != "none")
        ws.eval("document.querySelector('[data-menu-toggle]').click()")
        time.sleep(0.2)
        check("mobile: menu opens", ws.eval("!document.querySelector('[data-mobile-menu]').hidden"))
        shot(ws, "home-mobile", width=390, height=844, full=False)
        ws.eval("document.dispatchEvent(new KeyboardEvent('keydown', {key: 'Escape', bubbles: true}))")
        time.sleep(0.2)
        check("mobile: escape closes menu", ws.eval("document.querySelector('[data-mobile-menu]').hidden") is True)
        check(
            "mobile: escape returns focus",
            ws.eval("document.activeElement === document.querySelector('[data-menu-toggle]')") is True,
        )
        check(
            "mobile: aria-expanded reset",
            ws.eval("document.querySelector('[data-menu-toggle]').getAttribute('aria-expanded')") == "false",
        )
        shot(ws, "home-mobile-closed", width=390, height=844, full=False)
        navigate(ws, BASE_URL + "/tools/index.html")
        check(
            "mobile: catalog no horizontal overflow",
            ws.eval("document.documentElement.scrollWidth <= (window.visualViewport ? window.visualViewport.width : window.innerWidth) + 1"),
            str(ws.eval("[document.documentElement.scrollWidth, window.visualViewport.width, window.innerWidth]")),
        )
        shot(ws, "catalog-mobile", width=390, height=844, full=False)
        navigate(ws, BASE_URL + "/guides/chatgpt-ili-claude.html")
        check(
            "mobile: article no horizontal overflow",
            ws.eval("document.documentElement.scrollWidth <= (window.visualViewport ? window.visualViewport.width : window.innerWidth) + 1"),
            str(ws.eval("[document.documentElement.scrollWidth, window.visualViewport.width, window.innerWidth]")),
        )
        shot(ws, "article-mobile", width=390, height=844, full=False)

        for page in ("quiz", "calculator", "glossary", "free", "implementation", "mediakit", "changelog", "404"):
            navigate(ws, f"{BASE_URL}/{page}.html")
            check(
                f"mobile: {page} no horizontal overflow",
                ws.eval("document.documentElement.scrollWidth <= (window.visualViewport ? window.visualViewport.width : window.innerWidth) + 1"),
                str(ws.eval("[document.documentElement.scrollWidth, window.visualViewport.width, window.innerWidth]")),
            )
            check(f"mobile: {page} no js errors", ws.eval("window.__errors.length") == 0, str(ws.eval("window.__errors")))
            if page in ("quiz", "calculator", "glossary", "implementation"):
                shot(ws, f"{page}-mobile", width=390, height=844, full=False)

        for path in (
            "alternatives/index.html",
            "alternatives/chatgpt.html",
            "comparisons/index.html",
            "comparisons/chatgpt-vs-claude.html",
            "stacks/index.html",
            "stacks/freelancer.html",
            "newsletter/index.html",
            "newsletter/vypusk-03.html",
        ):
            navigate(ws, f"{BASE_URL}/{path}")
            check(
                f"mobile: {path} no horizontal overflow",
                ws.eval("document.documentElement.scrollWidth <= (window.visualViewport ? window.visualViewport.width : window.innerWidth) + 1"),
                str(ws.eval("[document.documentElement.scrollWidth, window.visualViewport.width, window.innerWidth]")),
            )
            check(f"mobile: {path} no js errors", ws.eval("window.__errors.length") == 0, str(ws.eval("window.__errors")))
            shot(ws, "mobile-" + path.replace("/", "-").replace(".html", ""), width=390, height=844, full=False)

        # Mobile section captures for visual QA
        ws.cmd("Emulation.setDeviceMetricsOverride", {"width": 390, "height": 844, "deviceScaleFactor": 1, "mobile": True})
        navigate(ws, BASE_URL + "/alternatives/chatgpt.html")
        shot_section(ws, "mobile-alt-cards", ".alt-cards")
        shot_section(ws, "mobile-alt-table", ".alt-table-wrap")
        navigate(ws, BASE_URL + "/comparisons/chatgpt-vs-claude.html")
        shot_section(ws, "mobile-vs-answer", ".vs-answer")
        shot_section(ws, "mobile-vs-table", ".vs-table-scroll")
        navigate(ws, BASE_URL + "/stacks/freelancer.html")
        shot_section(ws, "mobile-stack-tools", ".stack-tools")
        shot_section(ws, "mobile-stack-metrics", ".stack-metrics")
        navigate(ws, BASE_URL + "/newsletter/vypusk-03.html")
        shot_section(ws, "mobile-issue-layout", ".issue-layout")

        # Wide screenshots
        ws.cmd("Emulation.setDeviceMetricsOverride", {"width": 1440, "height": 900, "deviceScaleFactor": 1, "mobile": False})
        navigate(ws, BASE_URL + "/guides/luchshie-ai-instrumenty-dlya-malogo-biznesa.html")
        check("article: no js errors", ws.eval("window.__errors.length") == 0, str(ws.eval("window.__errors")))
        check("article: trust panel", ws.eval("document.querySelector('.trust-panel') !== null"))
        check(
            "article: og image",
            (ws.eval("(document.querySelector('meta[property=\"og:image\"]') || {}).content") or "").endswith(
                "/assets/og/guides/luchshie-ai-instrumenty-dlya-malogo-biznesa.png"
            ),
        )
        shot(ws, "article-light", full=True)

        print("SHOTS:", SHOTS)
        failed = 0
        for ok, name, extra in results:
            print(("PASS " if ok else "FAIL ") + name + ("" if ok or not extra else " :: " + extra))
            if not ok:
                failed += 1
        print(f"\n{len(results) - failed}/{len(results)} checks passed")
        if failed:
            raise SystemExit(1)
    finally:
        proc.terminate()
        proc.wait(timeout=10)
        shutil.rmtree(profile, ignore_errors=True)


if __name__ == "__main__":
    main()
