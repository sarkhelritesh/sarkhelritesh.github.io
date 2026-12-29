"""Every page, on every screen size, in light and dark themes."""
import re
from collections import namedtuple

import pytest

from conftest import SITE

Screen = namedtuple("Screen", "name width height touch")

SCREENS = [
    Screen("iphone-se", 320, 568, True),
    Screen("android", 360, 800, True),
    Screen("iphone", 390, 844, True),
    Screen("iphone-pro-max", 430, 932, True),
    Screen("ipad-split-view", 507, 1024, True),
    Screen("ipad-mini", 744, 1133, True),
    Screen("ipad", 768, 1024, True),
    Screen("ipad-air", 820, 1180, True),
    Screen("ipad-pro-11", 834, 1194, True),
    Screen("iphone-landscape", 844, 390, True),
    Screen("ipad-landscape", 1024, 768, True),
    Screen("ipad-air-landscape", 1180, 820, True),
    Screen("ipad-pro-13-landscape", 1366, 1024, True),
    Screen("laptop", 1280, 800, False),
    Screen("desktop", 1440, 900, False),
    Screen("full-hd", 1920, 1080, False),
    Screen("large-monitor", 2560, 1440, False),
]
THEMES = ["light", "dark"]
PHONE_MAX = 700  # matches the phone breakpoint in style.css

PAGES = sorted(
    "/" + str(f.parent.relative_to(SITE)).replace("\\", "/").strip(".") + "/"
    for f in SITE.rglob("index.html")
)
PAGES = [re.sub("/+", "/", p) for p in PAGES]
INNER = [p for p in PAGES if p != "/"]
HOME_SECTION = ["/", "/rufus/", "/alexa-plus/"]  # reached from the home page, not the menu

every_screen = pytest.mark.parametrize("screen", SCREENS, ids=lambda s: s.name)
every_theme = pytest.mark.parametrize("theme", THEMES)

CONTRAST = """selector => {
  const parse = c => c.match(/[\\d.]+/g).map(Number);
  const lum = c => { const [r, g, b] = parse(c).slice(0, 3).map(v => {
    v /= 255; return v <= .04045 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4; });
    return .2126 * r + .7152 * g + .0722 * b; };
  const bg = lum(getComputedStyle(document.body).backgroundColor);
  return [...document.querySelectorAll(selector)].filter(e => e.offsetParent).map(e => {
    const fg = lum(getComputedStyle(e).color);
    return { text: e.textContent.trim().slice(0, 40),
             ratio: (Math.max(fg, bg) + .05) / (Math.min(fg, bg) + .05) }; });
}"""


@pytest.fixture
def open_page(contexts, base_url):
    opened = []

    def go(screen, theme, path):
        page = contexts(screen, theme).new_page()
        opened.append(page)
        response = page.goto(base_url + path, wait_until="load")
        assert response.ok, f"{path} returned {response.status}"
        return page

    yield go
    for page in opened:
        page.close()


def test_site_has_pages():
    assert "/" in PAGES and len(PAGES) >= 8, PAGES


@every_theme
@every_screen
def test_nothing_overflows_sideways(open_page, screen, theme):
    for path in PAGES:
        page = open_page(screen, theme, path)
        wide = page.evaluate("""() => [...document.querySelectorAll('body *')]
          .filter(e => !e.closest('svg') && !e.matches('.skip, .sr'))
          .filter(e => { const r = e.getBoundingClientRect();
                         return r.width && (r.right > innerWidth + 1 || r.left < -1); })
          .map(e => e.tagName + '.' + e.className)""")
        assert not wide, f"{path}: {wide[:5]}"
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), path


@every_theme
@every_screen
def test_text_is_readable(open_page, screen, theme):
    """WCAG AA asks for a contrast of at least 4.5 to 1, and phones need 14px or larger.
    Only the captions under the contact icons may be smaller."""
    for path in PAGES:
        page = open_page(screen, theme, path)
        low = [t for t in page.evaluate(CONTRAST, "h1,h2,p,li,dt,dd,a,strong,em,figcaption,summary,.muted,footer .wrap")
               if t["ratio"] < 4.5]
        assert not low, f"{path}: {low[:5]}"
        sizes = page.evaluate("""() => [...document.querySelectorAll('p,li,a,dt,dd,figcaption')]
          .filter(e => e.offsetParent && !e.matches('.profile li a')).map(e => parseFloat(getComputedStyle(e).fontSize))""")
        assert min(sizes) >= 14, f"{path}: smallest text is {min(sizes)}px"


@every_theme
@every_screen
def test_background_follows_theme(open_page, screen, theme):
    for path in PAGES:
        rgb = open_page(screen, theme, path).evaluate(
            "getComputedStyle(document.body).backgroundColor.match(/\\d+/g).slice(0, 3).map(Number)")
        assert (min(rgb) > 230) if theme == "light" else (max(rgb) < 50), f"{path}: background {rgb}"


