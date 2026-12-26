"""The Rufus and Alexa+ pages: linked from the home page, with every blog post and video listed."""
import html
import re

import pytest
import yaml

from conftest import ROOT, SITE

PRODUCTS = yaml.safe_load((ROOT / "_data" / "products.yml").read_text(encoding="utf-8"))
PAGES = {"rufus": "rufus", "alexa_plus": "alexa-plus"}


@pytest.mark.parametrize("key,path", PAGES.items())
def test_product_page_lists_every_link(key, path):
    page = html.unescape((SITE / path / "index.html").read_text(encoding="utf-8"))
    for group in ("reading", "launch", "creators"):
        assert PRODUCTS[key][group]
        for link in PRODUCTS[key][group]:
            assert f'<a href="{link["url"]}">{link["title"]}</a>' in page
            assert link["note"] in page


@pytest.mark.parametrize("key,path", PAGES.items())
def test_videos_are_video_links(key, path):
    for link in PRODUCTS[key]["launch"] + PRODUCTS[key]["creators"]:
        assert re.fullmatch(r"https://www\.youtube\.com/watch\?v=[\w-]{11}", link["url"])


def test_home_page_links_to_both(contexts_page):
    for path in PAGES.values():
        contexts_page.click(f'main a[href="/{path}/"]')
        contexts_page.wait_for_url(f"**/{path}/")
        assert contexts_page.locator("h1").inner_text() in ("Rufus", "Alexa+")
        contexts_page.go_back()


@pytest.fixture
def contexts_page(browser, base_url):
    page = browser.new_page()
    page.goto(base_url + "/")
    yield page
    page.close()
