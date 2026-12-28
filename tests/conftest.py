"""Shared setup: serves the built site and opens browsers.

Environment variables:
  SITE_DIR   folder with the built site (default: _site)
  BROWSER    chromium or webkit, the engine Safari uses (default: chromium)
"""
import functools
import http.server
import os
import threading
from pathlib import Path

import pytest
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
SITE = Path(os.environ.get("SITE_DIR", ROOT / "_site")).resolve()


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


@pytest.fixture(scope="session")
def base_url():
    assert (SITE / "index.html").exists(), f"No built site in {SITE}. Run: jekyll build"
    handler = functools.partial(QuietHandler, directory=str(SITE))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_port}"
    server.shutdown()


@pytest.fixture(scope="session")
def browser():
    with sync_playwright() as p:
        b = getattr(p, os.environ.get("BROWSER", "chromium")).launch()
        yield b
        b.close()


@pytest.fixture(scope="session")
def contexts(browser):
    """One browser context per screen size and theme, reused between tests."""
    cache = {}

    def get(screen, theme):
        key = (screen.name, theme)
        if key not in cache:
            cache[key] = browser.new_context(
                viewport={"width": screen.width, "height": screen.height},
                has_touch=screen.touch,
                color_scheme=theme,
            )
        return cache[key]

    yield get
    for context in cache.values():
        context.close()


@pytest.fixture(scope="session")
def special_browser(browser):
    """Browsers set up the way some visitors have them. Only Chromium can be started like this."""
    if browser.browser_type.name != "chromium":
        pytest.skip("needs Chromium")
    options = {"text twice as large": {"args": ["--blink-settings=defaultFontSize=32"]},
               "visible scrollbars": {"ignore_default_args": ["--hide-scrollbars"]}}  # as on Windows
    running = {}

    def get(kind):
        if kind not in running:
            running[kind] = browser.browser_type.launch(**options[kind])
        return running[kind]

    yield get
    for b in running.values():
        b.close()
