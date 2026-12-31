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

    def go(path, using=None, **settings):
        context = (using or browser).new_context(base_url=base_url, **settings)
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


# ---- What scanners miss ----

SIZES = {"desktop": (1280, 800), "ipad": (820, 1180), "iphone": (390, 844), "small phone": (320, 568)}
sizes = pytest.mark.parametrize("size", SIZES)
every_page = pytest.mark.parametrize("path", PAGES)


def view(size):
    return {"viewport": dict(zip(("width", "height"), SIZES[size])), "has_touch": size != "desktop"}


# Text that runs off the screen, is cut off, overlaps other text, or has a word broken in the middle
TEXT_PROBLEMS = r"""() => {
  const out = [], W = document.documentElement.clientWidth, boxes = [];
  if (document.documentElement.scrollWidth > innerWidth) out.push('page scrolls sideways');
  const walk = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  for (let n; n = walk.nextNode();) {
    const e = n.parentElement;
    if (!n.data.trim() || !e.checkVisibility() || e.closest('script, style, .sr, .skip')) continue;
    let tiny = false; for (let p = e; p !== document.body; p = p.parentElement) if (getComputedStyle(p).clipPath !== 'none') tiny = true;
    if (tiny) continue; // only for screen readers
    const all = document.createRange(); all.selectNodeContents(n);
    for (const b of all.getClientRects()) {
      if (b.right > W + 1 || b.left < -1) out.push('runs off the screen: ' + n.data.trim().slice(0, 40));
      for (let p = e; p !== document.body; p = p.parentElement) {
        if (getComputedStyle(p).overflowY !== 'visible' && b.bottom > p.getBoundingClientRect().bottom + 2) { out.push('cut off: ' + n.data.trim().slice(0, 40)); break; }
      }
      boxes.push([b, n.data.trim().slice(0, 30)]);
    }
    for (const m of n.data.matchAll(/[\p{L}\p{N}]+/gu)) {
      const word = document.createRange(); word.setStart(n, m.index); word.setEnd(n, m.index + m[0].length);
      if (new Set([...word.getClientRects()].map(b => Math.round(b.top))).size > 1) out.push('word is split over two lines: ' + m[0]);
    }
  }
  boxes.forEach(([a, x], i) => boxes.slice(i + 1).forEach(([b, y]) => {
    const w = Math.min(a.right, b.right) - Math.max(a.left, b.left), h = Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top);
    if (w > 3 && h > Math.min(a.height, b.height) * .5) out.push('text overlaps: ' + x + ' / ' + y);
  }));
  return [...new Set(out)];
}"""


@sizes
@every_page
def test_words_stay_whole(open_page, path, size):
    assert open_page(path, **view(size)).evaluate(TEXT_PROBLEMS) == []


@pytest.mark.parametrize("width", [1920, 1280, 1000, 820, 701])
@every_page
def test_room_for_scrollbars(open_page, special_browser, path, width):
    page = open_page(path, using=special_browser("visible scrollbars"), viewport={"width": width, "height": 600})
    assert page.evaluate(TEXT_PROBLEMS) == []


@sizes
@every_page
def test_text_can_be_twice_as_large(open_page, special_browser, path, size):
    """For people who choose large text in their browser settings."""
    page = open_page(path, using=special_browser("text twice as large"), **view(size))
    assert page.evaluate("parseFloat(getComputedStyle(document.querySelector('main p, main dd, main li')).fontSize)") >= 28
    assert page.evaluate(TEXT_PROBLEMS) == []
    button = page.locator(".menu-button")
    if button.is_visible():
        button.click()
        assert page.locator(".masthead li a").first.is_visible()
        page.locator(".masthead li a").last.scroll_into_view_if_needed()
        assert page.locator(".masthead li a").last.bounding_box()["y"] < SIZES[size][1], "the whole menu can be reached"


@sizes
@every_page
def test_letters_and_lines_can_be_spread_out(open_page, path, size):
    page = open_page(path, **view(size))
    page.add_style_tag(content="* { line-height: 1.5 !important; letter-spacing: .12em !important; word-spacing: .16em !important } p { margin-bottom: 2em !important }")
    assert page.evaluate(TEXT_PROBLEMS) == []


FOCUS = """() => new Promise(done => requestAnimationFrame(() => requestAnimationFrame(() => {
  const e = document.activeElement; if (e === document.body) return done(null);
  window._ids ||= new Map(); if (!_ids.has(e)) _ids.set(e, _ids.size);
  const s = getComputedStyle(e);
  const spots = [...e.getClientRects()].flatMap(b => [.2, .5, .8].flatMap(x => [.3, .5, .7].map(y => [b.left + b.width * x, b.top + b.height * y])));
  const clear = spots.filter(([x, y]) => { const t = document.elementFromPoint(x, y); return t && (e.contains(t) || t.contains(e) && !t.matches('body, html')); });
  done({ id: _ids.get(e), name: (e.getAttribute('aria-label') || e.title || e.textContent).trim().slice(0, 40),
         ring: s.outlineStyle !== 'none' && parseFloat(s.outlineWidth) >= 1, clear: clear.length / spots.length });
})))"""


