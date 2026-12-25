"""The kit around the pack: each fault is planted once, and the check must name it."""
import json

import pytest
from PIL import Image

from design_os_brand import checks, early, gates, kit, record as rec, shots, tiles, validation, words

SEEN = "not verified: whether drawings/clouds can be seen where `used_on` says; look at each thing"
TILE = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 20">{}</svg>'
WHOLE = '<circle cx="0" cy="10" r="4" fill="#1a3326"/><circle cx="20" cy="10" r="4" fill="#1a3326"/>'
PAGE = """<!doctype html><title>Trà Mây</title><style>.x{{}} /* cheap */</style>
<section id="start" data-part="mark/master colours/ink colours/paper type/body voice"><h1>{words}</h1></section>
<figure data-part="surfaces/tea-box drawings/clouds pictures/maker"><img alt="The maker at work"><figcaption>{label}</figcaption></figure>"""


def put(folder, name, text):
    target = folder / name
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")


@pytest.fixture
def kitted(brand, edit):
    """A brand whose kit is in order: one page that shows every part."""
    def add(data):
        data["voice"] = {"manner": ["Short sentences"], "never": ["cheap", "số một"], "pairs": [
            {"instead_of": "Best tea in town", "say": "Picked on 3 April at 900 m", "why": "a fact can be checked"},
            {"instead_of": "Buy now", "say": "Opens on Friday", "why": "no pushing"},
            {"instead_of": "Premium", "say": "One leaf grade", "why": "says what it is"}]}
        data["drawings"] = [{"id": "clouds", "file": "drawings/clouds.svg", "kind": "pattern", "job": "Hides fingerprints on the lid", "used_on": ["tea-box"]}]
        data["pictures"] = [{"id": "maker", "file": "pictures/maker.jpg", "shows": "person", "made": "ai", "label": "Picture made with AI", "allowed_by": "The maker, on paper"}]
        data["places"] = {"seen_in": [{"id": "page", "kind": "page", "file": "page/index.html"}]}
    edit(brand, add)
    put(brand, "drawings/clouds.svg", TILE.format(WHOLE))
    put(brand, "pictures/maker.jpg", "a picture")
    put(brand, "box/artwork.svg", TILE.format('<text x="1" y="9">Trà Mây</text>'))
    put(brand, "page/index.html", PAGE.format(words="Picked on 3 April at 900 m", label="Picture made with AI"))
    return brand


def kinds(folder):
    return [(one["kind"], one.get("part") or one.get("text")) for one in kit.check(folder)["findings"]]


def links(folder):
    """The findings about what is linked, without the one about a picture that nobody described."""
    return [one for one in kinds(folder) if one[0] != "picture-nobody-described"]


def test_a_kit_in_order_passes_and_says_how_much_was_seen(kitted):
    result = kit.check(kitted)
    assert result["ok"] and result["parts"] == 8 == result["seen"]["page"] and result["where"]["drawings/clouds"] == {"page": ["figure"]}


@pytest.mark.parametrize("change, expected", [
    (lambda d: d["mark"].update(forms=[{"id": "one-ink", "file": "mark/master.svg", "use": "small"}]), ("no-place", "mark/one-ink")),
    (lambda d: d["pictures"][0].pop("label"), ("ai-not-said", "pictures/maker")),
    (lambda d: d["pictures"][0].pop("allowed_by"), ("person-not-asked", "pictures/maker")),
    (lambda d: d["pictures"][0].update(label="Drawn by a machine"), ("label-not-shown", "pictures/maker")),
    (lambda d: d["voice"]["never"].append("april"), ("refused-words", "april")),
    (lambda d: d.pop("drawings"), ("unknown-part", "drawings/clouds")),
    (lambda d: d["places"].update(left_out=[{"part": "voice", "why": "later"}]), ("left-out-but-shown", "voice")),
])
def test_each_fault_in_the_record_is_named(kitted, edit, change, expected):
    edit(kitted, change)
    assert kinds(kitted) == [expected]


def test_a_part_may_be_left_out_with_a_reason(kitted, edit):
    edit(kitted, lambda d: (d["mark"].update(forms=[{"id": "one-ink", "file": "mark/master.svg", "use": "small"}]),
                            d["places"].update(left_out=[{"part": "mark/one-ink", "why": "only for the stamp"}])))
    assert kit.check(kitted)["ok"]


