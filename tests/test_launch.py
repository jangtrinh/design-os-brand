"""The launch table: the pictures are made from it, and each planted fault is named."""
import json
import shutil
import subprocess
import sys
from datetime import date, timedelta
from pathlib import Path

import pytest
from PIL import Image

from design_os_brand import checks, cli, gates, kit, launch, launch_check, limits, record as rec, validation, words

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
    made = {row["file"]: studio[0].make(brand, row, launch.made(brand, data)) for row in launch.table(brand, data)["pictures"]}
    (brand / "launch/made.json").write_text(json.dumps(made), encoding="utf-8")


@pytest.fixture
def ready(brand, edit, studio):
    """A brand with one Story over a calm photo and two posts, made as the studio makes them."""
    (brand / "launch").mkdir()
    (brand / "mark/master.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 30 10"><path d="M0 0H30V10H0Z" fill="#1a3326"/></svg>', encoding="utf-8")
    for face in rec.load(brand)["type"]:
        shutil.copy(ROOT / "fonts/ngay-ngan/ttf/NgayNgan-Regular.ttf", brand / face["file"])
    for name, colour, size in (("photo", "#e8e4d8", (1440, 2560)), ("small", "#e8e4d8", (720, 1280)), ("dark", "#202020", (1440, 2560))):
        Image.new("RGB", size, colour).save(brand / f"launch/{name}.jpg")
    ink = next(one["role"] for one in rec.load(brand)["colours"] if sum(one["srgb"]) < 1)
    (brand / "launch/launch.json").write_text(json.dumps({
        "facts": [{"says": "50 g", "from": "the label"}],
        "pictures": [{"file": "launch/story.png", "for": "the first Story", "size": {"limit": "instagram-story-ad"}, "layout": "over", "picture": "launch/photo.jpg",
                      "words": ["Tea is up", "One box holds 50 g."], "ink": ink, "shows": ["mark/master"]}],
        "posts": [{"id": "soon", "day": -7, "channel": "Instagram", "words": "In a week.", "pictures": ["launch/story.png"], "needs": ["A sample in hand"], "posted_by": "An"},
                  {"id": "open", "day": 0, "channel": "Instagram", "words": "Open now at [PLACE].", "pictures": ["launch/story.png"], "needs": ["Stock is counted"], "posted_by": "An",
                   "met": {"who": "An", "on": "2026-12-20", "words": "Counted, 40 boxes", "needs": ["Stock is counted"]}}]}), encoding="utf-8")
    edit(brand, lambda data: data.update(launch="launch/launch.json", pictures=[
        {"id": name, "file": f"launch/{name}.jpg", "shows": "goods", "made": "camera"} for name in ("photo", "small", "dark")]))
    make(studio, brand)
    return brand


def kinds(brand):
    return [one["kind"] for one in launch_check.check(brand)["findings"]]


def test_a_table_in_order_makes_its_picture_at_the_sourced_size(ready):
    result = launch_check.check(ready)
    assert result["ok"], result["findings"]
    assert Image.open(ready / "launch/story.png").size == (1440, 2560)
    assert result["measured"]["launch/story.png"]["smallest_words_px_on_a_phone"] > 10


def test_a_mark_written_with_other_quotes_is_the_same_mark(ready, studio):
    before = (ready / "launch/story.png").read_bytes()
    mark = ready / "mark/master.svg"
    mark.write_text(mark.read_text(encoding="utf-8").replace('viewBox="0 0 30 10"', "viewBox='0,0,30,10'"), encoding="utf-8")
    make(studio, ready)
    assert kinds(ready) == [] and Image.open(ready / "launch/story.png").tobytes() == Image.open(__import__("io").BytesIO(before)).tobytes()


def test_a_post_waits_for_its_condition_and_for_each_blank(ready):
    result = launch_check.check(ready)
    assert result["waiting"] == {"soon": ["A sample in hand"], "open": ["blank [PLACE]"]} and result["nothing_open"] == []
    rows(ready, lambda t: (t["posts"][1].update(words="Open now."), t.update(day="2027-01-08")))
    result = launch_check.check(ready)
    assert result["nothing_open"] == ["open"] and result["days"] == {"soon": "2027-01-01", "open": "2027-01-08"}


@pytest.mark.parametrize("change, kind", [
    (lambda t: t["pictures"][0].update(words=["Tea is here"]), "old-picture"),
    (lambda t: t["pictures"].append({**t["pictures"][0], "file": "launch/other.png"}), "not-made"),
    (lambda t: t["posts"][0].update(words="In a week, 60 g."), "number-without-source"),
    (lambda t: t["posts"][0].update(pictures=["launch/none.png"]), "no-picture"),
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
    rows(ready, change)
    make(studio, ready)
    assert set(kinds(ready)) == {kind}


def test_a_picture_edited_by_hand_and_a_wrong_size_are_named(ready):
    file, note = ready / "launch/story.png", ready / "launch/made.json"
    Image.open(file).resize((720, 1280)).save(file)
    assert kinds(ready) == ["changed-by-hand"]
    made = json.loads(note.read_text(encoding="utf-8"))
    made["launch/story.png"]["sha256"] = rec.digest(file)
    made["launch/story.png"]["seal"] = launch.seal(made["launch/story.png"])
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
    assert result["seen"] == {"launch": 2} and "mark/master" not in [one.get("part") for one in result["findings"]]


def test_a_template_keeps_live_words_and_a_hidden_safe_area(ready, studio):
    drawn = studio[0].template(ready, rows(ready)["pictures"][0])
    assert ">Tea is up</text>" in drawn and '<g id="Safe-area" display="none">' in drawn and 'id="Picture"' in drawn and 'id="Mark"' in drawn


def test_the_calendar_shows_what_is_open_and_never_says_a_condition_is_met(ready, studio, tmp_path):
    drawn = studio[1].page(ready, tmp_path / "calendar.html")
    assert "<mark>[PLACE]</mark>" in drawn and "A sample in hand" in drawn and "Counted, 40 boxes" in drawn
    assert drawn.index('id="soon"') < drawn.index('id="open"')


def banner(table, **more):
    row = table["pictures"][0]
    row.pop("picture")
    row.update(size={"limit": "youtube-banner"}, ground="paper", **more)


def put(brand, name, colour, size=(1440, 2560)):
    Image.new("RGB", size, colour).save(brand / name)


@pytest.mark.parametrize("change, kind", [
    (lambda t: t["posts"][0].update(words="In a week, 50 % off."), "number-without-source"),
    (lambda t: t["posts"][0].update(words="In a week, for the first 50 people."), "number-without-source"),
    (lambda t: t["facts"].append({"says": "60 g", "from": "[SOURCE]"}), "blank-in-a-fact"),
    (lambda t: t["posts"][0].update(pictures=["brand.json"]), "not-a-picture"),
    (lambda t: t["posts"][1]["met"].update(who="The agent"), "nobody-we-know"),
    (lambda t: t["posts"][1].update(needs=["Stock is counted twice"]), "met-something-else"),
    (lambda t: t["pictures"][0].update(picture="launch/none.jpg"), "cannot-be-made"),
    (lambda t: t["pictures"][0].update(picture="launch/launch.json"), "cannot-be-made"),
    (lambda t: t["pictures"][0].update(mark_form="white"), "cannot-be-made"),
])
def test_a_fault_that_looks_fine_is_named(ready, change, kind):
    rows(ready, change)
    assert kind in kinds(ready)


@pytest.mark.parametrize("change, words", [
    (lambda t: t["pictures"][0].update(file="launch/photo.jpg"), "is also a source"),
    (lambda t: t["pictures"][0].update(file="mark/../launch/photo.jpg"), "."),
    (lambda t: t["pictures"][0].update(file="brand.json"), "."),
    (lambda t: t["pictures"][0].update(file="mark/master.svg"), "."),
    (lambda t: t.update(day="2026-02-30"), "not a day of the calendar"),
    (lambda t: t["posts"][0].update(day=10 ** 12), "."),
    (lambda t: t["posts"][1]["met"].update(on="yesterday"), "."),
    (lambda t: t["posts"][1]["met"].update(words="\u200b"), "nobody can read this"),
    (lambda t: t["posts"][1]["met"].pop("needs"), "needs"),
])
def test_a_table_that_would_do_harm_is_refused(ready, change, words):
    rows(ready, change)
    with pytest.raises(launch.LaunchError, match=words):
        launch.table(ready)


def test_a_table_that_cannot_be_read_says_so(ready):
    path = ready / "launch/launch.json"
    whole = path.read_text(encoding="utf-8")
    path.write_text(whole.replace('"posts"', '"posts": [], "posts"'), encoding="utf-8")
    with pytest.raises(launch.LaunchError, match="written twice"):
        launch.table(ready)
    path.write_bytes(b"\xff\xfe{}")
    with pytest.raises(launch.LaunchError, match="cannot be read"):
        launch.table(ready)
    path.write_text(whole, encoding="utf-8")
    (ready / "launch/made.json").write_text("{", encoding="utf-8")
    assert kinds(ready) == ["not-made"]


@pytest.mark.parametrize("change, kind", [
    (lambda t: t["pictures"][0].update(mark_share=0.05), "small-mark"),
    (lambda t: t["pictures"][0].update(picture="launch/dark.jpg", ink="paper"), "contrast"),
    (lambda t: banner(t), "outside-the-safe-area"),
    (lambda t: banner(t, mark="none", big=0.08, words=["Tea is up"]), None),
])
def test_the_mark_is_large_enough_and_can_be_seen(ready, edit, studio, change, kind):
    edit(ready, lambda data: data["mark"].update(min_width_px=100))
    rows(ready, change)
    make(studio, ready)
    assert set(kinds(ready)) == ({kind} if kind else set())


def test_a_form_of_the_mark_can_stand_where_the_master_cannot_be_seen(ready, edit, studio):
    (ready / "mark/white.svg").write_text((ready / "mark/master.svg").read_text(encoding="utf-8").replace("#1a3326", "#ffffff"), encoding="utf-8")
    edit(ready, lambda data: data["mark"].update(forms=[{"id": "white", "file": "mark/white.svg", "use": "on dark photos"}]))
    rows(ready, lambda t: t["pictures"][0].update(picture="launch/dark.jpg", ink="paper", mark_form="white"))
    make(studio, ready)
    assert kinds(ready) == []


def test_a_list_without_the_words_or_the_mark_does_not_pass(ready):
    note = ready / "launch/made.json"
    for drop in (lambda one: "size" in one, lambda one: "size" not in one):
        made = json.loads(note.read_text(encoding="utf-8"))
        whole = made["launch/story.png"]["boxes"]
        made["launch/story.png"]["boxes"] = [one for one in whole if not drop(one)]
        note.write_text(json.dumps(made), encoding="utf-8")
        assert kinds(ready) == ["changed-by-hand"]
        made["launch/story.png"]["boxes"] = whole
        note.write_text(json.dumps(made), encoding="utf-8")


def test_a_photo_must_be_described_and_a_size_without_a_free_area_is_told(ready, edit, studio):
    edit(ready, lambda data: data.pop("pictures"))
    assert kinds(ready) == ["picture-nobody-described"]
    rows(ready, lambda t: t["pictures"][0].update(size={"px": [1440, 2560], "from": "a page, 2026-12-25"}))
    make(studio, ready)
    assert any(line.startswith("not verified: launch/story.png, no source") for line in launch_check.check(ready)["told"])


def test_the_maker_never_writes_over_a_file_of_somebody_else(ready, studio):
    put(ready, "launch/mine.png", "#ffffff")
    rows(ready, lambda t: t["pictures"][0].update(file="launch/mine.png"))
    before = (ready / "launch/mine.png").read_bytes()
    with pytest.raises(launch.LaunchError, match="did not make it"):
        make(studio, ready)
    assert (ready / "launch/mine.png").read_bytes() == before


@pytest.mark.parametrize("crop", [[0, 0, 0], [0.5, 0, 1], [0, 1, 1]])
def test_a_crop_that_leaves_the_photo_is_refused_and_never_stretched(ready, studio, crop):
    rows(ready, lambda t: t["pictures"][0].update(crop=crop))
    with pytest.raises(rec.RecordError, match="leaves the picture"):
        make(studio, ready)


def test_numbers_as_words_and_open_posts_are_told_on_the_command_line(ready, edit, capsys):
    edit(ready, lambda data: data["surfaces"][0].pop("artwork"))
    rows(ready, lambda t: t["posts"][0].update(words="Half the price, in a week."))
    assert cli.main(["-C", str(ready), "launch"]) == 0
    said = capsys.readouterr().out
    assert "soon waits for: A sample in hand" in said and "written as `half`" in said and "on a phone the smallest words are" in said
    assert "post soon waits for: A sample in hand" in validation.open_lines(ready)


def approved(brand, monkeypatch):
    monkeypatch.setattr(gates, "CHECKS", {**{gate: [] for gate in gates.GATES}, "launch": ["kit", "launch"]})
    owner = rec.load(brand)["identity"]["owners"][0]
    for gate in gates.GATES[:4]:
        gates.approve(brand, gate, owner, "Yes")
    for name in ("kit", "launch"):
        checks.run_check(brand, name)
    gates.approve(brand, "launch", owner, "Show it")


@pytest.fixture
def shown(ready, edit, monkeypatch):
    """The brand after the owner has seen and approved the launch."""
    known = kit.parts(rec.load(ready))
    edit(ready, lambda data: data.update(places={"seen_in": [{"id": "film", "kind": "list", "file": "launch/film.json"}]}))
    (ready / "launch/film.json").write_text(json.dumps({"0:01": known}), encoding="utf-8")
    approved(ready, monkeypatch)
    return ready


def state(brand):
    return gates.status(brand)[-1]["state"]


@pytest.mark.parametrize("name", ["launch/photo.jpg", "launch/story.png", "launch/made.json"])
def test_an_approved_launch_opens_again_when_a_picture_is_swapped(shown, name):
    assert state(shown) == "approved"
    (shown / name).write_bytes((shown / name).read_bytes() + b" ")
    assert state(shown) == "changed"


def test_an_approved_launch_stays_approved_while_people_confirm_one_post_after_the_other(shown):
    rows(shown, lambda t: t["posts"][0].update(met={"who": "An", "on": "2026-12-20", "words": "I hold it", "needs": ["A sample in hand"]}))
    checks.run_check(shown, "launch")
    assert state(shown) == "approved"
    rows(shown, lambda t: t["posts"][0].update(words="In a few days."))
    assert state(shown) == "changed"


def test_a_post_is_ready_only_without_faults_and_with_the_owners_yes(shown, studio, tmp_path):
    ready = lambda: [name for name, why in launch_check.held(shown) if not any(why.values())]           # noqa: E731
    assert ready() == []
    rows(shown, lambda t: t["posts"][0].update(met={"who": "An", "on": "2026-12-20", "words": "I hold it", "needs": ["A sample in hand"]}))
    assert ready() == ["soon"]
    drawn = studio[1].page(shown, tmp_path / "calendar.html")
    assert drawn.count("<b>Đăng được</b>") == 1
    put(shown, "launch/story.png", "#ffffff")
    assert ready() == [] and [bool(why["faults"]) and why["gate"] for _, why in launch_check.held(shown)] == ["changed"] * 2
    assert "Đăng được" not in studio[1].page(shown, tmp_path / "calendar.html")


def test_a_brand_with_only_a_voice_still_gets_its_print_files(brand, edit):
    pair = {"instead_of": "Buy", "say": "Open", "why": "calm"}
    edit(brand, lambda data: data.update(voice={"manner": ["Short"], "never": ["cheap"], "pairs": [pair] * 3}))
    (brand / "box/artwork.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 9 9"><text>Tea</text></svg>', encoding="utf-8")
    result = kit.check(brand)
    assert result["ok"] and result["told"] == ["not verified: nobody has written yet in `places` where people see each part of the kit; the `launch` gate waits for it"]
    assert "places" in " ".join(gates.empty(rec.load(brand), "launch"))


@pytest.mark.parametrize("text, phrase, found", [
    ("Hai người", "AI", False), ("Ảnh làm bằng AI.", "ảnh làm bằng ai", True), ("sản phẩm đẳng-cấp", "đẳng cấp", True),
    ("sống khoẻ", "sống khỏe", True), ("che\u00adap", "cheap", True), ("cạ", "ca", False), ("bàn", "ban", False)])
def test_words_are_compared_as_people_read_them(text, phrase, found):
    assert words.holds(text, phrase) is found


def test_a_number_keeps_what_it_counts():
    assert words.numbers("50 g, 50%, 80 °C, 12/1, 50 người") == [("50", "g"), ("50", "%"), ("80", "°c"), ("12/1", ""), ("50", "người")]
    assert words.number_words("Mười nghìn khách, Nửa giá") == ["nghìn", "nửa"]


def two_colours(folder):
    """A mark whose name is dark and whose larger part is a light shape."""
    drawing = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 40"><rect x="0" y="0" width="100" height="26" fill="#9be08a"/>'
               '<rect x="0" y="30" width="80" height="10" fill="#1a3326"/></svg>')
    (folder / "mark/master.svg").write_text(drawing, encoding="utf-8")


def test_a_clear_shape_does_not_hide_a_name_that_cannot_be_read(ready, edit, studio):
    two_colours(ready)
    rows(ready, lambda t: t["pictures"][0].update(picture="launch/dark.jpg", ink="paper"))
    make(studio, ready)
    assert kinds(ready) == ["contrast"]                          # no colour is named, so each one must be clear
    edit(ready, lambda data: data["mark"].update(name_in=next(c["role"] for c in data["colours"] if "ink" in c["role"])))
    make(studio, ready)
    assert kinds(ready) == ["contrast"]                          # the name itself is dark on dark
    rows(ready, lambda t: t["pictures"][0].update(picture="launch/photo.jpg", ink="ink"))
    make(studio, ready)
    assert kinds(ready) == [] and any("#9be08a is weak" in line for line in launch_check.check(ready)["told"])


def test_the_colour_of_the_name_counts_in_the_master_and_not_in_another_form(ready, edit, studio):
    two_colours(ready)
    (ready / "mark/light.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 40"><rect x="0" y="0" width="100" height="26" fill="#1a3326"/>'
                                          '<rect x="0" y="30" width="80" height="10" fill="#dddddd"/></svg>', encoding="utf-8")
    edit(ready, lambda data: data["mark"].update(name_in=next(c["role"] for c in data["colours"] if "ink" in c["role"]), forms=[{"id": "light", "file": "mark/light.svg", "use": "on dark photos"}]))
    rows(ready, lambda t: t["pictures"][0].update(picture="launch/photo.jpg", ink="ink", mark_form="light"))
    make(studio, ready)
    assert kinds(ready) == ["contrast"]                          # its name is light on light, and the dark shape must not hide that


def test_a_name_in_a_colour_that_does_not_exist_is_refused(ready, edit):
    edit(ready, lambda data: data["mark"].update(name_in="gold"))
    assert rec.problems(rec.load(ready)) == ["/mark/name_in: no colour has the role 'gold'"]


def run(studio, monkeypatch, *words):
    """The studio tool as a person starts it."""
    monkeypatch.setattr("sys.argv", ["launch.py", *map(str, words)])
    studio[0].main()


def test_a_picture_that_a_person_replaced_is_kept(ready, studio, monkeypatch):
    put(ready, "launch/story.png", "#0000ff")
    before = (ready / "launch/story.png").read_bytes()
    with pytest.raises(launch.LaunchError, match="was changed after this tool made it, so it is kept; move it away"):
        run(studio, monkeypatch, ready)
    assert (ready / "launch/story.png").read_bytes() == before


def test_a_stop_at_one_picture_keeps_the_list_of_those_already_made(ready, studio, monkeypatch):
    rows(ready, lambda t: t["pictures"].append({**t["pictures"][0], "file": "launch/second.png"}))
    put(ready, "launch/second.png", "#0000ff")                                     # somebody else's
    rows(ready, lambda t: t["pictures"][0].update(words=["Tea is here"]))
    with pytest.raises(launch.LaunchError, match="second.png is already there"):
        run(studio, monkeypatch, ready)
    run(studio, monkeypatch, ready, "story")                                       # the new story is still known as ours


def test_a_table_called_as_the_list_of_the_tool_is_refused(ready, edit):
    (ready / "launch/launch.json").rename(ready / "launch/Made.json")
    edit(ready, lambda data: data.update(launch="launch/Made.json"))
    with pytest.raises(launch.LaunchError, match="give the table another name"):
        launch.table(ready)


def test_templates_never_write_over_the_files_of_somebody_else(ready, studio, monkeypatch, tmp_path):
    out = tmp_path / "out"
    run(studio, monkeypatch, ready, "--templates", out)
    run(studio, monkeypatch, ready, "--templates", out)                            # its own files may be made again
    made = out / "story.svg"
    made.write_text(made.read_text(encoding="utf-8").replace("Tea is up", "My own words"), encoding="utf-8")
    with pytest.raises(launch.LaunchError, match="story.svg.*name an empty folder"):
        run(studio, monkeypatch, ready, "--templates", out)
    assert "My own words" in made.read_text(encoding="utf-8")
    source = (ready / "mark/master.svg").read_bytes()
    with pytest.raises(launch.LaunchError, match="name an empty folder"):
        run(studio, monkeypatch, ready, "--templates", ready / "mark")
    assert (ready / "mark/master.svg").read_bytes() == source


def test_templates_of_two_pictures_with_one_name_are_two_files(ready, studio, monkeypatch, tmp_path):
    rows(ready, lambda t: t["pictures"].append({**t["pictures"][0], "file": "launch/shop/story.png"}))
    run(studio, monkeypatch, ready, "--templates", tmp_path / "out")
    assert sorted(f.relative_to(tmp_path / "out").as_posix() for f in (tmp_path / "out").rglob("*.svg")) == ["shop/story.svg", "story.svg"]


def test_a_font_that_is_gone_is_named_and_no_tool_breaks(ready, studio, monkeypatch, tmp_path):
    font = rec.load(ready)["type"][0]["file"]
    (ready / font).unlink()
    assert [one["advice"] for one in launch_check.check(ready)["findings"]] == [f"{font} is not there"]
    with pytest.raises(SystemExit, match=f"{font} is not there"):
        run(studio, monkeypatch, ready)
    assert "cannot-be-made" in studio[1].page(ready, tmp_path / "calendar.html")


@pytest.mark.parametrize("number", ["1e999", "NaN", "-Infinity"])
def test_a_number_that_is_none_is_refused_in_the_table(ready, number):
    path = ready / "launch/launch.json"
    path.write_text(path.read_text(encoding="utf-8").replace('"limit": "instagram-story-ad"', f'"px": [{number}, 600], "from": "a page"'), encoding="utf-8")
    with pytest.raises(launch.LaunchError, match="is no number"):
        launch.table(ready)


def test_a_day_past_the_calendar_is_refused(ready):
    rows(ready, lambda t: (t.update(day="9999-12-31"), t["posts"][1].update(day=3)))
    with pytest.raises(launch.LaunchError, match="past the last day of the calendar"):
        launch.table(ready)


def test_a_picture_too_large_to_draw_says_so(ready, studio, monkeypatch):
    rows(ready, lambda t: t["pictures"][0].update(size={"px": [200000, 200000], "from": "a page"}))
    (ready / "launch/story.png").unlink()
    with pytest.raises(launch.LaunchError, match="story.png: the picture cannot be drawn"):
        run(studio, monkeypatch, ready)


@pytest.mark.parametrize("text", ['{"facts": [', '["posts"]', '{"posts": [1]}'])
def test_a_table_broken_after_the_approval_shows_as_changed(shown, text):
    (shown / "launch/launch.json").write_text(text, encoding="utf-8")
    assert state(shown) == "changed"


def test_the_calendar_says_why_the_record_cannot_be_used(shown, tmp_path):
    data = json.loads((shown / "brand.json").read_text(encoding="utf-8"))
    data["approvals"][0]["words"] = "Changed"
    (shown / "brand.json").write_text(json.dumps(data), encoding="utf-8")
    said = subprocess.run([sys.executable, str(ROOT / "studio/calendar_page.py"), str(shown), str(tmp_path / "out.html")], capture_output=True, text=True, encoding="utf-8")
    assert said.returncode == 1 and said.stderr.startswith("cannot run: approval 1") and "Traceback" not in said.stderr


def test_a_post_carries_only_pictures_that_the_record_knows(ready, edit):
    put(ready, "launch/person.jpg", "#ff0000")
    rows(ready, lambda t: t["posts"][0].update(pictures=["launch/person.jpg"]))
    result = launch_check.check(ready)
    assert [(one["kind"], one["place"], one["text"]) for one in result["findings"]] == [("picture-nobody-described", "soon", "launch/person.jpg")] and result["faulty"] == ["soon"]
    edit(ready, lambda data: data["pictures"].append({"id": "person", "file": "launch/person.jpg", "shows": "person", "made": "camera", "allowed_by": "Her, on paper"}))
    assert kinds(ready) == []


@pytest.mark.parametrize("fact, post", [("The box holds 50.", "50% less sugar."), ("The box holds 50.", "Only $50 now."), ("The box holds 50.", "Only 50\u20ab now."), ("The box holds 50.", "A 50 g box."),
                                        ("50 %", "50 g"), ("$50", "\u20ac50"), ("50 g", "50 percent more.")])
def test_a_sign_a_currency_or_a_unit_must_match(ready, fact, post):
    rows(ready, lambda t: (t.update(facts=[{"says": fact, "from": "the label"}]), t["pictures"][0].update(words=["Tea"]), t["posts"][0].update(words=post)))
    assert "number-without-source" in kinds(ready)


@pytest.mark.parametrize("fact, post", [("Half a kilo is 50 per cent.", "50% more."), ("It costs $50.", "Now $50."), ("We made 50 boxes.", "50 boxes.")])
def test_a_number_with_the_same_sign_or_thing_is_sourced_and_nothing_is_to_read(ready, fact, post):
    rows(ready, lambda t: (t["facts"].append({"says": fact, "from": "the label"}), t["posts"][0].update(words=post)))
    result = launch_check.check(ready)
    assert result["ok"] and not [line for line in result["told"] if "is covered by" in line]


def test_a_number_that_a_bare_fact_covers_is_told_with_that_fact(ready):
    rows(ready, lambda t: (t["facts"].append({"says": "The shelf takes 50.", "from": "a count"}), t["posts"][0].update(words="50 happy customers.")))
    result = launch_check.check(ready)
    assert result["ok"] and any(line == "not verified: soon, `50 happy` is covered by the fact \"The shelf takes 50.\", which does not say 50 of what; read the two together" for line in result["told"])


@pytest.mark.parametrize("text, found", [("Hundreds of shops", "hundreds"), ("Ten times stronger", "ten times"), ("Sold twice as fast", "twice"), ("Thousands of fans", "thousands"),
                                         ("H\u00e0ng tr\u0103m kh\u00e1ch", "h\u00e0ng tr\u0103m"), ("Ngon g\u1ea5p \u0111\u00f4i", "g\u1ea5p \u0111\u00f4i"), ("M\u1ea5y ch\u1ee5c h\u1ed9p", "m\u1ea5y ch\u1ee5c"),
                                         ("Nine out of ten people", "nine out of ten"), ("From twenty farms", "twenty"), ("Kh\u00e1ch s\u1ea1n n\u0103m sao", "n\u0103m sao")])
def test_a_number_written_in_words_is_told(text, found):
    assert words.number_words(text) == [found]


@pytest.mark.parametrize("text", ["Gi\u1ea3m ph\u1ea7n tr\u0103m n\u00e0o", "Tr\u0103m n\u0103m", "G\u1ea5p h\u1ed9p l\u1ea1i", "N\u0103m m\u1edbi, ba lo\u1ea1i", "Sometimes, at times", "A doubles court? No: halfway"])
def test_words_that_count_nothing_are_left_alone(text):
    assert words.number_words(text) == []


def test_a_confirmation_from_a_day_that_has_not_come_is_a_fault(ready):
    later = (date.today() + timedelta(days=3)).isoformat()                        # later than today in every time zone
    rows(ready, lambda t: t["posts"][1]["met"].update(on=later))
    assert [(one["kind"], one["place"]) for one in launch_check.check(ready)["findings"]] == [("met-on-a-day-to-come", "open")]


def test_a_number_edited_in_the_list_of_made_pictures_is_found(ready, studio):
    rows(ready, lambda t: t["pictures"][0].update(picture="launch/dark.jpg"))
    make(studio, ready)
    note = ready / "launch/made.json"
    made = json.loads(note.read_text(encoding="utf-8"))
    for one in made["launch/story.png"]["boxes"]:
        one.update(contrast=9) if "contrast" in one else None
    note.write_text(json.dumps(made), encoding="utf-8")
    assert kinds(ready) == ["changed-by-hand"]
    made["launch/story.png"].pop("seal")
    note.write_text(json.dumps(made), encoding="utf-8")
    assert any(line.startswith("not verified: launch/story.png, made by an older version") for line in launch_check.check(ready)["told"])


@pytest.mark.parametrize("fact, post", [("On sale 12/1.", "Open 12/1."), ("Open at 9:00.", "Come at 9:00.")])
def test_a_sourced_date_or_time_leaves_nothing_to_read(ready, fact, post):
    rows(ready, lambda t: (t["facts"].append({"says": fact, "from": "the shop"}), t["posts"][0].update(words=post)))
    result = launch_check.check(ready)
    assert result["ok"] and not [line for line in result["told"] if "is covered by" in line]


def test_ten_times_is_told_in_vietnamese_too():
    assert words.number_words("Ngon g\u1ea5p r\u01b0\u1ee1i, b\u1ec1n m\u01b0\u1eddi l\u1ea7n") == ["g\u1ea5p r\u01b0\u1ee1i", "m\u01b0\u1eddi l\u1ea7n"]


@pytest.mark.parametrize("said", ["$50", "$ 50", "USD 50 a box", "50 USD", "US$50", "usd50"])
def test_one_price_written_several_ways_is_one_price(said):
    assert words.numbers(said) == [("50", "$")]


def test_the_calendar_and_the_record_that_it_cannot_use(shown, tmp_path):
    def run_on(change):
        data = json.loads((shown / "brand.json").read_text(encoding="utf-8"))
        (tmp_path / "it").mkdir(exist_ok=True)
        shutil.copytree(shown, tmp_path / "it", dirs_exist_ok=True)
        (tmp_path / "it/brand.json").write_text(json.dumps(change(data)), encoding="utf-8")
        return subprocess.run([sys.executable, str(ROOT / "studio/calendar_page.py"), str(tmp_path / "it"), str(tmp_path / "out.html")], capture_output=True, text=True, encoding="utf-8")
    for change in (lambda data: [], lambda data: {key: value for key, value in data.items() if key != "type"}):
        done = run_on(change)
        assert done.returncode == 1 and done.stderr.startswith("cannot run: ") and "Traceback" not in done.stderr
