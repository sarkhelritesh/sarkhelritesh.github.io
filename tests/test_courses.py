"""The course schedules, on every screen size, in light and dark themes.

Each schedule is checked three ways: as visitors see it, with the upload links showing,
and with sample slides in a few weeks, because the real slides arrive during the term.
"""
import re
from html import unescape
from urllib.parse import unquote

import pytest

from conftest import ROOT, SITE
from test_display import every_screen, every_theme, open_page  # noqa: F401

COURSES = {path: f"slides/{path.strip('/').split('/')[-1]}" for path in (
    "/courses/spring-2027/advanced-machine-learning/", "/courses/spring-2027/introduction-to-agentic-ai/")}
STACK_MAX = 480  # narrower than this, each week becomes a small stack (30em in style.css)
every_course = pytest.mark.parametrize("course", COURSES, ids=lambda p: p.strip("/").split("/")[-1])

# One deck, two decks, and a deck in a highlighted week where there is one
ADD_SAMPLE_SLIDES = """() => {
  const put = (cell, names) => { cell.classList.remove('empty'); cell.querySelector('.none')?.remove();
    names.forEach(name => { const a = document.createElement('a'); a.href = '#sample-' + name; a.textContent = name; a.className = 'sample'; cell.prepend(a); }); };
  const cells = [...document.querySelectorAll('.weeks tbody .files')];
  document.querySelectorAll('.weeks .files a:not(.upload)').forEach(a => a.remove());  // slides already posted
  put(cells[0], ['Slides']); put(cells[3], ['Slides 2', 'Slides 1']);
  const marked = document.querySelector('.weeks .mark .files'); if (marked) put(marked, ['Slides']);
}"""

# Where everything in the schedule sits, and how clearly its text stands out from what is really behind it
MEASURE = """() => {
  const rgb = c => { const v = c.match(/[\\d.]+/g).map(Number); return v.length < 4 ? [...v, 1] : v; };
  const light = c => { const [r, g, b] = c.slice(0, 3).map(v => (v /= 255) <= .04045 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4); return .2126 * r + .7152 * g + .0722 * b; };
  const behind = e => { for (; e; e = e.parentElement) { const c = rgb(getComputedStyle(e).backgroundColor); if (c[3] === 1) return c; } return [255, 255, 255, 1]; };
  const box = e => { if (!e || !e.checkVisibility()) return null; const b = e.getBoundingClientRect(); return { left: b.left, right: b.right, top: b.top, bottom: b.bottom, height: b.height }; };
  const textLeft = e => { const r = document.createRange(); r.selectNodeContents(e); return Math.round(Math.min(...[...r.getClientRects()].filter(b => b.width > 1).map(b => b.left))); };
  const words = [...document.querySelectorAll('.weeks *, .how *')].filter(e => e.checkVisibility() && !e.closest('.sr') && [...e.childNodes].some(n => n.nodeType === 3 && n.data.trim()));
  return {
    page: rgb(getComputedStyle(document.body).backgroundColor).slice(0, 3).join(),
    header: box(document.querySelector('.weeks thead')),
    rows: [...document.querySelectorAll('.weeks tbody tr')].map(r => { const [week, topic, files] = r.children; return {
      name: week.textContent.replace(/\\s+/g, ' ').trim(), mark: r.className, back: behind(r).slice(0, 3).join(),
      row: box(r), week: box(week), weekText: textLeft(week), topic: box(topic), files: box(files), hasFiles: !!files, empty: !!files && files.classList.contains('empty') }; }),
    text: words.map(e => { const s = getComputedStyle(e), a = light(rgb(s.color)), b = light(behind(e)), r = e.getBoundingClientRect();
      return { text: e.textContent.trim().slice(0, 40), size: parseFloat(s.fontSize), ratio: (Math.max(a, b) + .05) / (Math.min(a, b) + .05), inside: r.left >= 0 && r.right <= innerWidth + 1 }; }),
    links: [...document.querySelectorAll('.weeks a')].filter(e => e.checkVisibility()).map(e => ({ text: e.textContent, paper: !!e.closest('.paper'), ...box(e), underlined: getComputedStyle(e).textDecorationLine.includes('underline') })),
    sideways: document.documentElement.scrollWidth > innerWidth,
  };
}"""