def test_words_the_brand_refuses_are_found_as_whole_words_in_any_case(kitted):
    voice = rec.load(kitted)["voice"]
    assert words.refused(voice, "Trà SỐ  MỘT, never Cheap.") == ["cheap", "số một"]
    assert words.refused(voice, "Số mộtt cheaper") == [] and words.refused(voice, "The best tea in town!") == ["Best tea in town"]


def test_a_list_counts_like_a_page_and_a_broken_one_says_how_to_write_it(kitted, edit):
    edit(kitted, lambda d: d["places"]["seen_in"].append({"id": "film", "kind": "list", "file": "film/shots.json"}))
    put(kitted, "film/shots.json", json.dumps({"0:04": ["mark/master"], "0:12": ["surfaces/tea-box", "mark/master"]}))
    result = kit.check(kitted)
    assert result["seen"] == {"page": 8, "film": 2} and result["where"]["mark/master"]["film"] == ["0:04", "0:12"]
    put(kitted, "film/shots.json", '["mark/master"]')
    with pytest.raises(kit.KitError, match="not a list of places"):
        kit.check(kitted)


@pytest.mark.parametrize("shapes, expected", [
    (WHOLE, {}),
    ('<circle cx="20" cy="10" r="4" fill="#1a3326"/>', {"left and right": 8.0}),
    ('<circle cx="0" cy="8" r="4" fill="#1a3326"/><circle cx="20" cy="10" r="4" fill="#1a3326"/>', {"left and right": 4.0}),
    ('<rect x="8" y="-3" width="5" height="6" fill="#1a3326"/>', {"top and bottom": 5.0}),
    ('<rect x="0" y="0" width="5" height="20" fill="#1a3326"/>', {}),
    ('<rect x="0" y="4" width="22" height="3" fill="#1a3326"/>', {}),
])
def test_a_pattern_must_join_where_two_copies_meet(tmp_path, shapes, expected):
    put(tmp_path, "tile.svg", TILE.format(shapes))
    found = tiles.seams(tmp_path / "tile.svg")
    assert found.keys() == expected.keys() and all(abs(found[name] - gap) < 0.3 for name, gap in expected.items())


def test_the_seventh_gate_is_asked_for_only_when_there_is_something_to_launch(brand, kitted, edit):
    assert [row["gate"] for row in gates.status(kitted)] == [*gates.GATES, "launch"]
    edit(kitted, lambda d: [d.pop(part, None) for part in gates.SECTIONS["launch"]])
    assert [row["gate"] for row in gates.status(kitted)] == gates.GATES


def test_the_launch_waits_for_the_mark_and_the_colours_but_not_for_the_box(kitted, monkeypatch):
    monkeypatch.setattr(gates, "CHECKS", {**{gate: [] for gate in gates.GATES}, "launch": ["kit"]})
    with pytest.raises(gates.GateError, match="foundation is waiting and comes before launch"):
        gates.approve(kitted, "launch", "Jang", "Đăng đi")
    for gate in gates.GATES[:4]:
        gates.approve(kitted, gate, "Jang", "Duyệt")
    with pytest.raises(gates.GateError, match="kit check has not run"):
        gates.approve(kitted, "launch", "Jang", "Đăng đi")
    checks.run_check(kitted, "kit")
    entry = gates.approve(kitted, "launch", "Jang", "Đăng đi")
    assert {"drawings/clouds.svg", "pictures/maker.jpg", "page/index.html", "checks/kit.json"} == {file["path"] for file in entry["files"]}
    assert [row["state"] for row in gates.status(kitted)] == ["approved"] * 4 + ["waiting", "blocked", "approved"]
    gates.approve(kitted, "packaging", "Jang", "Duyệt hộp")
    assert gates.status(kitted)[-1]["state"] == "approved"
    put(kitted, "page/index.html", "changed")
    assert gates.status(kitted)[-1]["state"] == "changed"


def test_missing_places_hold_back_the_launch_gate_and_nothing_else(kitted, edit):
    edit(kitted, lambda d: (d.pop("places"), d["surfaces"][0].pop("artwork")))
    assert [line.split(" in ")[0] for line in validation._kit(kitted)] == ["kit: not verified: nobody has written yet", f"kit: {SEEN}"] and kit.check(kitted)["ok"]
    assert "places" in " ".join(gates.empty(rec.load(kitted), "launch"))
    edit(kitted, lambda d: (d.update(places={"seen_in": [{"id": "page", "kind": "page", "file": "page/index.html"}]}), d["pictures"][0].pop("label")))
    assert [line.split(",")[0] for line in validation._kit(kitted)] == ["kit: pictures/maker: ai-not-said", f"kit: {SEEN}".split(",")[0]]


