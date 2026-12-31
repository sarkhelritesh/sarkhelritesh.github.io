"""What search engines need: a sitemap, permission to index, and clear facts about who this is."""
import json
import re

import pytest

from conftest import SITE

HOST = "https://sarkhelritesh.github.io"
PAGES = {"/" + str(f.parent.relative_to(SITE)).replace("\\", "/").strip(".") + "/": f.read_text(encoding="utf-8")
         for f in SITE.rglob("index.html")}
PAGES = {re.sub("/+", "/", k): v for k, v in PAGES.items()}
INDEXED = [p for p, html in PAGES.items() if "noindex" not in html]


def meta(html, name):
    return re.search(rf'<meta (?:name|property)="{name}" content="([^"]*)"', html).group(1)


def test_robots_file_allows_search_engines():
    robots = (SITE / "robots.txt").read_text()
    assert "Allow: /" in robots and "Disallow: /" not in robots
    assert f"Sitemap: {HOST}/sitemap.xml" in robots


def test_sitemap_lists_exactly_the_indexed_pages():
    listed = re.findall("<loc>(.*?)</loc>", (SITE / "sitemap.xml").read_text())
    assert (SITE / "sitemap.xml").read_text().startswith("<?xml")
    assert sorted(listed) == sorted(HOST + p for p in INDEXED)


def test_only_unfinished_pages_are_hidden_from_search():
    for path, html in PAGES.items():
        unfinished = "Coming soon." in html or html.count("Not announced yet") > 5
        assert ("noindex" in html) == unfinished, path
    assert "noindex" in (SITE / "404.html").read_text()


def test_every_page_has_its_own_description_with_my_name():
    texts = [meta(html, "description") for html in PAGES.values()]
    assert len(set(texts)) == len(texts)
    assert all("Ritesh Sarkhel" in t and 70 <= len(t) <= 200 for t in texts), texts


@pytest.mark.parametrize("path", PAGES)
def test_canonical_address(path):
    assert f'<link rel="canonical" href="{HOST}{path}">' in PAGES[path]
    assert meta(PAGES[path], "og:url") == HOST + path


def test_structured_data_describes_the_right_person():
    graph = json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>', PAGES["/"], re.S).group(1))["@graph"]
    items = {i["@type"]: i for i in graph}
    person = items["Person"]
    assert items["ProfilePage"]["mainEntity"]["@id"] == person["@id"]
    assert person["name"] == "Ritesh Sarkhel" and person["jobTitle"] == "Assistant Professor"
    assert "IIT Kharagpur" in person["worksFor"]["alternateName"]
    assert len(person["sameAs"]) >= 5 and all(u.startswith("https://") for u in person["sameAs"])
    assert (SITE / person["image"].removeprefix(HOST + "/")).is_file()


def structured(path):
    found = re.findall(r'<script type="application/ld\+json">(.*?)</script>', PAGES[path], re.S)
    return {d.get("@type", "Graph"): d for d in map(json.loads, found)}


@pytest.mark.parametrize("path", [p for p in PAGES if p != "/"])
def test_breadcrumbs_lead_home(path):
    trail = structured(path)["BreadcrumbList"]["itemListElement"]
    assert [t["position"] for t in trail] == list(range(1, len(trail) + 1))
    assert trail[0]["item"] == HOST + "/" and trail[-1]["item"] == HOST + path


def test_papers_are_described_with_their_authors():
    items = structured("/publications/")["CollectionPage"]["mainEntity"]["itemListElement"]
    assert len(items) >= 5
    for i in items:
        paper = i["item"]
        assert paper["headline"] and paper["url"].startswith("http") and re.fullmatch(r"20\d\d", paper["datePublished"])
        assert [a["@id"] for a in paper["author"] if "@id" in a] == [HOST + "/#person"], paper["headline"]