@pytest.mark.parametrize("showing", ["schedule", "upload links", "sample slides"])
@every_theme
@every_screen
def test_schedule_layout(open_page, screen, theme, showing):  # noqa: F811
    for course in COURSES:
        page = open_page(screen, theme, course + ("#upload" if showing == "upload links" else ""))
        if showing == "sample slides":
            page.evaluate(ADD_SAMPLE_SLIDES)
        seen = page.evaluate(MEASURE)
        rows, where = seen["rows"], f"{course} ({showing})"
        assert len(rows) == 15 and not seen["sideways"], where

        # Text: large enough, clear against its own row, and on the screen
        assert not [t for t in seen["text"] if t["size"] < 14], where
        assert not [t for t in seen["text"] if t["ratio"] < 7], where
        assert not [t for t in seen["text"] if not t["inside"]], where

        # Rows follow each other without overlapping, and project and examination weeks stand out
        for above, below in zip(rows, rows[1:]):
            assert below["row"]["top"] >= above["row"]["bottom"] - 1, f"{where}: {below['name']} overlaps the week before"
        for r in rows:
            assert (r["back"] != seen["page"]) == bool(r["mark"]), f"{where}: {r['name']}"
            assert r["hasFiles"] == ("exam" not in r["mark"]), f"{where}: {r['name']}"
        assert len({r["weekText"] for r in rows}) == 1, f"{where}: the weeks do not line up"

        if screen.width > STACK_MAX:  # three columns
            assert seen["header"], where
            for r in rows:
                assert r["week"]["right"] <= r["topic"]["left"] + 1, f"{where}: {r['name']}"
                assert not r["files"] or r["topic"]["right"] <= r["files"]["left"] + 1, f"{where}: {r['name']}"
            assert len({round(r["topic"]["left"]) for r in rows}) == 1, f"{where}: the topics do not line up"
            assert len({round(r["files"]["left"]) for r in rows if r["files"]}) == 1, f"{where}: the slides do not line up"
        else:  # one under the other, and nothing extra where there are no slides
            assert not seen["header"], where
            for r in rows:
                assert r["week"]["bottom"] <= r["topic"]["top"] + 1, f"{where}: {r['name']}"
                assert bool(r["files"]) == (r["hasFiles"] and not r["empty"]), f"{where}: {r['name']}"
                assert not r["files"] or r["topic"]["bottom"] <= r["files"]["top"] + 1, f"{where}: {r['name']}"

        # Links: shown only when they should be, underlined, easy to press and apart from each other
        names = [a["text"] for a in seen["links"] if not a["paper"]]
        marked = any("project" in r["mark"] for r in rows)
        assert names.count("Upload") == (13 if showing == "upload links" else 0), where
        if showing == "sample slides":
            assert sorted(set(names)) == ["Slides", "Slides 1", "Slides 2"] and len(names) == 3 + marked, where
        assert all(a["underlined"] for a in seen["links"]), where
        for column in (True, False):  # papers, then slides and uploads
            spots = sorted((a for a in seen["links"] if a["paper"] == column), key=lambda a: a["top"])
            for a, b in zip(spots, spots[1:]):
                if abs(a["top"] - b["top"]) < 2 and max(a["left"], b["left"]) - min(a["right"], b["right"]) >= 6:
                    continue  # beside each other on one line of text
                assert b["top"] + b["height"] / 2 - (a["top"] + a["height"] / 2) >= 24, f"{where}: {a['text']} and {b['text']} are too close"


@every_course
def test_upload_links_come_and_go_with_the_address(open_page, course):  # noqa: F811
    from test_display import SCREENS
    for screen in (SCREENS[2], SCREENS[13]):
        page = open_page(screen, "light", course)
        shown, dash = page.locator(".upload").filter(visible=True), page.locator(".weeks .none").filter(visible=True)
        before = dash.count()
        assert shown.count() == 0
        page.evaluate("location.hash = 'upload'")
        page.locator("#how").wait_for()
        assert shown.count() == 13 and dash.count() == 0
        page.go_back()
        page.locator("#how").wait_for(state="hidden")
        assert shown.count() == 0 and dash.count() == before


@every_theme
def test_holidays_have_their_own_color(open_page, theme):  # noqa: F811
    from test_display import SCREENS
    colors = set()
    for course in COURSES:
        page = open_page(SCREENS[13], theme, course)
        look = "all => [...new Set(all.map(e => getComputedStyle(e).color))]"
        mine = page.locator(".weeks .holiday").evaluate_all(look)
        others = page.locator(".weeks th, .weeks td, .weeks strong, .weeks .muted, .weeks .of, main a").evaluate_all(look)
        assert len(mine) == 1 and mine[0] not in others, course
        colors.update(mine)
        assert all(text.startswith(("Holiday: ", "Fest: ")) for text in page.locator(".weeks .holiday").all_inner_texts()), "the word says it too, not only the color"
    assert len(colors) == 1, "the same color on both pages"


@every_course
def test_schedule_works_without_scripts(browser, base_url, course):
    context = browser.new_context(java_script_enabled=False, viewport={"width": 390, "height": 844})
    page = context.new_page()
    page.goto(base_url + course + "#upload")
    assert page.locator(".weeks tbody tr").count() == 15 and page.locator(".weeks tbody tr").first.is_visible()
    assert page.locator(".upload").filter(visible=True).count() == 0
    context.close()