@every_theme
@every_screen
def test_menu(open_page, screen, theme):
    """The menu is complete and marks the current page. It sits on one line beside the name,
    or behind a menu button on phones, where it lists one link per row."""
    for path in PAGES:
        page = open_page(screen, theme, path)
        links = page.locator(".masthead li a")
        assert links.count() == len([p for p in INNER if p.count("/") == 2 and p not in HOME_SECTION]), path
        button, menu = page.locator(".menu-button"), page.locator(".masthead ul")
        if screen.width <= PHONE_MAX:
            assert page.locator(".masthead").bounding_box()["height"] <= 64, f"{path}: the bar is too tall"
            assert not menu.is_visible(), f"{path}: the menu should start closed"
            button.click()
            assert menu.is_visible() and button.get_attribute("aria-expanded") == "true"
        else:
            assert not button.is_visible(), path
        tops = page.evaluate("[...new Set([...document.querySelectorAll('.masthead li')].map(e => Math.round(e.getBoundingClientRect().top)))]")
        assert len(tops) == (links.count() if screen.width <= PHONE_MAX else 1), f"{path}: menu takes {len(tops)} lines"
        if screen.width > PHONE_MAX:
            name, menu = (page.locator(s).bounding_box() for s in (".site-name", ".masthead ul"))
            assert menu["y"] < name["y"] + name["height"], f"{path}: the menu dropped below the name"
        current = page.locator(".masthead li a[aria-current]")
        if path in HOME_SECTION:
            assert page.locator(".site-name[aria-current]").count() == 1 and current.count() == 0, path
        else:
            assert current.count() == 1, path
            assert path.startswith(current.get_attribute("href")), path
        assert page.locator(".site-name .home-icon").is_visible()


@every_theme
@pytest.mark.parametrize("screen", [s for s in SCREENS if s.touch], ids=lambda s: s.name)
def test_links_are_easy_to_tap(open_page, screen, theme):
    for path in PAGES:
        page = open_page(screen, theme, path)
        if screen.width <= PHONE_MAX:
            page.locator(".menu-button").click()
        small = page.evaluate(
            """() => [...document.querySelectorAll('.masthead li a, .menu-button, .pause, .profile a, .more a')]
              .filter(e => e.offsetParent && e.getBoundingClientRect().height < 40)
              .map(e => e.textContent.trim() + ' ' + e.getBoundingClientRect().height)""")
        assert not small, f"{path}: {small}"


@every_theme
@every_screen
def test_profile_position(open_page, screen, theme):
    """Phones: the home page leads with the profile, inner pages with their content.
    Larger screens: the profile is always a column on the left."""
    for path in PAGES:
        page = open_page(screen, theme, path)
        profile = page.locator(".profile").bounding_box()
        main = page.locator("main").bounding_box()
        if screen.height <= 500:
            last = page.locator(".profile li a").last.bounding_box()
            assert last["y"] + last["height"] <= screen.height, f"{path}: contact links are cut off in landscape"
        if screen.width > PHONE_MAX:
            assert profile["x"] + profile["width"] <= main["x"], path
        elif path == "/":
            assert profile["y"] < main["y"] <= 360, f"{path}: content starts {main['y']}px down"
        else:
            assert main["y"] + main["height"] <= profile["y"], path
            assert main["y"] < 120, f"{path}: content starts {main['y']}px down"


@every_theme
@pytest.mark.parametrize("screen", [s for s in SCREENS if s.width <= PHONE_MAX], ids=lambda s: s.name)
def test_contact_icons_form_one_even_row(open_page, screen, theme):
    for path in PAGES:
        boxes = open_page(screen, theme, path).evaluate(
            """() => [...document.querySelectorAll('.profile li a')].map(a => {
                 const icon = a.querySelector('.icon').getBoundingClientRect(), text = a.querySelector('span').getBoundingClientRect();
                 return { x: icon.x + icon.width / 2, y: Math.round(icon.y), left: text.left, right: text.right, below: text.top >= icon.bottom }; })""")
        assert len(boxes) == 5 and len({b["y"] for b in boxes}) == 1, f"{path}: icons are not on one row"
        gaps = [b["x"] - a["x"] for a, b in zip(boxes, boxes[1:])]
        assert max(gaps) - min(gaps) < 2, f"{path}: uneven spacing {gaps}"
        assert all(b["below"] for b in boxes), path
        assert all(a["right"] + 3 < b["left"] for a, b in zip(boxes, boxes[1:])), f"{path}: labels touch"


@every_theme
@pytest.mark.parametrize("screen", [s for s in SCREENS if s.width > PHONE_MAX], ids=lambda s: s.name)
def test_side_panel_is_compact(open_page, screen, theme):
    """Four contact icons on one row, each named on hover, and nothing spilling out of the panel."""
    page = open_page(screen, theme, "/")
    icons = page.locator(".profile li:not(.lab) a").evaluate_all(
        "els => els.map(e => ({ y: Math.round(e.getBoundingClientRect().y), name: e.title }))")
    assert [i["name"] for i in icons] == ["Email", "Google Scholar", "LinkedIn", "GitHub"]
    assert len({i["y"] for i in icons}) == 1, icons
    assert page.evaluate("(p => p.scrollWidth <= p.clientWidth)(document.querySelector('.profile'))")


@every_theme
@every_screen
def test_images(open_page, screen, theme):
    """The photo is sharp, and the illustration matches the screen and theme."""
    page = open_page(screen, theme, "/")
    page.wait_for_function("[...document.images].every(i => i.complete)")
    photo = page.evaluate("""async () => { const shown = document.querySelector('.profile img'), file = new Image();
      file.src = shown.currentSrc; await file.decode(); // the real size of the copy that the browser picked
      return { file: file.naturalWidth, w: shown.width, h: shown.height, needed: shown.width * devicePixelRatio }; }""")
    assert photo["w"] == photo["h"] and photo["file"] >= photo["needed"], photo
    figure = page.evaluate("(({currentSrc: s, naturalWidth: n, width: w, height: h}) => ({s, n, w, h}))(document.querySelector('figure img'))")
    expected = "illustration" + ("-phone" if screen.width <= PHONE_MAX else "") + ("-dark" if theme == "dark" else "") + ".svg"
    assert figure["s"].endswith("/" + expected), figure
    assert figure["n"] > 0, f"{expected} does not load"
    shape = 530 / 404 if screen.width <= PHONE_MAX else 960 / 460
    assert abs(figure["w"] / figure["h"] - shape) < 0.03, f"stretched: {figure}"