@pytest.mark.parametrize("key", ["Tab", "Shift+Tab"])
@pytest.mark.parametrize("menu", ["closed", "open"])
@pytest.mark.parametrize("size", ["desktop", "ipad", "iphone"])
@every_page
def test_keyboard_reaches_everything_and_shows_where_it_is(open_page, path, size, menu, key):
    if menu == "open" and size != "iphone":
        pytest.skip("only phones have a menu button")
    page = open_page(path, **view(size))
    if menu == "open":
        page.focus(".menu-button")
        page.keyboard.press("Enter")
        assert page.locator(".masthead ul").is_visible()
    expected = page.evaluate("""[...document.querySelectorAll('a[href], button, summary')].filter(e => {
      const s = getComputedStyle(e); return e.checkVisibility() && s.visibility !== 'hidden'; }).length""")
    if menu == "open":
        expected -= page.locator(".masthead li a").count()  # the menu closes when you move on
    seen, problems = set(), []
    for _ in range(expected + 25):
        page.keyboard.press(key)
        spot = page.evaluate(FOCUS)
        if spot is None or spot["id"] in seen and len(seen) >= expected:
            break
        seen.add(spot["id"])
        if not spot["ring"]:
            problems.append(f"no focus ring: {spot['name']}")
        if spot["clear"] < 0.5:
            problems.append(f"behind something else: {spot['name']} ({spot['clear']:.0%})")
    assert not problems
    if menu == "closed":
        assert len(seen) >= expected, "the keyboard skips something"


def test_menu_closes_when_the_keyboard_moves_on(open_page):
    page = open_page("/", **view("iphone"))
    page.focus(".menu-button")
    page.keyboard.press("Enter")
    for _ in range(page.locator(".masthead li a").count()):
        page.keyboard.press("Tab")
        assert page.locator(".masthead ul").is_visible()
    page.keyboard.press("Tab")
    assert not page.locator(".masthead ul").is_visible()


@pytest.mark.parametrize("size", ["desktop", "iphone"])
@every_page
def test_skip_link(open_page, path, size):
    page = open_page(path, **view(size))
    page.keyboard.press("Tab")
    link = page.locator(":focus")
    assert link.inner_text() == "Skip to content" and link.bounding_box()["y"] >= 0
    page.keyboard.press("Enter")
    page.wait_for_function("document.activeElement.tagName === 'MAIN'")
    top = page.locator("main h1, main h2").first.bounding_box()["y"]
    bar = page.locator(".masthead").bounding_box()
    assert top >= 0 and (size == "desktop" or top >= bar["y"] + bar["height"] - 1), "the heading is not under the top bar"


@every_page
def test_page_structure(open_page, path):
    page = open_page(path)
    assert page.get_attribute("html", "lang") == "en"
    assert page.locator("h1").count() == 1 and page.locator("main").count() == 1
    levels = page.evaluate("[...document.querySelectorAll('h1,h2,h3,h4')].map(h => +h.tagName[1])")
    assert all(b - a <= 1 for a, b in zip(levels, levels[1:])), f"heading levels jump: {levels}"
    assert page.evaluate("[...document.querySelectorAll('[id]')].map(e => e.id).length === new Set([...document.querySelectorAll('[id]')].map(e => e.id)).size")
    zoom = page.get_attribute("meta[name=viewport]", "content")
    assert "user-scalable" not in zoom and "maximum-scale" not in zoom, "people can zoom in"
    same = page.evaluate("""() => { const by = {};
      for (const a of document.querySelectorAll('main a[href]')) { const name = (a.getAttribute('aria-label') || a.textContent).trim().toLowerCase(); (by[name] ||= new Set()).add(a.href); }
      return Object.entries(by).filter(([, to]) => to.size > 1).map(([name]) => name); }""")
    assert not same, f"links with one name go to different places: {same}"


def test_high_contrast_mode(open_page):
    for size in ("desktop", "iphone"):
        page = open_page("/news/", forced_colors="active", **view(size))
        if size == "iphone":
            page.click(".menu-button")
        line = page.locator(".masthead li a[aria-current]").evaluate("e => getComputedStyle(e).borderBottomStyle")
        assert line == "solid"
        page.focus(".masthead li a >> nth=2")
        page.keyboard.press("Tab")
        assert page.evaluate(FOCUS)["ring"]


@every_page
def test_printing(open_page, path):
    page = open_page(path, **view("desktop"))
    page.emulate_media(media="print")
    assert page.locator("main").is_visible()
    assert not page.locator(".menu-button, .pause, .masthead ul").filter(visible=True).count()


@pytest.mark.parametrize("width", [1280, 390])
@pytest.mark.parametrize("theme", ["light", "dark"])
@pytest.mark.parametrize("course", ["advanced-machine-learning", "introduction-to-agentic-ai"])
def test_upload_view_is_accessible_too(open_page, theme, width, course):
    page = open_page(f"/courses/spring-2027/{course}/#upload", color_scheme=theme, viewport={"width": width, "height": 800})
    assert page.locator(".upload").first.is_visible()
    result = Axe().run(page, options=OPTIONS)
    assert not result.violations_count, result.generate_report()
    assert page.evaluate(TEXT_PROBLEMS) == []
