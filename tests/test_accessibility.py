"""Accessibility: WCAG 2.2 AA rules plus AAA contrast, and nothing that depends on seeing color or motion."""
import re

import pytest
from axe_playwright_python.sync_playwright import Axe

from conftest import SITE

OPTIONS = {"runOnly": ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa", "best-practice"],
           "rules": {"color-contrast-enhanced": {"enabled": True}}}
PAGES = sorted("/" if f.parent == SITE else f"/{f.parent.relative_to(SITE).as_posix()}/" for f in SITE.rglob("index.html")) + ["/404.html"]


@pytest.fixture
def open_page(browser, base_url):
    contexts = []

    def go(path, **settings):
        context = browser.new_context(base_url=base_url, **settings)
        contexts.append(context)
        page = context.new_page()
        page.goto(path)
        return page

    yield go
    for context in contexts:
        context.close()


@pytest.mark.parametrize("width", [1280, 390])
@pytest.mark.parametrize("theme", ["light", "dark"])
@pytest.mark.parametrize("path", PAGES)
def test_no_accessibility_problems(open_page, path, theme, width):
    page = open_page(path, color_scheme=theme, viewport={"width": width, "height": 800})
    found = [Axe().run(page, options=OPTIONS)]
    if width < 700:
        page.click(".menu-button")
        found.append(Axe().run(page, options=OPTIONS))
    for result in found:
        assert not result.violations_count, result.generate_report()


@pytest.mark.parametrize("path", PAGES)
def test_links_do_not_rely_on_color(open_page, path):
    plain = open_page(path).evaluate("""() => [...document.querySelectorAll('main a, footer a, .profile .lab a')]
      .filter(a => !getComputedStyle(a).textDecorationLine.includes('underline')).map(a => a.textContent)""")
    assert not plain


def test_current_page_is_marked_without_color(open_page):
    wide = open_page("/news/", viewport={"width": 1280, "height": 800})
    assert wide.evaluate("getComputedStyle(document.querySelector('.masthead li a[aria-current]')).borderBottomWidth") == "2px"
    phone = open_page("/news/", viewport={"width": 390, "height": 800})
    phone.click(".menu-button")
    weight = "a => getComputedStyle(a).fontWeight"
    assert int(phone.locator(".masthead li a[aria-current]").evaluate(weight)) > int(phone.locator(".masthead li a:not([aria-current])").first.evaluate(weight))


@pytest.mark.parametrize("theme", ["light", "dark"])
@pytest.mark.parametrize("width", [1280, 390])
def test_animation_can_be_paused(open_page, width, theme):
    page = open_page("/", viewport={"width": width, "height": 800}, color_scheme=theme)
    picture = page.locator("figure img")
    picture.scroll_into_view_if_needed()

    def moves():
        page.wait_for_function("document.querySelector('figure img').complete")
        page.wait_for_timeout(400)
        first = picture.screenshot()
        page.wait_for_timeout(1500)
        return picture.screenshot() != first

    assert moves()
    page.get_by_role("button", name="Pause animation").click()
    assert not moves()
    page.get_by_role("button", name="Play animation").click()
    assert moves()


def test_no_motion_for_people_who_ask_for_less(open_page):
    page = open_page("/", reduced_motion="reduce")
    assert not page.locator(".pause").is_visible()
    picture = page.locator("figure img")
    picture.scroll_into_view_if_needed()
    page.wait_for_timeout(400)
    first = picture.screenshot()
    page.wait_for_timeout(1500)
    assert picture.screenshot() == first


def test_every_picture_is_described():
    for path in SITE.rglob("*.html"):
        for img in re.findall(r"<img[^>]*>", path.read_text(encoding="utf-8")):
            assert re.search(r'alt="[^"]{10,}"', img), f"{path}: {img}"
