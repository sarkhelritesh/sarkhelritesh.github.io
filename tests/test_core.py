"""What visitors do on the site: move around, find contact details, papers, courses and blogs."""
import datetime
import re
from collections import Counter

import pytest

from conftest import ROOT, SITE

MENU = ["News", "Publications", "Courses", "Projects", "Software", "Talks", "Service", "Blogs"]
VIEWPORTS = {"desktop": (1280, 800), "phone": (390, 844)}


@pytest.fixture(params=VIEWPORTS, ids=list(VIEWPORTS))
def page(request, browser, base_url):
    width, height = VIEWPORTS[request.param]
    context = browser.new_context(viewport={"width": width, "height": height}, base_url=base_url)
    p = context.new_page()
    p.problems = []
    p.on("pageerror", lambda e: p.problems.append(str(e)))
    p.on("response", lambda r: p.problems.append(f"{r.status} {r.url}") if r.status >= 400 else None)
    yield p
    context.close()


def open_menu(page):
    """On phones the links sit behind the menu button."""
    if page.locator(".menu-button").is_visible():
        page.locator(".menu-button").click()


def paths():
    return ["/" + str(f.parent.relative_to(SITE)).replace("\\", "/").strip(".") for f in SITE.rglob("index.html")]


# ---- Moving around ----

def test_menu_items_and_order(page):
    page.goto("/")
    assert [t.strip() for t in page.locator(".masthead li a").all_text_contents()] == MENU


@pytest.mark.parametrize("item", MENU)
def test_menu_opens_each_page(page, item):
    page.goto("/")
    open_menu(page)
    page.locator(".masthead").get_by_role("link", name=item, exact=True).click()
    page.wait_for_url(f"**/{item.lower()}/")
    assert item.lower() in page.locator("h1").inner_text().lower()
    assert not page.problems


def test_phone_menu_opens_and_closes(browser, base_url):
    context = browser.new_context(viewport={"width": 390, "height": 844}, base_url=base_url)
    page = context.new_page()
    page.goto("/")
    button, menu = page.locator(".menu-button"), page.locator("#menu")
    assert button.get_attribute("aria-label") == "Menu"
    for close in (button.click, lambda: page.keyboard.press("Escape"), lambda: page.mouse.click(200, 800)):
        assert not menu.is_visible()
        button.click()
        assert menu.is_visible()
        close()
    assert not menu.is_visible()
    page.evaluate("scrollTo(0, 600)")
    assert page.locator(".masthead").bounding_box()["y"] == 0, "the bar should stay in reach while scrolling"
    context.close()


def test_menu_works_without_scripts(browser, base_url):
    context = browser.new_context(viewport={"width": 390, "height": 844}, base_url=base_url, java_script_enabled=False)
    page = context.new_page()
    page.goto("/")
    assert not page.locator(".menu-button").is_visible()
    page.locator("#menu").get_by_role("link", name="Blogs").click()
    page.wait_for_url("**/blogs/")
    context.close()


def test_name_and_home_icon_lead_home(page):
    for target in (".site-name", ".site-name .home-icon"):
        page.goto("/blogs/")
        page.locator(target).click()
        page.wait_for_url(re.compile(r":\d+/$"))
        assert page.locator("h1").inner_text() == "Ritesh Sarkhel"


def test_home_page_links_to_news_and_publications(page):
    for name, path in (("All news", "news"), ("publications", "publications")):
        page.goto("/")
        page.locator("main").get_by_role("link", name=name).click()
        page.wait_for_url(f"**/{path}/")


def test_home_page_invites_people_to_work_with_us(page):
    page.goto("/")
    link = page.locator("main").get_by_role("link", name="Work with us")
    assert link.get_attribute("href") == "https://jantram.github.io/agentic-ai-reliability/"


def test_keyboard_users_can_skip_the_menu(page):
    page.goto("/")
    page.locator(".skip").focus()
    assert page.locator(".skip").bounding_box()["x"] >= 0, "the skip link should appear when focused"
    page.keyboard.press("Enter")
    page.wait_for_url(re.compile(r"#content$"))  # the address can change a moment after the key press


def test_pages_load_without_errors(page):
    for path in paths():
        page.goto(path)
    assert not page.problems


# ---- Profile ----

def test_contact_details_on_every_page(page):
    wanted = {
        "Jantram Lab": "https://jantram.github.io",
        "Email": "mailto:ritesh@cse.iitkgp.ac.in",
        "Google Scholar": "https://scholar.google.com/citations?user=6FE__csAAAAJ&hl=en",
        "LinkedIn": "https://www.linkedin.com/in/ritesh-sarkhel-02525748/",
        "GitHub": "https://github.com/Jantram",
    }
    for path in paths():
        page.goto(path)
        links = page.locator(".profile a")
        found = {a.text_content().strip(): a.get_attribute("href") for a in links.all()}
        assert found == wanted, path