def test_a_brand_with_only_a_pack_has_no_kit_to_check(brand, kitted, edit):
    edit(kitted, lambda d: [d.pop(part) for part in ("voice", "drawings", "pictures", "places")])
    assert "kit" not in checks.ready(rec.load(kitted)) and list(validation._kit(kitted)) == []
    with pytest.raises(rec.RecordError, match="nothing beyond the pack yet"):
        checks.run_check(kitted, "kit")


def test_a_surface_may_print_only_some_of_the_colours(brand, edit):
    edit(brand, lambda d: d["surfaces"][0].update(colours=["ink"]))
    assert not rec.problems(rec.load(brand))
    edit(brand, lambda d: d["surfaces"][0].update(colours=["gold"]))
    assert rec.problems(rec.load(brand)) == ["/surfaces/0/colours: no printed colour has the role 'gold'"]


def test_the_mark_in_use_today_stands_first_among_the_ideas(brand, edit, has_rsvg, tmp_path):
    for name in ("old", "new"):
        put(brand, f"ideas/{name}.svg", TILE.format('<rect x="4" y="4" width="12" height="9" fill="#1a3326"/>'))
    edit(brand, lambda d: d.pop("type"))
    edit(brand, lambda d: d.update(today={"mark": "ideas/old.svg", "used_on": ["the shop sign"], "keep": ["the shape"], "leave": ["the thin line"]}))
    made = early.ideas(brand, ["ideas/new.svg"], tmp_path / "out")
    assert [path.name for path in made] == ["ideas-look.png", "old-strangers.png", "new-strangers.png"]


@pytest.mark.parametrize("change, expected", [
    (lambda d: d["drawings"][0].update(used_on=["tea-tin"]), ("unknown-part", "tea-tin")),
    (lambda d: d["places"].update(left_out=[{"part": "mark/gold", "why": "later"}]), ("unknown-part", "mark/gold")),
])
def test_a_name_that_points_at_nothing_is_named(kitted, edit, change, expected):
    edit(kitted, change)
    assert kinds(kitted) == [expected]


@pytest.mark.parametrize("wrapped", ['<template><p data-part="mark/master"></p></template>', '<div hidden><p data-part="mark/master"></p></div>'])
def test_a_part_that_nobody_comes_upon_is_not_seen(kitted, wrapped):
    put(kitted, "page/index.html", PAGE.format(words="Tea", label="Picture made with AI").replace("mark/master ", "") + wrapped)
    assert kinds(kitted) == [("no-place", "mark/master")]


def test_a_refused_word_is_found_through_tags_and_the_label_as_a_whole_word(kitted, edit):
    put(kitted, "page/index.html", PAGE.format(words="<b>Ch</b>eap tea", label="Hai người"))
    edit(kitted, lambda d: d["pictures"][0].update(label="AI"))
    assert kinds(kitted) == [("label-not-shown", "pictures/maker"), ("refused-words", "cheap")]


def table(folder, **more):
    row = {"file": "launch/a.jpg", "for": "a post", "size": {"px": [10, 10], "from": "a page"}, "picture": "pictures/maker.jpg", "words": ["Tea"], "shows": ["mark/master"]}
    post = {"id": "open", "day": 0, "channel": "Instagram", "words": "Open.", "pictures": ["launch/a.jpg"], "needs": ["Stock"], "posted_by": "Jang"}
    put(folder, "launch/launch.json", json.dumps({"facts": [], "pictures": [{**row, **more}], "posts": [post]}))


def test_a_picture_made_with_ai_says_so_in_the_launch_too(kitted, edit):
    edit(kitted, lambda d: d.update(launch="launch/launch.json"))
    table(kitted)
    result = kit.check(kitted)
    assert [(one["kind"], one["place"]) for one in result["findings"]] == [("label-not-shown", "launch/a.jpg")] and result["where"]["pictures/maker"]["launch"] == ["launch/a.jpg"]
    table(kitted, words=["Tea", "Picture made with AI"])
    assert kit.check(kitted)["ok"]


