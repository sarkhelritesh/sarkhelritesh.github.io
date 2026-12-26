"""Visitor statistics: counted once per page on the live site, never on local copies."""
import re

import pytest

from conftest import ROOT, SITE

LIVE = "https://sarkhelritesh.github.io"
CONFIG = (ROOT / "_config.yml").read_text(encoding="utf-8")
GOOGLE, CLARITY = (re.search(rf'^{key}: "(.*?)"', CONFIG, re.M).group(1) for key in ("google_analytics", "microsoft_clarity"))
EXPECTED = ([f"https://www.googletagmanager.com/gtag/js?id={GOOGLE}"] if GOOGLE else []) + \
           ([f"https://www.clarity.ms/tag/{CLARITY}"] if CLARITY else [])
PAGES = sorted("/" if f.parent == SITE else f"/{f.parent.relative_to(SITE).as_posix()}/" for f in SITE.rglob("index.html"))


def visit(browser, address):
    """Open a page with the outside world blocked; return trackers requested, script errors and Google's queue."""
    context = browser.new_context()
    asked, errors = [], []

    def handle(route):
        url = route.request.url
        if url.startswith(LIVE):
            path = url[len(LIVE):].split("?")[0]
            route.fulfill(path=SITE / (path + "index.html" if path.endswith("/") else path).lstrip("/"))
        elif url.startswith("http://127.0.0.1"):
            route.continue_()
        else:
            asked.append(url)
            route.abort()

    context.route("**/*", handle)
    page = context.new_page()
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(address)
    queue = page.evaluate("(window.dataLayer || []).map(a => Array.from(a)).filter(a => a[0] !== 'js')")
    context.close()
    return asked, errors, queue


@pytest.mark.parametrize("path", PAGES)
def test_live_page_is_counted_once(browser, path):
    asked, errors, _ = visit(browser, LIVE + path)
    assert sorted(asked) == sorted(EXPECTED) and not errors


def test_local_copy_is_not_counted(browser, base_url):
    asked, errors, queue = visit(browser, base_url + "/")
    assert not asked and not errors and not queue


@pytest.mark.skipif(not GOOGLE, reason="Google Analytics is off")
def test_google_gets_no_ad_data_and_no_cookies_in_europe(browser):
    _, _, queue = visit(browser, LIVE + "/")
    consent = [c[2] for c in queue if c[0] == "consent"]
    assert all(c["ad_storage"] == c["ad_user_data"] == c["ad_personalization"] == "denied" for c in consent)
    europe = next(c for c in consent if "region" in c)
    assert europe["analytics_storage"] == "denied" and {"DE", "FR", "GB", "CH"} <= set(europe["region"])
    assert ["config", GOOGLE] in queue


def test_footer_tells_visitors():
    """The footer says that the site uses cookies, without naming the services."""
    html = (SITE / "index.html").read_text(encoding="utf-8")
    footer = re.sub("<script.*", "", html[html.index("<footer>"):], flags=re.S)
    assert ("cookies" in footer) == bool(GOOGLE or CLARITY)
    assert "Google" not in footer and "Microsoft" not in footer and "Clarity" not in footer