def test_mail_icon_copies_the_address(page):
    page.goto("/")
    # Records the copied text, and keeps the mail app closed during the test
    page.evaluate("""() => { navigator.clipboard.writeText = text => { window.copied = text; return Promise.resolve(); };
      window.addEventListener('click', e => { window.stopped = e.defaultPrevented; e.preventDefault(); }); }""")
    note = page.locator(".note")
    assert note.inner_text() == ""
    mail = page.locator(".profile a[href^='mailto:']")
    for use in (mail.click, lambda: (mail.focus(), page.keyboard.press("Enter"))):
        use()
        page.wait_for_function("document.querySelector('.note').textContent === 'Email copied'", timeout=1000)
        assert page.evaluate("window.copied") == "ritesh@cse.iitkgp.ac.in"
        assert page.evaluate("window.stopped") is False, "the mail app still opens"
        box = note.bounding_box()
        assert box["x"] >= 0 and box["x"] + box["width"] <= page.viewport_size["width"]
    page.wait_for_function("document.querySelector('.note').textContent === ''", timeout=5000)


def test_mail_icon_still_works_if_copying_is_not_allowed(page):
    page.goto("/")
    page.evaluate("""() => { navigator.clipboard.writeText = () => Promise.reject(new Error('no'));
      window.addEventListener('click', e => { window.stopped = e.defaultPrevented; e.preventDefault(); }); }""")
    page.click(".profile a[href^='mailto:']")
    page.wait_for_function("document.querySelector('.note').textContent !== ''", timeout=1000)
    assert page.evaluate("window.stopped") is False
    assert page.inner_text(".note") == "ritesh@cse.iitkgp.ac.in", "shows the address, and never claims to have copied it"
    box = page.locator(".note").bounding_box()
    assert box["x"] >= 0 and box["x"] + box["width"] <= page.viewport_size["width"]


def test_a_hand_cursor_always_means_a_link_or_button(page):
    for path in paths():
        page.goto(path)
        dead = page.evaluate("""() => [...document.body.querySelectorAll('*')]
          .filter(e => getComputedStyle(e).cursor === 'pointer' && !e.closest('a[href], button')).map(e => e.outerHTML.slice(0, 80))""")
        assert dead == [], path


def test_a_click_anywhere_on_a_course_opens_its_syllabus(page):
    page.goto("/courses/")
    rows = page.locator(".courses li:has(a)")
    assert rows.count() >= 3
    for row in rows.all():
        name = row.locator("strong")
        name.scroll_into_view_if_needed()
        hit = name.evaluate("""e => { const r = e.getClientRects()[0];
          return document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2).closest('a')?.href }""")
        assert hit == row.locator("a").evaluate("a => a.href"), name.inner_text()


# ---- Content ----

def test_publications(page):
    page.goto("/publications/")
    years = [int(y) for y in page.locator("main h2").all_inner_texts()]
    assert years == sorted(set(years), reverse=True), "years should run newest first, without repeats"
    assert min(years) >= 2022
    papers = page.locator(".pubs li")
    assert papers.count() >= 1
    for paper in papers.all():
        assert paper.locator("a.title").get_attribute("href").startswith(("http", "/"))
        assert paper.locator(".short").inner_text().strip() and paper.locator(".venue").inner_text().strip(), "every paper needs a venue"
    assert page.locator("main > p a").get_attribute("href").startswith("https://scholar.google.com/")


def test_every_listed_course_syllabus_opens(page):
    page.goto("/courses/")
    count = page.get_by_role("link", name=re.compile("^(Tentative )?Syllabus")).count()
    assert count >= 1
    for i in range(count):
        page.goto("/courses/")
        link = page.get_by_role("link", name=re.compile("^(Tentative )?Syllabus")).nth(i)
        course = link.get_attribute("aria-label").removeprefix("Tentative ").removeprefix("Syllabus for ")
        if not link.get_attribute("href").startswith("/"):
            assert link.get_attribute("href").startswith("https://"), course  # kept on another site
            continue
        link.click()
        page.wait_for_url("**/courses/**/")
        page.get_by_role("heading", name="Syllabus").wait_for()
        assert page.locator("h1").inner_text() == course
        page.get_by_role("link", name="All courses").click()
        page.wait_for_url("**/courses/")


def test_spring_2027_syllabi_are_marked_tentative(page):
    page.goto("/courses/")
    for heading in page.locator("main h2").all():
        wanted = "Tentative Syllabus" if "Spring 2027" in heading.inner_text() else "Syllabus"
        links = heading.locator("xpath=following-sibling::ul[1]").locator("a").all_inner_texts()
        assert links and set(links) == {wanted}


AML = "/courses/spring-2027/advanced-machine-learning/"