def test_what_nobody_can_measure_is_told(kitted, edit):
    put(kitted, "drawings/clouds.svg", TILE.format('<rect x="0" y="4" width="5" height="8" fill="#1a3326"/>'))
    assert kit.check(kitted)["ok"] and "stops exactly on an edge for 8" in kit.check(kitted)["told"][0]
    put(kitted, "drawings/clouds.png", "a picture")
    edit(kitted, lambda d: (d["drawings"][0].update(file="drawings/clouds.png"), d["places"]["seen_in"].append({"id": "film", "kind": "list", "file": "film.json"})))
    put(kitted, "film.json", json.dumps({"0:04": ["pictures/maker"]}))
    assert [line.split(",")[0].split(";")[0] for line in kit.check(kitted)["told"]] == ["not verified: drawings/clouds is no SVG file", SEEN.split(",")[0].split(";")[0], "not verified: film shows pictures/maker"]


def test_a_whole_pattern_has_nothing_to_tell(kitted):
    assert kit.check(kitted)["told"] == [SEEN]


def test_a_place_or_a_layout_that_cannot_be_read_says_which(kitted, edit):
    (kitted / "page/index.html").write_bytes(b"\xff\xfe")
    with pytest.raises(kit.KitError, match="place page: page/index.html cannot be read"):
        kit.check(kitted)
    put(kitted, "page/index.html", PAGE.format(words="Tea", label="Picture made with AI"))
    edit(kitted, lambda d: d["surfaces"][0].update(layout="box/layout.json"))
    put(kitted, "box/layout.json", "{")
    with pytest.raises(kit.KitError, match="surface tea-box: box/layout.json cannot be read"):
        kit.check(kitted)


def test_two_places_cannot_share_a_name(kitted, edit):
    edit(kitted, lambda d: d["places"]["seen_in"].append({"id": "page", "kind": "list", "file": "a.json"}))
    assert any("is used twice" in line for line in rec.problems(rec.load(kitted)))


def test_a_picture_that_a_list_names_must_exist(kitted, edit):
    edit(kitted, lambda d: d["places"]["seen_in"].append({"id": "shop", "kind": "list", "file": "shop.json"}))
    put(kitted, "shop.json", json.dumps({"goods/shirt.jpg": ["mark/master"], "page 8": ["mark/master"]}))
    assert links(kitted) == [("no-such-file", "goods/shirt.jpg")]
    put(kitted, "goods/shirt.jpg", "a picture")
    assert links(kitted) == []


@pytest.mark.parametrize("line, name", [
    ("film/film.mp4 0:12", "film/film.mp4"), ("book.pdf#page=8", "book.pdf"), ("shop/shirt.webp?v=2", "shop/shirt.webp"), (" shop/turn.gif ", "shop/turn.gif"), ("cut.mov", "cut.mov"),
    ("page 3 of book.pdf", "book.pdf")])
def test_a_line_of_a_list_names_its_file_however_it_is_written(kitted, edit, line, name):
    edit(kitted, lambda d: d["places"]["seen_in"].append({"id": "shop", "kind": "list", "file": "shop.json"}))
    put(kitted, "shop.json", json.dumps({line: ["mark/master"]}))
    assert links(kitted) == [("no-such-file", name)]
    put(kitted, name, "")
    assert links(kitted) == [("no-such-file", name)]                # an empty file shows nothing
    put(kitted, name, "a picture")
    assert links(kitted) == [] and kit.needed(kitted, rec.load(kitted)) == [name]


def test_a_web_address_in_a_list_is_told_and_not_looked_up(kitted, edit):
    edit(kitted, lambda d: d["places"]["seen_in"].append({"id": "shop", "kind": "list", "file": "shop.json"}))
    put(kitted, "shop.json", json.dumps({"https://example.com/shirt.jpg": ["mark/master"]}))
    assert kinds(kitted) == [] and any("https://example.com/shirt.jpg" in line for line in kit.check(kitted)["told"])


def test_a_page_whose_picture_is_gone_is_named(kitted):
    put(kitted, "page/index.html", PAGE.format(words="Tea", label="Picture made with AI").replace("<img ", '<img src="../pictures/gone.jpg?v=2" '))
    assert kinds(kitted) == [("no-such-file", "pictures/gone.jpg")]