@every_course
def test_every_uploaded_slide_is_on_the_page(course):
    """Slides are found by their folder, so check that none is missed or listed under the wrong week."""
    html = (SITE / course.strip("/") / "index.html").read_text(encoding="utf-8")
    weeks = {unquote(u).split("/")[-1] for u in re.findall(r'class="upload"[^>]*href="([^"]+)"', html)}
    assert len(weeks) == 13
    folder = ROOT / COURSES[course]
    slides = [f for f in folder.rglob("*") if f.suffix.lower() in (".pdf", ".pptx", ".ppt")] if folder.exists() else []
    for f in slides:
        week = f.parent.name
        assert week in weeks, f"{f.relative_to(ROOT)} is not in the folder of a lecture week"
        links = [unquote(unescape(u)) for u in re.findall(r'href="([^"]+)"', html)]
        assert f"/{COURSES[course]}/{week}/{f.name}" in links, f"{f.name} is missing from the page"


@every_course
def test_each_topic_links_to_two_papers(browser, base_url, course):
    page = browser.new_page()
    page.goto(base_url + course)
    rows = page.locator(".weeks tbody tr:not(.mark)").filter(has=page.locator("strong"))
    papers = page.locator(".weeks .paper a")
    topics = 10 if "advanced" in course else 11
    assert rows.count() == topics and papers.count() == 2 * topics
    for row in rows.all():
        assert row.locator(".paper a").count() == 2, row.inner_text()
    links = papers.evaluate_all("all => all.map(a => a.href)")
    assert len(set(links)) == len(links) and all(re.fullmatch(r"https://arxiv\.org/abs/\d{4}\.\d{4,5}", link) for link in links), links
    assert all(len(name) <= 30 for name in papers.all_inner_texts()), "short names in the schedule"
    assert all(re.fullmatch(r".+ \(.+, 20\d\d\)", full) for full in papers.evaluate_all("all => all.map(a => a.title)"))
    page.close()


@every_course
def test_textbooks_come_first_and_link_to_their_author_or_publisher(browser, base_url, course):
    listed = (["https://web.stanford.edu/~jurafsky/slp3/", "https://arxiv.org/abs/2501.09223"] if "advanced" in course
              else ["https://link.springer.com/book/10.1007/978-3-032-01402-3", "https://rlhfbook.com/"])
    page = browser.new_page()
    page.goto(base_url + course)
    assert page.locator("main h2").all_inner_texts() == ["Textbooks", "Syllabus"]
    books = page.locator("main h2:first-of-type ~ ul").first.locator("li")
    assert books.locator("a").evaluate_all("all => all.map(a => a.href)") == listed
    if "advanced" not in course:
        assert ["(paid)" in b for b in books.all_inner_texts()] == [True, False]
    page.close()


@every_course
def test_holidays_show_only_their_date_and_name(browser, base_url, course):
    """Word for word from https://www.iitkgp.ac.in/holidays"""
    listed = ["Tue 26 Jan, Republic Day", "Thu 11 Feb, Sri Panchami / Basant Panchami", "Wed 10 Mar, Id-ul-Fitr",
              "Tue 23 Mar, Holi / Dolyatra", "Fri 26 Mar, Good Friday"]
    page = browser.new_page()
    page.goto(base_url + course)
    assert page.locator(".weeks .holiday:not(.fest)").all_inner_texts() == [f"Holiday: {h}" for h in listed]
    page.close()


@every_course
def test_the_page_says_where_classes_are(browser, base_url, course):
    page = browser.new_page()
    page.goto(base_url + course)
    room = "CSE 120" if "advanced" in course else "CSE 119"
    assert page.locator("main h1 ~ p").first.inner_text().splitlines()[-1] == f"Location: {room}"
    page.close()


@every_course
def test_festivals_are_in_the_right_week(browser, base_url, course):
    """Friday to Sunday, from the academic calendar"""
    page = browser.new_page()
    page.goto(base_url + course)
    found = [(int(row.locator("th").inner_text().split()[2]), row.locator(".fest").inner_text())
             for row in page.locator(".weeks tbody tr").filter(has=page.locator(".fest")).all()]
    assert [text for _, text in found] == ["Fest: Fri 15 to Sun 17 Jan, Techno-Management Festival (Kshitij)", "Fest: Fri 22 to Sun 24 Jan, Spring Fest"]
    assert [day for day, _ in found] == ([13, 20] if "advanced" in course else [11, 18])
    page.close()


def test_festivals_do_not_count_as_holidays():
    """The slide request emails skip every day in holidays.yml, so a festival there would delay them."""
    assert "2027-01-15" not in (ROOT / "_data/holidays.yml").read_text() and "2027-01-22" not in (ROOT / "_data/holidays.yml").read_text()
