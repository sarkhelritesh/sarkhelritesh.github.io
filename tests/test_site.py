"""Checks that don't depend on the screen: links, icons and the illustration's animation."""
import re
from urllib.parse import urlsplit

import pytest

from conftest import SITE

HTML = sorted(SITE.rglob("*.html"))
ILLUSTRATIONS = ["illustration", "illustration-dark", "illustration-phone", "illustration-phone-dark"]


@pytest.mark.parametrize("file", HTML, ids=lambda f: str(f.relative_to(SITE)))
def test_internal_links_and_files_exist(file):
    missing = []
    for url in re.findall(r'(?:href|srcset|src)="(/[^"]*)"', file.read_text(encoding="utf-8")):
        target = SITE / urlsplit(url).path.lstrip("/")
        if not (target / "index.html" if url.endswith("/") else target).is_file():
            missing.append(url)
    assert not missing


@pytest.mark.parametrize("icon", ["favicon.ico", "favicon-192.png", "assets/img/favicon.svg", "apple-touch-icon.png"])
def test_icons_are_linked(icon):
    assert (SITE / icon).is_file()
    assert f'href="/{icon}?v=' in (SITE / "index.html").read_text(encoding="utf-8")


VISIBLE_ROBOTS = """time => {
  document.getAnimations().forEach(a => { a.pause(); a.currentTime = time; });
  const pane = document.querySelector('#w rect').getBBox(), svg = document.documentElement;
  const at = x => new DOMPoint(x, 0).matrixTransform(svg.getScreenCTM()).x;
  const left = at(pane.x + 5), right = at(pane.x + pane.width - 5);
  return ['.water', '.stacker', '.cart'].filter(s => {
    const r = document.querySelector(s).getBoundingClientRect();
    return r.right > left && r.left < right; });
}"""


@pytest.mark.parametrize("name", ILLUSTRATIONS)
def test_one_robot_outside_at_a_time(browser, base_url, name):
    page = browser.new_page(viewport={"width": 960, "height": 460})
    page.goto(f"{base_url}/assets/img/{name}.svg")
    seen = set()
    for time in range(0, 30000, 250):
        robots = page.evaluate(VISIBLE_ROBOTS, time)
        assert len(robots) <= 1, f"{robots} at {time / 1000}s"
        seen.update(robots)
    assert seen == {".water", ".stacker", ".cart"}, "every robot should get its turn"
    page.close()


@pytest.mark.parametrize("name", ILLUSTRATIONS)
def test_animation_stops_for_reduced_motion(browser, base_url, name):
    context = browser.new_context(reduced_motion="reduce")
    page = context.new_page()
    page.goto(f"{base_url}/assets/img/{name}.svg")
    assert page.evaluate("document.getAnimations().length") == 0
    context.close()