@pytest.fixture
def filmed(kitted, edit):
    """The kit with a list that names a film frame, and with the owner's yes to all of it."""
    edit(kitted, lambda d: d["places"]["seen_in"].append({"id": "shop", "kind": "list", "file": "shop.json"}))
    put(kitted, "shop.json", json.dumps({"shop/shirt.jpg": ["mark/master"]}))
    put(kitted, "shop/shirt.jpg", "a picture")
    return kitted


def test_an_approval_covers_the_files_that_a_list_names(filmed, monkeypatch):
    monkeypatch.setattr(gates, "CHECKS", {gate: [] for gate in (*gates.GATES, gates.LAUNCH)})
    owner = rec.load(filmed)["identity"]["owners"][0]
    for gate in (*gates.GATES[:4], gates.LAUNCH):
        gates.approve(filmed, gate, owner, "Yes")
    assert gates.status(filmed)[-1]["state"] == "approved"
    put(filmed, "shop/shirt.jpg", "another picture")
    assert gates.status(filmed)[-1] == {"gate": "launch", "state": "changed", "why": "shop/shirt.jpg changed after approval"}
    (filmed / "shop/shirt.jpg").unlink()
    with pytest.raises(gates.GateError, match="shop/shirt.jpg does not exist"):
        gates.approve(filmed, gates.LAUNCH, owner, "Yes")


def test_a_render_goes_old_when_its_print_its_colour_or_its_place_changes(kitted, edit):
    edit(kitted, lambda d: (d.update(goods=[{"id": "shirt", "object": "A shirt", "kind": "shirt", "use": "Worn at work", "colour": "paper", "prints": [
        {"id": "back", "file": "goods/back.svg", "face": "back", "process": "screen-print", "width_mm": 34, "at": [0, 60], "colours": ["ink"], "where": "Between the shoulders"}]}]),
        d["pictures"].append({"id": "worn", "file": "goods/shirt.jpg", "shows": "goods", "made": "render"})))
    put(kitted, "goods/back.svg", TILE.format(WHOLE))
    put(kitted, "goods/shirt.json", json.dumps({"items": [{"goods": "shirt"}]}))
    picture = Image.new("RGB", (8, 8))

    def sign():
        picture.save(kitted / "goods/shirt.jpg", comment=shots.digest(kitted, kitted / "goods/shirt.json").encode("ascii"))
    picture.save(kitted / "goods/shirt.jpg")
    assert shots.state(kitted, "goods/shirt.jpg") == "not signed" and any("pictures/worn does not carry" in line for line in kit.check(kitted)["told"])
    sign()
    assert shots.state(kitted, "goods/shirt.jpg") == "current"
    for spoil in (lambda: put(kitted, "goods/back.svg", TILE.format(WHOLE.replace("4", "3"))),
                  lambda: edit(kitted, lambda d: d["goods"][0]["prints"][0].update(at=[0, 90])),
                  lambda: edit(kitted, lambda d: next(c for c in d["colours"] if c["role"] == "paper").update(srgb=[0.2, 0.2, 0.2])),
                  lambda: edit(kitted, lambda d: d["goods"][0].update(size={"chest": 640}))):
        sign()
        assert ("old-picture", "pictures/worn") not in kinds(kitted)
        spoil()
        assert ("old-picture", "pictures/worn") in kinds(kitted)
    sign()
    for same in (lambda: edit(kitted, lambda d: d["goods"][0]["prints"][0].update(width_mm=34.0)),
                 lambda: edit(kitted, lambda d: d["goods"][0]["prints"][0].update(id="shoulders")),
                 lambda: edit(kitted, lambda d: d["goods"][0].update(size={"chest": 640, "sleeve": "short"})),
                 lambda: put(kitted, "goods/back.svg", (kitted / "goods/back.svg").read_text().replace("<circle", "<!-- a note --><circle", 1)),
                 lambda: put(kitted, "goods/shirt.json", json.dumps({"items": [{"goods": "shirt"}]}, indent=4))):
        same()
        assert shots.state(kitted, "goods/shirt.jpg") == "current"
    (kitted / "goods/shirt.json").unlink()
    assert shots.state(kitted, "goods/shirt.jpg") == "no scene"


