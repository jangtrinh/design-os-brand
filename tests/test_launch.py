"""The launch table: the pictures are made from it, and each planted fault is named."""
import json
import shutil
from pathlib import Path

import pytest
from PIL import Image

from design_os_brand import checks, gates, kit, launch, limits, record as rec

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def studio(monkeypatch, has_rsvg):
    monkeypatch.syspath_prepend(str(ROOT / "studio"))
    import importlib.util
    made = []
    for name in ("launch", "calendar_page"):
        spec = importlib.util.spec_from_file_location(f"studio_{name}", ROOT / f"studio/{name}.py")
        made.append(importlib.util.module_from_spec(spec))
        spec.loader.exec_module(made[-1])
    return made


def rows(brand, change=None):
    path = brand / "launch/launch.json"
    table = json.loads(path.read_text(encoding="utf-8"))
    if change:
        change(table)
        path.write_text(json.dumps(table, ensure_ascii=False), encoding="utf-8")
    return table


def make(studio, brand):
    data = rec.load(brand)
    made = {row["file"]: studio[0].make(brand, row) for row in launch.table(brand, data)["pictures"]}
    (brand / "launch/made.json").write_text(json.dumps(made), encoding="utf-8")


@pytest.fixture
def ready(brand, edit, studio):
    """A brand with one Story over a calm photo and two posts, made as the studio makes them."""
    (brand / "launch").mkdir()
    (brand / "mark/master.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 30 10"><path d="M0 0H30V10H0Z" fill="#1a3326"/></svg>', encoding="utf-8")
    for face in rec.load(brand)["type"]:
        shutil.copy(ROOT / "examples/lung-deo/fonts/NationalPark-Bold.ttf", brand / face["file"])
    Image.new("RGB", (1440, 2560), "#e8e4d8").save(brand / "launch/photo.jpg")
    ink = next(one["role"] for one in rec.load(brand)["colours"] if sum(one["srgb"]) < 1)
    (brand / "launch/launch.json").write_text(json.dumps({
        "facts": [{"says": "50 g", "from": "the label"}],
        "pictures": [{"file": "launch/story.png", "for": "the first Story", "size": {"limit": "instagram-story-ad"}, "layout": "over", "picture": "launch/photo.jpg",
                      "words": ["Tea is up", "One box holds 50 g."], "ink": ink, "shows": ["mark/master"]}],
        "posts": [{"id": "soon", "day": -7, "channel": "Instagram", "words": "In a week.", "pictures": ["launch/story.png"], "needs": ["A sample in hand"], "posted_by": "An"},
                  {"id": "open", "day": 0, "channel": "Instagram", "words": "Open now at [PLACE].", "pictures": ["launch/story.png"], "needs": ["Stock is counted"], "posted_by": "An",
                   "met": {"who": "An", "on": "2026-12-20", "words": "Counted, 40 boxes"}}]}), encoding="utf-8")
    edit(brand, lambda data: data.update(launch="launch/launch.json"))
    make(studio, brand)
    return brand


def kinds(brand):
    return [one["kind"] for one in launch.check(brand)["findings"]]


def test_a_table_in_order_makes_its_picture_at_the_sourced_size(ready):
    result = launch.check(ready)
    assert result["ok"], result["findings"]
    assert Image.open(ready / "launch/story.png").size == (1440, 2560)
    assert result["measured"]["launch/story.png"]["smallest_words_px_on_a_phone"] > 10


def test_a_post_waits_for_its_condition_and_for_each_blank(ready):
    result = launch.check(ready)
    assert result["waiting"] == {"soon": ["A sample in hand"], "open": ["blank [PLACE]"]} and result["may_go_out"] == []
    rows(ready, lambda t: (t["posts"][1].update(words="Open now."), t.update(day="2027-01-08")))
    result = launch.check(ready)
    assert result["may_go_out"] == ["open"] and result["days"] == {"soon": "2027-01-01", "open": "2027-01-08"}


@pytest.mark.parametrize("change, kind", [
    (lambda t: t["pictures"][0].update(words=["Tea is here"]), "old-picture"),
    (lambda t: t["pictures"].append({**t["pictures"][0], "file": "launch/other.png"}), "not-made"),
    (lambda t: t["posts"][0].update(words="In a week, 60 g."), "number-without-source"),
    (lambda t: t["posts"][0].update(pictures=["launch/none.png"]), "no-picture"),
    (lambda t: t["pictures"][0].update(picture="launch/none.jpg"), "cannot-be-made"),
    (lambda t: t["pictures"][0].update(ink="gold"), "cannot-be-made"),
])
def test_each_fault_in_the_table_is_named(ready, change, kind):
    rows(ready, change)
    assert kinds(ready) == [kind]


@pytest.mark.parametrize("change, kind", [
    (lambda t: t["pictures"][0].update(shows=["surfaces/nothing"]), "unknown-part"),
    (lambda t: t["pictures"][0].update(words=["Tea at [PLACE]"]), "blank-in-picture"),
    (lambda t: t["pictures"][0].update(picture="launch/small.jpg"), "soft-picture"),
    (lambda t: t["pictures"][0].update(picture="launch/dark.jpg"), "contrast"),
    (lambda t: t["pictures"][0].update(size={"px": [1440, 2560], "from": "a page, 2026-12-25", "safe": [0.45, 0, 0.45, 0]}), "outside-the-safe-area"),
])
def test_each_fault_in_a_made_picture_is_named(ready, studio, change, kind):
    Image.new("RGB", (720, 1280), "#e8e4d8").save(ready / "launch/small.jpg")
    Image.new("RGB", (1440, 2560), "#202020").save(ready / "launch/dark.jpg")
    rows(ready, change)
    make(studio, ready)
    assert set(kinds(ready)) == {kind}


def test_a_picture_edited_by_hand_and_a_wrong_size_are_named(ready):
    file, note = ready / "launch/story.png", ready / "launch/made.json"
    Image.open(file).resize((720, 1280)).save(file)
    assert kinds(ready) == ["changed-by-hand"]
    made = json.loads(note.read_text(encoding="utf-8"))
    made["launch/story.png"]["sha256"] = rec.digest(file)
    note.write_text(json.dumps(made), encoding="utf-8")
    assert kinds(ready) == ["wrong-size"]


def test_a_word_the_brand_refuses_is_found_in_a_post(ready, edit):
    pair = {"instead_of": "Buy", "say": "Open", "why": "calm"}
    edit(ready, lambda data: data.update(voice={"manner": ["Short"], "never": ["in a week"], "pairs": [pair] * 3}))
    assert "refused-words" in kinds(ready)


def test_the_safe_area_comes_from_the_channel_and_a_row_can_only_ask_for_more(brand):
    story = {"file": "a.png", "size": {"limit": "instagram-story-ad"}}
    assert launch.size_of(story)["safe"] == [float(limits.table()[f"picture-instagram-story-ad-safe-{side}"]["value"]) / 100 for side in ("top", "side", "bottom", "side")]
    assert launch.size_of({**story, "size": {**story["size"], "safe": [0, 0.2, 0, 0]}})["safe"][:2] == [0.14, 0.2]


@pytest.mark.parametrize("size, words", [({"limit": "no-such-app"}, "no sourced size called no-such-app"), ({"px": [10, 10]}, "`px` with `from`")])
def test_a_size_without_a_source_is_refused(size, words):
    with pytest.raises(launch.LaunchError, match=words):
        launch.size_of({"file": "a.png", "size": size})


def test_the_launch_gate_waits_for_the_check_and_opens_again_when_a_word_changes(ready):
    assert gates.checks_of(rec.load(ready), "launch") == ["kit", "launch"]
    checks.run_check(ready, "launch")
    data = rec.load(ready)
    gates._require_receipt(ready, data, "launch")
    rows(ready, lambda t: t["posts"][0].update(words="In a few days."))
    with pytest.raises(gates.GateError, match="older than the files"):
        gates._require_receipt(ready, data, "launch")


def test_what_a_launch_picture_shows_counts_as_seen(ready):
    result = kit.check(ready)
    assert result["seen"] == {"launch": 1} and "mark/master" not in [one.get("part") for one in result["findings"]]


def test_a_template_keeps_live_words_and_a_hidden_safe_area(ready, studio):
    drawn = studio[0].template(ready, rows(ready)["pictures"][0])
    assert ">Tea is up</text>" in drawn and '<g id="Safe-area" display="none">' in drawn and 'id="Picture"' in drawn and 'id="Mark"' in drawn


def test_the_calendar_shows_what_is_open_and_never_says_a_condition_is_met(ready, studio, tmp_path):
    drawn = studio[1].page(ready, tmp_path / "calendar.html")
    assert "<mark>[PLACE]</mark>" in drawn and "A sample in hand" in drawn and "Counted, 40 boxes" in drawn
    assert drawn.index('id="soon"') < drawn.index('id="open"')
