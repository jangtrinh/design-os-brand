"""A file that a list or a page names is found however it is written there, and one that is missing is told."""
import json

import pytest

from design_os_brand import gates, kit, named, record as rec
from test_kit import PAGE, kinds, kitted, put  # noqa: F401

LINES = ["shop/a.jpg", "shop/a.jpg 0:12", "shop/a.jpg, 0:12", "shop/a.jpg:0:12", "(shop/a.jpg)", '"shop/a.jpg"', "[a shirt](shop/a.jpg)", "page 3: ./shop/a.jpg", "shop/a.jpg?v=2", "shop/a.jpg#t=3",
         "SHOP/A.JPG", "/shop/a.jpg", "drawings/../shop/a.jpg", "shop/b.png shop/a.jpg", "shop/b.png;shop/a.jpg", "shop%2Fa.jpg"]
LOADS = ['<img src="{}">', "<img src='{}'>", "<img src={}>", '<img srcset="other.png 1x, {} 2x">', '<div style="background:url({})"></div>', "<style>.a{{background:url('{}')}}</style>", '<svg><image href="{}"/></svg>',
         '<object data="{}"></object>', '<embed src="{}">', '<meta property="og:image" content="{}">', '<video poster="{}"></video>', '<a href="{}">see</a>', '<picture><source srcset="{}"></picture>']


@pytest.fixture
def shop(kitted, edit):  # noqa: F811
    edit(kitted, lambda d: d["places"]["seen_in"].append({"id": "shop", "kind": "list", "file": "shop.json"}))
    put(kitted, "shop/b.png", "a picture")
    return kitted


def approve_all(folder, monkeypatch):
    monkeypatch.setattr(gates, "CHECKS", {gate: [] for gate in (*gates.GATES, gates.LAUNCH)})
    for gate in (*gates.GATES[:4], gates.LAUNCH):
        gates.approve(folder, gate, rec.load(folder)["identity"]["owners"][0], "Yes")
    return gates.status(folder)[-1]["state"]


@pytest.mark.parametrize("line", LINES)
def test_a_line_names_its_file_however_it_is_written(shop, monkeypatch, line):
    put(shop, "shop.json", json.dumps({line: ["mark/master"]}))
    assert "no-such-file" in dict(kinds(shop)) and any(text.lower().endswith("a.jpg") for _, text in kinds(shop))
    put(shop, "shop/a.jpg", "a picture")
    assert kinds(shop) == [] and "shop/a.jpg" in kit.needed(shop, rec.load(shop))
    assert approve_all(shop, monkeypatch) == "approved"
    put(shop, "shop/a.jpg", "another picture")
    assert gates.status(shop)[-1]["why"] == "shop/a.jpg changed after approval"


@pytest.mark.parametrize("end", ["heic", "m4v", "tif", "avif", "wav", "glb"])
def test_other_kinds_of_files_count_too(shop, end):
    put(shop, "shop.json", json.dumps({f"shop/a.{end} 0:12": ["mark/master"]}))
    assert kinds(shop) == [("no-such-file", f"shop/a.{end}")]
    put(shop, f"shop/a.{end}", "a file")
    assert kinds(shop) == [] and f"shop/a.{end}" in kit.needed(shop, rec.load(shop))


def test_a_file_of_a_kind_nobody_foresaw_is_found_when_it_is_there(shop):
    put(shop, "shop.json", json.dumps({"shop/a.psb, layer 2": ["mark/master"]}))
    put(shop, "shop/a.psb", "a file")
    assert "shop/a.psb" in kit.needed(shop, rec.load(shop))


def test_a_longer_name_is_another_file(shop):
    put(shop, "shop.json", json.dumps({"shop/tea-a.jpg": ["mark/master"], "shop/a.jpg.png": ["mark/master"]}))
    for name in ("shop/a.jpg", "shop/tea-a.jpg", "shop/a.jpg.png"):
        put(shop, name, "a picture")
    assert set(kit.needed(shop, rec.load(shop))) == {"shop/tea-a.jpg", "shop/a.jpg.png"}


@pytest.mark.parametrize("part", LOADS)
def test_a_page_leads_to_its_files_however_it_loads_them(shop, part):
    put(shop, "shop.json", "{}")
    put(shop, "page/other.png", "a picture")
    put(shop, "page/index.html", PAGE.format(words="Tea", label="Picture made with AI") + part.format("a.jpg"))
    assert kinds(shop) == [("no-such-file", "page/a.jpg")]
    put(shop, "page/a.jpg", "a picture")
    assert kinds(shop) == [] and "page/a.jpg" in kit.needed(shop, rec.load(shop))


def test_a_page_leads_through_its_style_its_drawing_and_its_script(shop):
    put(shop, "shop.json", "{}")
    put(shop, "page/index.html", PAGE.format(words="Tea", label="Picture made with AI") + '<link rel="stylesheet" href="css/site.css"><img src="map.svg"><script src="js/site.js"></script>')
    put(shop, "page/css/site.css", "@font-face{src:url(../fonts/bold.woff2)}")
    put(shop, "page/map.svg", '<svg xmlns="http://www.w3.org/2000/svg"><image href="road.png"/></svg>')
    put(shop, "page/js/site.js", 'load("film/tea.mp4")')
    assert set(kinds(shop)) == {("no-such-file", "page/fonts/bold.woff2"), ("no-such-file", "page/road.png")}
    for name in ("page/fonts/bold.woff2", "page/road.png", "page/film/tea.mp4"):
        put(shop, name, "a file")
    assert kinds(shop) == [] and {"page/fonts/bold.woff2", "page/road.png", "page/film/tea.mp4", "page/css/site.css"} <= set(kit.needed(shop, rec.load(shop)))


def test_words_on_a_page_send_nobody_to_a_file(shop):
    put(shop, "shop.json", "{}")
    put(shop, "page/index.html", PAGE.format(words="Write to the printer about book.pdf", label="Picture made with AI") + "<p>shop/gone.jpg</p>")
    assert kinds(shop) == []


def test_a_page_that_loads_from_its_own_root_or_from_outside_is_told_in_words(shop):
    put(shop, "shop.json", "{}")
    put(shop, "page/index.html", PAGE.format(words="Tea", label="Picture made with AI") + '<img src="/web/a.jpg"><img src="../../out.jpg">')
    assert set(kinds(shop)) == {("no-such-file", "web/a.jpg"), ("no-such-file", "../out.jpg")}
    assert kit.needed(shop, rec.load(shop)) == ["web/a.jpg"]


def test_a_place_on_this_computer_is_named_and_the_record_stays_readable(shop, monkeypatch):
    put(shop, "shop/a.jpg", "a picture")
    put(shop, "shop.json", json.dumps({str(rec.inside(shop, "shop/a.jpg")): ["mark/master"]}))
    assert kinds(shop) == [("only-on-this-computer", "shop.json")]
    assert approve_all(shop, monkeypatch) == "approved" and rec.problems(rec.load(shop)) == []
    assert "shop/a.jpg" in [one["path"] for one in rec.load(shop)["approvals"][-1]["files"]]


def test_the_record_and_the_receipts_are_never_part_of_a_place(shop):
    put(shop, "checks/kit.json", "{}")
    assert not {rec.FILE, "checks/kit.json"} & set(named.there(shop))