def test_a_colour_that_only_the_scene_names_is_part_of_the_picture(kitted, edit):
    put(kitted, "stage/tea.json", json.dumps({"table": "paper", "items": [{"label": "tea-box"}]}))
    before = shots.digest(kitted, kitted / "stage/tea.json")
    edit(kitted, lambda d: next(c for c in d["colours"] if c["role"] == "ink").update(srgb=[0.3, 0.2, 0.2]))
    assert shots.digest(kitted, kitted / "stage/tea.json") == before
    edit(kitted, lambda d: next(c for c in d["colours"] if c["role"] == "paper").update(srgb=[0.2, 0.2, 0.2]))
    assert shots.digest(kitted, kitted / "stage/tea.json") != before


def test_an_old_picture_is_named_wherever_a_place_shows_it(kitted, edit):
    """It stands in no row of `pictures`; a list or a page leads to it, and that is enough."""
    put(kitted, "stage/tea.json", json.dumps({"items": [{"label": "tea-box"}]}))
    Image.new("RGB", (8, 8)).save(kitted / "stage/tea.jpg", comment=shots.digest(kitted, kitted / "stage/tea.json").encode("ascii"))
    edit(kitted, lambda d: d["places"]["seen_in"].append({"id": "shop", "kind": "list", "file": "shop.json"}))
    put(kitted, "shop.json", json.dumps({"stage/tea.jpg": ["mark/master"]}))
    assert links(kitted) == []
    put(kitted, next(s["artwork"] for s in rec.load(kitted)["surfaces"] if s["id"] == "tea-box"), "another artwork")
    assert links(kitted) == [("old-picture", "stage/tea.jpg")]
    put(kitted, "shop.json", "{}")
    put(kitted, "page/index.html", PAGE.format(words="Tea", label="Picture made with AI").replace("<img ", '<img srcset="../stage/tea.jpg 2x" '))
    assert links(kitted) == [("old-picture", "stage/tea.jpg")]


AI = '<img src="../pictures/maker.jpg">'


def second(kitted, edit, html, kind="page"):
    """A second place, which names no part."""
    name = "shop.json" if kind == "list" else "page/shop.html"
    edit(kitted, lambda d: d["places"]["seen_in"].append({"id": "shop", "kind": kind, "file": name}))
    put(kitted, name, html)


@pytest.mark.parametrize("loads", [AI, '<picture><source srcset="../pictures/maker.jpg 2x"></picture>', '<video poster="../pictures/maker.jpg"></video>',
                                   '<div style="background:url(../pictures/maker.jpg)"></div>', "<style>.a{background:url('/pictures/maker.jpg')}</style>",
                                   '<link rel="stylesheet" href="shop.css">', '<img src="card.svg">'])
def test_a_page_shows_a_picture_that_it_loads_whether_or_not_it_says_so(kitted, edit, loads):
    put(kitted, "page/shop.css", "body{background:url(../pictures/maker.jpg)}")
    put(kitted, "page/card.svg", '<svg xmlns="http://www.w3.org/2000/svg"><image href="../pictures/maker.jpg"/></svg>')
    second(kitted, edit, loads)
    assert [(one["kind"], one["place"]) for one in kit.check(kitted)["findings"]] == [("label-not-shown", "shop")]
    put(kitted, "page/shop.html", loads + "<p>Picture made with AI</p>")
    assert kinds(kitted) == []


@pytest.mark.parametrize("unseen", ['<a href="../pictures/maker.jpg">full size</a>', '<a href="index.html">back</a>', f"<template>{AI}</template>", f"<div hidden>{AI}</div>",
                                    "<p>pictures/maker.jpg</p>"])
def test_a_page_does_not_show_what_nobody_comes_upon(kitted, edit, unseen):
    second(kitted, edit, unseen)
    assert kinds(kitted) == []


def test_a_picture_that_is_loaded_needs_no_data_part_and_cannot_be_left_out(kitted, edit):
    put(kitted, "page/index.html", PAGE.format(words="Tea", label="Picture made with AI").replace(" pictures/maker", "").replace("<img ", '<img src="../pictures/maker.jpg" '))
    assert kinds(kitted) == []
    edit(kitted, lambda d: d["places"].update(left_out=[{"part": "pictures/maker", "why": "later"}]))
    assert kinds(kitted) == [("left-out-but-shown", "pictures/maker")]