def test_advanced_ml_schedule_matches_the_academic_calendar(page):
    page.goto(AML)
    dates = [" ".join(d.split()) for d in page.locator(".weeks tbody th").all_inner_texts()]
    assert len(dates) == 15 and dates[0] == "Week of 6 Jan" and dates[-2] == "Week of 14 Apr"
    for date in dates:
        day = datetime.datetime.strptime(date + " 2027", "Week of %d %b %Y")
        assert day.weekday() == 2, f"{date} is not a Wednesday"
    marked = [(" ".join(e.locator("th").inner_text().split()), e.locator("strong").inner_text()) for e in page.locator(".weeks .mark").all()]
    assert marked == [("Week of 17 Feb", "Term project"), ("Week of 24 Feb", "Mid-semester examinations"),
                      ("Week of 7 Apr", "Term project"), ("Week of 21 Apr", "End-semester examinations")]
    assert page.locator("meta[name=robots]").get_attribute("content").startswith("index")


AGENTIC = "/courses/spring-2027/introduction-to-agentic-ai/"


def test_agentic_ai_schedule_matches_the_academic_calendar(page):
    page.goto(AGENTIC)
    dates = [" ".join(d.split()) for d in page.locator(".weeks tbody th").all_inner_texts()]
    assert len(dates) == 15 and dates[0] == "Week of 4 Jan" and dates[-2] == "Week of 12 Apr"
    for date in dates:
        day = datetime.datetime.strptime(date + " 2027", "Week of %d %b %Y")
        assert day.weekday() == 0, f"{date} is not a Monday"
    marked = [(" ".join(e.locator("th").inner_text().split()), e.locator("strong").inner_text()) for e in page.locator(".weeks .mark").all()]
    assert marked == [("Week of 15 Feb", "Term project"), ("Week of 22 Feb", "Mid-semester examinations"),
                      ("Week of 5 Apr", "Term project"), ("Week of 19 Apr", "End-semester examinations")]


@pytest.mark.parametrize("course,wanted", [
    (AML, {"27 Jan": ["Tue 26 Jan"], "10 Feb": ["Thu 11 Feb"], "10 Mar": ["Wed 10 Mar"], "24 Mar": ["Tue 23 Mar", "Fri 26 Mar"]}),
    (AGENTIC, {"25 Jan": ["Tue 26 Jan"], "8 Feb": ["Thu 11 Feb"], "8 Mar": ["Wed 10 Mar"], "22 Mar": ["Tue 23 Mar", "Fri 26 Mar"]}),
])
def test_holidays_appear_in_the_right_lecture_week(page, course, wanted):
    page.goto(course)
    found = {}
    for row in page.locator(".weeks tbody tr").all():
        days = [re.match(r"Holiday: (\w{3} \d+ \w{3}), .+", h).group(1) for h in row.locator(".holiday:not(.fest)").all_inner_texts()]
        if days:
            found[" ".join(row.locator("th").inner_text().split()).removeprefix("Week of ")] = days
    assert found == wanted
    size = "e => parseFloat(getComputedStyle(e).fontSize)"
    assert page.locator(".holiday").first.evaluate(size) < page.locator(".weeks td").first.evaluate(size)


def test_agentic_ai_topics_are_in_order(page):
    page.goto(AGENTIC)
    weeks = [(" ".join(r.locator("th").inner_text().split()).removeprefix("Week of "), r.locator("td strong").inner_text()) for r in page.locator(".weeks tbody tr:not(.mark)").all()]
    assert weeks == [("4 Jan", "What Is an Agent?"), ("11 Jan", "Tool Use"), ("18 Jan", "Long-Context Agents"),
                     ("25 Jan", "Skills and Memory"), ("1 Feb", "Planning, Task Decomposition, and Multi-Agent Coordination"),
                     ("8 Feb", "Training I: SFT Algorithms"), ("8 Mar", "Training II: RL Algorithms"), ("15 Mar", "Deep Research Agents"),
                     ("22 Mar", "Computer Use Agents"), ("29 Mar", "Agent Safety"), ("12 Apr", "Agentic Frameworks")]
    assert page.locator("meta[name=robots]").get_attribute("content").startswith("index")


def test_both_courses_have_the_same_examination_dates(page):
    dates = []
    for path in (AML, AGENTIC):
        page.goto(path)
        dates.append(page.locator(".weeks .exam .muted").all_inner_texts())
    assert dates[0] == dates[1] and len(dates[0]) == 2


