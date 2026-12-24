"""The website says what the repository says, and nothing on it points at a missing file."""
import json
import re
import sys
from html import unescape
from html.parser import HTMLParser

import pytest
from shipped import ROOT

sys.path.insert(0, str(ROOT / "scripts"))
import site_pages  # noqa: E402

DOCS = ROOT / "docs"
PAGES = {"en": DOCS / "index.html", "vi": DOCS / "vi/index.html"}
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr", "path", "image"}


class Page(HTMLParser):
    def __init__(self, text):
        super().__init__()
        self.open, self.wrong, self.links, self.ids, self.pictures = [], [], [], [], []
        self.feed(text)

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        self.links += [a[k] for k in ("href", "src", "poster", "data-src") if a.get(k)]
        self.ids += [a["id"]] if "id" in a else []
        self.pictures += [a] if tag == "img" else []
        if tag not in VOID:
            self.open.append(tag)

    def handle_endtag(self, tag):
        if tag not in VOID and (not self.open or self.open.pop() != tag):
            self.wrong.append((tag, self.getpos()[0]))


def words():
    return json.loads((ROOT / "site/words.json").read_text(encoding="utf-8"))


def plain(text):
    return re.sub(r"\s+", " ", unescape(re.sub(r"<[^>]+>", "", text))).strip()


def test_the_pages_are_current():
    old = [str(p.relative_to(ROOT)) for p, text in site_pages.made().items() if p.read_text(encoding="utf-8") != text]
    assert not old, "run python3 scripts/site_pages.py"


@pytest.mark.parametrize("lang", PAGES)
def test_every_tag_closes_and_every_file_is_there(lang):
    page = Page(PAGES[lang].read_text(encoding="utf-8"))
    assert not page.wrong and not page.open
    assert len(page.ids) == len(set(page.ids))
    for link in page.links:
        if link.startswith("#"):
            assert link[1:] in page.ids, link
        elif not link.startswith("https://"):
            path = (PAGES[lang].parent / link.split("?")[0]).resolve()
            assert path.is_relative_to(DOCS) and (path.is_file() or (path / "index.html").is_file()), link
        elif link.startswith(f"{site_pages.REPO}/blob/main/") or link.startswith(f"{site_pages.REPO}/tree/main/"):
            assert (ROOT / link.split("/main/")[1]).exists(), link
    assert all({"alt", "width", "height"} <= set(p) for p in page.pictures)


def test_a_broken_page_is_caught():
    assert Page("<main><p>one</main>").wrong
    assert Page("<main>").open


@pytest.mark.parametrize("lang", PAGES)
def test_the_answers_for_search_engines_are_the_ones_on_the_page(lang):
    text = PAGES[lang].read_text(encoding="utf-8")
    graph = json.loads(re.search(r'<script type="application/ld\+json">(.+?)</script>', text, re.S)[1])["@graph"]
    told = [(q["name"], q["acceptedAnswer"]["text"]) for part in graph if part["@type"] == "FAQPage" for q in part["mainEntity"]]
    faq = text.split('id="faq"', 1)[1].split("</section>", 1)[0]
    assert told == [(plain(a), plain(b)) for a, b in re.findall(r"<summary>(.+?)</summary><p>(.+?)</p>", faq)]
    assert len(told) >= 5


def test_the_front_page_and_the_website_say_the_same():
    readme, said = (ROOT / "README.md").read_text(encoding="utf-8"), words()["en"]
    assert " ".join(said["h1"]).rstrip(".") in readme
    assert site_pages.HOME in readme
    page = PAGES["en"].read_text(encoding="utf-8")
    commands = site_pages.installs()
    assert len(commands) == 3 and all(part in readme for c in commands for part in c.split(" && ") if not part.startswith("cd "))
    for n, command in enumerate(commands, 1):
        assert command in unescape(page.split(f'id="run-{n}">', 1)[1].split("<", 1)[0])


def test_both_languages_have_the_same_parts():
    def shape(x):
        if isinstance(x, dict):
            return {k: shape(v) for k, v in x.items()}
        return [shape(v) for v in x] if isinstance(x, list) else type(x).__name__
    both = words()
    assert shape(both["en"]) == shape(both["vi"])


def test_the_film_is_on_both_pages_or_on_none():
    shown = words()["film"]
    for path in PAGES.values():
        assert ('id="film"' in path.read_text(encoding="utf-8")) is shown
    assert shown or not list((DOCS / "assets/film").glob("film-*"))


def test_the_numbers_on_the_page_are_the_ones_the_tool_measured():
    said, mark = words()["en"]["checks"], json.loads((DOCS / "assets/mark.json").read_text(encoding="utf-8"))
    assert said[2][0] == str(len(mark["letters"])) == str(len(set(mark["letters"])))
    assert len(json.loads((DOCS / "workflow.json").read_text(encoding="utf-8"))["steps"]) == 15


def test_the_box_folds_from_the_real_dieline():
    box = json.loads((DOCS / "assets/box.json").read_text(encoding="utf-8"))
    names = {p["name"] for p in box["panels"]}
    assert all(p.get("on", "front") in names for p in box["panels"])
    folds = (DOCS / "assets/box.js").read_text(encoding="utf-8")
    assert all(f"'{n}':" in folds or f"{n}:" in folds for n in names - {"front"})