@pytest.mark.parametrize("kind, text", [("page", '<img src="../pics/an.jpg">'), ("list", '{"pics/an.jpg": ["mark/master"]}')])
def test_a_picture_that_the_record_does_not_know_is_named_and_has_a_way_out(kitted, edit, kind, text):
    put(kitted, "pics/an.jpg", "a picture")
    second(kitted, edit, text, kind)
    assert kinds(kitted) == [("picture-nobody-described", "pics/an.jpg")]
    edit(kitted, lambda d: d["drawings"].append({"id": "grain", "file": "pics/an.jpg", "kind": "drawing", "job": "The grain of the paper", "used_on": ["shop"]}))
    assert kinds(kitted) == []
    edit(kitted, lambda d: (d["drawings"].pop(), d["pictures"].append({"id": "an", "file": "pics/an.jpg", "shows": "person", "made": "camera"})))
    assert kinds(kitted) == [("person-not-asked", "pictures/an")]


def test_what_the_brand_made_itself_is_known(kitted, edit):
    Image.new("RGB", (8, 8)).save(kitted / "drawings/card.png")
    put(kitted, "drawings/card.svg", TILE.format(""))
    put(kitted, "stage/tea.json", json.dumps({"items": [{"label": "tea-box"}]}))
    put(kitted, "stage/tea.jpg", "a picture")
    edit(kitted, lambda d: d.update(motion={"films": [{"id": "film", "file": "film/film.mp4"}]}))
    put(kitted, "film/film.jpg", "its poster")
    second(kitted, edit, '<img src="../drawings/card.png"><img src="../stage/tea.jpg"><video poster="../film/film.jpg"></video>')
    assert "picture-nobody-described" not in dict(kinds(kitted))


def test_a_copy_of_the_brand_still_knows_what_the_brand_made(kitted, edit):
    """A copy carries what people see and no scene: a signed render says itself what it is, and a drawn picture brings its drawing along."""
    Image.new("RGB", (8, 8)).save(kitted / "drawings/render.jpg", comment=b"0123456789abcdef" * 4)
    Image.new("RGB", (8, 8)).save(kitted / "drawings/post.png")
    put(kitted, "drawings/post.svg", TILE.format(""))
    edit(kitted, lambda d: d.update(launch="launch/launch.json"))
    table(kitted)
    put(kitted, "launch/a.jpg", "a picture")
    rows = json.loads((kitted / "launch/launch.json").read_text(encoding="utf-8"))
    rows["posts"][0]["pictures"].append("drawings/post.png")
    put(kitted, "launch/launch.json", json.dumps(rows))
    second(kitted, edit, '<img src="../drawings/render.jpg">')
    assert "picture-nobody-described" not in dict(kinds(kitted))
    assert "drawings/post.svg" in kit.needed(kitted, rec.load(kitted))             # though only a post carries that picture


def test_a_described_picture_without_a_file_is_named(kitted):
    (kitted / "pictures/maker.jpg").unlink()
    assert kinds(kitted) == [("no-such-file", "pictures/maker.jpg")]


def test_a_finished_launch_picture_on_a_page_still_needs_the_words_of_its_photo(kitted, edit):
    edit(kitted, lambda d: d.update(launch="launch/launch.json"))
    table(kitted, words=["Tea"])
    rows = json.loads((kitted / "launch/launch.json").read_text(encoding="utf-8"))
    rows["posts"][0]["words"] = "Open. Picture made with AI"
    put(kitted, "launch/launch.json", json.dumps(rows))
    put(kitted, "launch/a.jpg", "a picture")
    second(kitted, edit, '<img src="../launch/a.jpg">')
    assert [(one["kind"], one["place"]) for one in kit.check(kitted)["findings"]] == [("label-not-shown", "shop")]
    table(kitted, words=["Tea", "Picture made with AI"])
    assert kinds(kitted) == []


def test_words_drawn_in_artwork_without_a_layout_are_read_or_said_to_be_unread(kitted, edit):
    assert not [line for line in kit.check(kitted)["told"] if "tea-box" in line]
    edit(kitted, lambda d: d["surfaces"][0].update(layout="box/layout.json"))
    put(kitted, "box/layout.json", json.dumps({"items": []}))                      # a layout that sets no words has been read
    assert not [line for line in kit.check(kitted)["told"] if "tea-box" in line]
    edit(kitted, lambda d: d["surfaces"][0].pop("layout"))
    put(kitted, "box/artwork.svg", TILE.format('<text x="1" y="9">A <tspan>cheap</tspan> tea</text>'))
    assert kinds(kitted) == [("refused-words", "cheap")]
    put(kitted, "box/artwork.svg", TILE.format(WHOLE))
    assert kinds(kitted) == [] and [line for line in kit.check(kitted)["told"] if "tea-box" in line] == [
        "not verified: nobody read the words on tea-box: there is no layout and the artwork holds no live text; read it for what the brand never writes"]