@pytest.mark.parametrize("course", [AML, AGENTIC])
def test_upload_links_lead_to_github_and_stay_out_of_sight(page, course):
    """GitHub decides who may upload. This page only links there and never asks for a password or code."""
    page.goto(course)
    upload = page.locator(".upload")
    assert upload.count() == 13, "every week except the two examination periods"
    assert not upload.filter(visible=True).count() and not page.locator("#how").is_visible()
    assert page.locator("main input, main form").count() == 0
    page.goto(course + "#upload")
    page.locator("#how").wait_for()
    assert upload.filter(visible=True).count() == 13
    place = "https://github.com/sarkhelritesh/sarkhelritesh.github.io/upload/master/slides/" + course.split("/")[-2] + "/"
    folders = [a.removeprefix(place) for a in upload.evaluate_all("all => all.map(a => a.href)")]
    assert folders[0] in ("6-jan", "4-jan") and len(set(folders)) == 13 and all(re.fullmatch(r"\d+-[a-z]{3}", f) for f in folders)
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")


def test_menu_pages_are_fetched_ahead(page):
    fetched = []
    page.on("request", lambda r: fetched.append(r.url))
    # Chrome guesses the connection speed, and a busy test machine can look slow
    page.add_init_script("Object.defineProperty(navigator, 'connection', { value: { effectiveType: '4g' } })")
    page.goto("/")
    menu = page.locator("#menu a").evaluate_all("all => all.map(a => a.href)")
    for _ in range(50):
        if set(menu) <= set(fetched):
            break
        page.wait_for_timeout(100)
    assert set(menu) <= set(fetched)
    assert not [u for u in fetched if u.endswith(".pdf")], "large files wait until someone asks for them"


def test_courses_share_one_format(page):
    """Name (code), then any link, in every term."""
    page.goto("/courses/")
    assert page.locator("main li strong a").count() == 0, "links follow the name; they are not on it"
    for text in page.locator("main li").all_inner_texts():
        assert re.fullmatch(r".+ \(CS\d{5}\)( · (Tentative )?Syllabus)?", text.strip()), text


def test_blogs_are_grouped_by_month_newest_first(page):
    from datetime import datetime
    page.goto("/blogs/")
    months = [datetime.strptime(m, "%B %Y") for m in page.locator("main h2").all_inner_texts()]
    assert months and months == sorted(set(months), reverse=True)
    links = [a.get_attribute("href") for a in page.locator("main li a").all()]
    assert all(h.startswith("https://") for h in links)
    assert not [h for h, n in Counter(links).items() if n > 1], "the same article is listed twice"
    assert page.locator("main li .muted").count() == len(links), "every article needs an author"


def test_software_links(page):
    page.goto("/software/")
    links = {a.inner_text(): a.get_attribute("href") for a in page.locator("main .more a").all()}
    assert links["GitHub"].startswith("https://github.com/")
    assert "Blog post" in links


def test_service_is_grouped_by_year(page):
    page.goto("/service/")
    committees = page.locator(".years").first
    years = [int(y) for y in committees.locator("dt").all_inner_texts()]
    assert years == sorted(set(years), reverse=True), "each year appears once, newest first"
    for group in committees.locator("> div").all():
        names = group.locator("dd strong")
        assert names.count() == group.locator("dd").count() >= 1, "every committee starts with its short name"
        assert len({round(n.bounding_box()["x"]) for n in names.all()}) == 1, "short names should line up"


def test_news_is_grouped_by_year(page):
    page.goto("/news/")
    years = [int(y) for y in page.locator("main .years dt").all_inner_texts()]
    assert years == sorted(set(years), reverse=True), "each year appears once, newest first"
    assert all(text.strip() for text in page.locator("main .years dd").all_inner_texts())
    assert "](" not in page.locator("main").inner_text(), "links should be links, not Markdown text"


# ---- Search engines, sharing and safety ----

def test_titles_and_descriptions(page):
    titles = []
    for path in paths():
        page.goto(path)
        titles.append(page.title())
        assert "Ritesh Sarkhel" in page.title(), path
        assert page.locator("h1").count() == 1, path
        assert page.locator("meta[name=description]").get_attribute("content").strip(), path
        assert page.locator("link[rel=canonical]").get_attribute("href").startswith("https://sarkhelritesh.github.io/"), path
        assert page.locator("html").get_attribute("lang") == "en"
        assert page.locator("img:not([alt])").count() == 0, path
    assert len(titles) == len(set(titles)), "two pages share a title"


def test_not_found_page_leads_home(page):
    page.goto("/404.html")
    page.locator("main").get_by_role("link", name="home page").click()
    page.wait_for_url(re.compile(r":\d+/$"))


def test_private_files_are_not_published():
    for name in ("README.md", "tests", "_config.yml", "_data"):
        assert not (SITE / name).exists(), name


def test_older_paper_links_still_work():
    """These addresses were shared from the previous version of the site."""
    for file in [*(ROOT / "papers").glob("*.pdf"), *(ROOT / "slides").glob("*.pdf")]:
        assert (SITE / file.relative_to(ROOT)).is_file(), file.name