def test_a_mark_that_is_a_picture_file_is_known(kitted, edit):
    for name in ("master.png", "white.png"):
        put(kitted, f"mark/{name}", "a picture")
    edit(kitted, lambda d: (d["mark"].update(forms=[{"id": "white", "file": "mark/white.png", "use": "on dark"}]), d.update(today={"mark": "mark/master.png", "used_on": ["the sign"], "keep": ["x"], "leave": ["y"]})))
    second(kitted, edit, '<img src="../mark/white.png" data-part="mark/white"><img src="../mark/master.png">')
    assert kinds(kitted) == []


def test_the_receipt_goes_old_when_the_words_in_an_artwork_change(kitted):
    checks.run_check(kitted, "kit")
    art = next(one["artwork"] for one in rec.load(kitted)["surfaces"] if "artwork" in one)
    put(kitted, art, TILE.format('<text x="1" y="9">số một</text>'))
    with pytest.raises(gates.GateError, match="older than the files"):
        gates._require_receipt(kitted, rec.load(kitted), "kit")


@pytest.mark.parametrize("where", ['<img alt="Picture made with AI" src="../pictures/maker.jpg">', '<meta name="description" content="Picture made with AI">', "<title>Picture made with AI</title>",
                                   '<p style="color:red; display: none">Picture <b>made with AI</b></p>', '<p style="visibility:hidden">Picture made with AI</p>'])
def test_a_label_that_nobody_sees_is_not_shown(kitted, where):
    put(kitted, "page/index.html", PAGE.format(words="Tea", label="") + where)
    assert kinds(kitted) == [("label-not-shown", "pictures/maker")]


@pytest.mark.parametrize("where", ['<img alt="Cheap tea">', '<meta name="description" content="Cheap tea">', "<title>Cheap tea</title>"])
def test_a_refused_word_is_found_where_only_a_machine_reads_it(kitted, where):
    put(kitted, "page/index.html", PAGE.format(words="Tea", label="Picture made with AI") + where)
    assert kinds(kitted) == [("refused-words", "cheap")]


@pytest.mark.parametrize("body", ['<script>const all = ["../pictures/guest.jpg"]</script>', '<img data-src="../pictures/guest.jpg">', '<iframe src="more.html"></iframe>'])
def test_a_picture_that_a_page_leads_to_and_does_not_load_itself_is_told(kitted, body):
    put(kitted, "pictures/guest.jpg", "a picture")
    put(kitted, "page/more.html", '<img src="../pictures/guest.jpg">')
    put(kitted, "page/index.html", PAGE.format(words="Tea", label="Picture made with AI") + body)
    result = kit.check(kitted)
    assert result["findings"] == [] or body.startswith("<iframe")
    assert any(line.startswith("not verified: page/index.html leads to pictures/guest.jpg") for line in result["told"])


@pytest.mark.parametrize("name", ["menu.docx", "prices.xlsx", "plan.pptx"])
def test_a_document_that_is_gone_is_found(kitted, name):
    put(kitted, "page/index.html", PAGE.format(words="Tea", label="Picture made with AI") + f'<a href="{name}">read</a>')
    assert kinds(kitted) == [("no-such-file", f"page/{name}")]


@pytest.mark.parametrize("good", ['<a href="mailto:a@b.vn?subject=menu.docx">write</a>', '<a href="mailto:a@b.vn?subject=the%20menu.docx">write</a>', '<meta name="description" content="Trà/cà phê, xem robots.txt">'])
def test_a_document_that_is_only_spoken_of_is_no_link(kitted, good):
    put(kitted, "page/index.html", PAGE.format(words="Tea", label="Picture made with AI") + good)
    assert kinds(kitted) == []


@pytest.mark.parametrize("tag", ['<meta property="og:image" content="../web/big cup.jpg">', '<meta name="twitter:image" content="../web/cup.jpg">', '<meta http-equiv="refresh" content="3; url=../web/cup.html">'])
def test_an_address_in_the_head_of_a_page_must_exist(kitted, tag):
    put(kitted, "page/index.html", PAGE.format(words="Tea", label="Picture made with AI") + tag)
    assert [kind for kind, _ in kinds(kitted)] == ["no-such-file"]
