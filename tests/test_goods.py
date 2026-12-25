"""Clothes and things: each print is measured at its real size, with one planted fault for each finding."""
import json
import shutil
import sys

import pytest

from design_os_brand import checks, cli, gates, goods, kit, record as rec, svg
from shipped import ROOT, change

SOUND = '<rect x="2" y="2" width="30" height="8" fill="{ink}"/><rect x="2" y="14" width="30" height="8" fill="{ink}"/>'


def ink(brand, role):
    from design_os_brand import compose
    return next(compose.hex_of(c["srgb"]) for c in rec.load(brand)["colours"] if c["role"] == role)


def draw(brand, body, page='viewBox="0 0 34 24"', name="back"):
    (brand / "goods").mkdir(exist_ok=True)
    (brand / f"goods/{name}.svg").write_text(f'<svg xmlns="http://www.w3.org/2000/svg" {page}>{body}</svg>', encoding="utf-8")


@pytest.fixture
def dressed(brand):
    """A brand with one white shirt whose print keeps every limit."""
    roles = [min(rec.load(brand)["colours"], key=lambda c: sum(c["srgb"]))["role"], "paper"]
    change(brand, rec.FILE, lambda d: d.update(goods=[{
        "id": "shirt", "object": "A shirt", "kind": "shirt", "use": "Worn at work", "colour": roles[1],
        "prints": [{"id": "back", "file": "goods/back.svg", "face": "back", "process": "screen-print", "width_mm": 34, "at": [0, 60], "colours": [roles[0]],
                    "where": "Between the shoulders", "smallest_letter_mm": 12, "area_mm": {"size": [300, 400], "from": "the maker's price list"}}]}]))
    draw(brand, SOUND.format(ink=ink(brand, roles[0])))
    return brand


def one(folder, **changes):
    change(folder, rec.FILE, lambda d: d["goods"][0]["prints"][0].update(changes))


def kinds(folder):
    return {finding["kind"] for finding in goods.check(folder)["findings"]}


def test_a_sound_print_passes_and_tells_its_size(dressed):
    result = goods.check(dressed)
    assert result["ok"] and result["prints"]["shirt/back"]["size_mm"] == [34, 24]
    assert "not verified" not in result["prints"]["shirt/back"]


def test_the_width_of_the_print_decides_not_the_drawing(dressed):
    one(dressed, width_mm=2, smallest_letter_mm=0.7)
    assert kinds(dressed) == {"line", "gap", "letter"}


@pytest.mark.parametrize("body, expected", [
    ('<rect x="2" y="2" width="30" height="0.4" fill="{ink}"/>', "line"),
    ('<rect x="2" y="2" width="30" height="8" fill="{ink}"/><rect x="2" y="10.2" width="30" height="8" fill="{ink}"/>', "gap"),
    ('<rect x="2" y="2" width="30" height="8" fill="#12ab9c"/>', "other-ink"), ("", "empty"),
    ('<rect x="40" y="2" width="30" height="8" fill="{ink}"/>', "empty"),
    (SOUND + '<rect x="33" y="2" width="9" height="8" fill="{ink}"/>', "cut-off")])
def test_each_fault_of_a_drawing_is_named(dressed, body, expected):
    draw(dressed, body.format(ink=ink(dressed, rec.load(dressed)["goods"][0]["prints"][0]["colours"][0])))
    assert kinds(dressed) == {expected}


def test_each_fault_of_the_record_is_named(dressed):
    one(dressed, smallest_letter_mm=4)
    assert kinds(dressed) == {"letter"}
    one(dressed, smallest_letter_mm=12, area_mm={"size": [30, 40], "from": "the maker's price list"})
    assert kinds(dressed) == {"larger-than-the-print-area"}
    one(dressed, smallest_letter_mm=25, area_mm={"size": [300, 400], "from": "the maker's price list"})
    assert kinds(dressed) == {"letter"}, "a letter cannot be higher than the print it stands in"


@pytest.mark.parametrize("cloth, process, printed, seen", [
    ([0.1, 0.2, 0.15], "screen-print", [0.1, 0.2, 0.15], False),
    ([0.1, 0.2, 0.15], "screen-print", [0.1, 0.2, 0.158], False),       # another role, the same colour to every eye
    ([0.1, 0.2, 0.15], "screen-print", [0.9, 0.9, 0.9], True),
    ([1, 1, 1], "sublimation", [1, 1, 1], False),
    ([0.1, 0.2, 0.15], "sublimation", [1, 1, 1], False),                # a dye has no white
    ([1, 1, 1], "sublimation", [0.1, 0.2, 0.15], True),
])
def test_an_ink_that_looks_like_what_is_below_it_cannot_be_seen(dressed, cloth, process, printed, seen):
    mug = process == "sublimation"
    change(dressed, rec.FILE, lambda d: (d["colours"].extend([{"role": "cloth", "name": "Cloth", "srgb": cloth}, {"role": "print", "name": "Print", "srgb": printed}]),
                                         d["goods"][0].update(kind="mug" if mug else "shirt", colour="cloth")))
    one(dressed, colours=["print"], process=process, face="round" if mug else "back", at=[0, 20] if mug else [0, 60])
    draw(dressed, SOUND.format(ink=ink(dressed, "print")))
    assert kinds(dressed) == (set() if seen else {"cannot-be-seen"})


BAR = '<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{ink}"/>'


@pytest.fixture
def three(dressed):
    """A white shirt with a dark ink, a second dark ink that nobody can tell from it, and white."""
    change(dressed, rec.FILE, lambda d: (d["colours"].extend([{"role": "cloth", "name": "Cloth", "srgb": [1, 1, 1]}, {"role": "deep", "name": "Deep", "srgb": [0.137, 0.318, 0.263]},
                                                              {"role": "deeper", "name": "Deeper", "srgb": [0.137, 0.318, 0.259]}, {"role": "white", "name": "White", "srgb": [1, 1, 1]}]),
                                         d["goods"][0].update(colour="cloth")))
    one(dressed, colours=["deep", "deeper", "white"])

    def shape(role, x=2, y=2, w=30, h=20):
        return BAR.format(x=x, y=y, w=w, h=h, ink=ink(dressed, role))
    return dressed, shape


def test_what_lies_below_each_shape_decides_whether_it_can_be_seen(three):
    folder, shape = three
    draw(folder, shape("deep") + shape("white", 6, 6, 22, 5))
    assert kinds(folder) == set()                                   # white letters on a dark panel, on a white shirt
    draw(folder, shape("deep") + shape("deeper", 6, 6, 22, 5))
    lost = goods.check(folder)["findings"]
    assert [(row["kind"], row["text"]) for row in lost] == [("cannot-be-seen", "deeper")] and "on deep, printed below" in lost[0]["advice"] and "1 shape, the first" in lost[0]["advice"]
    draw(folder, shape("deep", 2, 2, 14, 20) + shape("white", 18, 6, 12, 5))
    assert "on the shirt itself, which is cloth" in goods.check(folder)["findings"][0]["advice"]


def test_white_below_another_ink_is_an_underlay_and_no_fault(three):
    folder, shape = three
    change(folder, rec.FILE, lambda d: d["goods"][0].update(colour="deep"))
    draw(folder, shape("white") + shape("deeper", 3, 3, 28, 18))
    assert kinds(folder) == set()
    draw(folder, shape("deeper") + shape("white", 3, 3, 28, 18))    # a dark underlay on the dark shirt shows nothing by itself, and carries the white
    assert kinds(folder) == set()


def test_a_weak_contrast_is_told_and_left_to_an_eye(three):
    folder, shape = three
    change(folder, rec.FILE, lambda d: d["colours"].append({"role": "cream", "name": "Cream", "srgb": [0.96, 0.93, 0.84]}))
    one(folder, colours=["cream"])
    draw(folder, shape("cream"))
    said = " ".join(goods.check(folder)["told"]) if "told" in goods.check(folder) else json.dumps(goods.check(folder), ensure_ascii=False)
    assert kinds(folder) == set() and "whether people can see cream" in said


def test_a_colour_for_screens_only_is_no_ink(dressed):
    change(dressed, rec.FILE, lambda d: (d["colours"].append({"role": "glow", "name": "Glow", "srgb": [0.1, 0.9, 0.3], "screen_only": True})))
    one(dressed, colours=["glow"])
    draw(dressed, SOUND.format(ink=ink(dressed, "glow")))
    assert kinds(dressed) == {"never-printed"}


@pytest.mark.parametrize("page, sound", [('viewBox="0 0 34 24" width="340" height="240"', True), ('viewBox="0 0 34 24" width="100%" height="50%"', True),
                                         ('viewBox="0 0 34 24" width="3.4cm" height="24mm"', True), ('viewBox="0 0 34 24" width="34 mm" height="24 mm"', True),
                                         ('viewBox="0 0 34 24" width="10cm" height="100mm"', False), ('viewBox="0 0 34 24" width="60 mm" height="24 mm"', False),
                                         ('viewBox="0 0 34 24" width="60mm" height="24mm"', False), ('viewBox="0 0 34 24" width="24" height="24"', False)])
def test_a_page_that_would_be_pulled_out_of_shape_is_named(dressed, page, sound):
    draw(dressed, SOUND.format(ink=ink(dressed, rec.load(dressed)["goods"][0]["prints"][0]["colours"][0])), page)
    assert kinds(dressed) == (set() if sound else {"stretched-page"})
    if not sound:
        with pytest.raises(svg.SvgError, match="another shape than the `viewBox`"):
            svg.page(dressed / "goods/back.svg")


def second(dressed, kind="shirt", **row):
    """A second print beside the first, on the same thing."""
    draw(dressed, SOUND.format(ink=ink(dressed, rec.load(dressed)["goods"][0]["prints"][0]["colours"][0])), name="more")

    def add(data):
        prints = data["goods"][0]["prints"]
        prints.append({**prints[0], "id": "more", "file": "goods/more.svg", **row})
        data["goods"][0]["kind"] = kind
        for each in prints if kind == "mug" else ():
            each.update(process="sublimation", face="round")
    change(dressed, rec.FILE, add)


@pytest.mark.parametrize("face, at, meets", [("back", [0, 60], True), ("back", [20, 66], True), ("back", [40, 60], False), ("front", [0, 60], False)])
def test_two_prints_on_one_spot_are_named(dressed, face, at, meets):
    second(dressed, face=face, at=at)
    assert kinds(dressed) == ({"prints-overlap"} if meets else set())


def test_two_prints_that_meet_behind_a_mug_are_named(dressed):
    second(dressed, "mug", at=[-124, 20])                          # the wall is 258 mm long, so this one stands almost where 124 does
    one(dressed, at=[124, 20])
    assert kinds(dressed) == {"prints-overlap"}


def test_a_place_is_measured_on_our_own_drawing_and_the_finding_says_so(dressed):
    one(dressed, at=[0, 650])
    assert "no source gives it" in goods.check(dressed)["findings"][0]["advice"]
    change(dressed, rec.FILE, lambda d: d["goods"][0]["prints"][0].pop("area_mm"))
    one(dressed, at=[0, 60])
    assert any("write it into `area_mm`" in line for line in goods.check(dressed)["told"])


@pytest.mark.parametrize("body", [None, b"\x89PNG\r\n\x1a\n\xff\xfe", b"<svg"])
def test_a_print_file_that_cannot_be_read_stops_the_check_with_its_name(dressed, body, capsys):
    file = dressed / "goods/back.svg"
    file.unlink() if body is None else file.write_bytes(body)
    assert cli.main(["-C", str(dressed), "goods"]) == 2
    assert "goods/back.svg" in capsys.readouterr().err


@pytest.mark.parametrize("wrong", ["NaN", "-Infinity", "1e999"])
def test_a_size_that_is_no_number_is_refused(dressed, wrong):
    path = dressed / rec.FILE
    path.write_text(path.read_text(encoding="utf-8").replace('"smallest_letter_mm": 12', f'"smallest_letter_mm": {wrong}'), encoding="utf-8")
    with pytest.raises(rec.RecordError, match="is no number"):
        rec.load(dressed)


def test_a_colour_nobody_wrote_down_is_named(dressed):
    change(dressed, rec.FILE, lambda d: d["goods"][0].update(colour="sky"))
    assert kinds(dressed) == {"no-such-colour"}


def test_the_number_of_the_maker_replaces_the_pack(dressed):
    one(dressed, smallest_letter_mm=4, printer_limits=[{"limit": "goods-smallest-letter", "value": 3, "evidence": "Mail from the maker, 3 May"}])
    assert goods.check(dressed)["ok"]


def test_what_no_source_says_is_told_and_never_passed_in_silence(dressed):
    one(dressed, process="burning")
    told = goods.check(dressed)["prints"]["shirt/back"]["not verified"]
    assert len(told) == 3 and all("ask the maker" in line for line in told)
    change(dressed, rec.FILE, lambda d: d["goods"][0]["prints"][0].pop("smallest_letter_mm"))
    assert any("smallest capital" in line for line in goods.check(dressed)["prints"]["shirt/back"]["not verified"])


def test_goods_belong_to_the_seventh_gate_and_need_a_place(dressed):
    data = rec.load(dressed)
    assert gates.LAUNCH in gates.used(data) and "goods" in gates.checks_of(data, gates.LAUNCH) and "goods/shirt" in kit.parts(data)
    checks.run_check(dressed, "goods")
    before = json.loads((dressed / "checks/goods.json").read_text(encoding="utf-8"))
    draw(dressed, "")
    checks.run_check(dressed, "goods")
    assert json.loads((dressed / "checks/goods.json").read_text(encoding="utf-8")) != before


@pytest.mark.skipif(shutil.which("rsvg-convert") is None, reason="no rsvg-convert on this machine")
def test_the_studio_gets_the_print_files_of_the_record(dressed, tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT / "studio"))
    sys.modules.pop("export", None)
    import export
    (tmp_path / "scene.json").write_text(json.dumps({"items": [{"goods": "shirt", "face": "back"}]}), encoding="utf-8")
    export.main(dressed, tmp_path / "scene.json", tmp_path / "out")
    item = json.loads((tmp_path / "out/ready.json").read_text(encoding="utf-8"))["items"][0]
    assert item["goods"]["cloth"] == ink(dressed, rec.load(dressed)["goods"][0]["colour"]) and item["maker"].endswith("shirt.py")
    assert item["goods"]["prints"][0]["page"] == [0, 0, 34, 24] and item["goods"]["prints"][0]["width_mm"] == 34
    change(dressed, rec.FILE, lambda d: d["goods"][0].update(kind="kite"))
    with pytest.raises(SystemExit, match="no maker for a kite"):
        export.main(dressed, tmp_path / "scene.json", tmp_path / "out")


@pytest.mark.parametrize("kind, size, face, process, wide, at, says", [
    ("shirt", {}, "back", "screen-print", 34, [0, 60], None),
    ("shirt", {}, "back", "screen-print", 34, [280, 60], "across"),
    ("shirt", {}, "back", "screen-print", 90, [230, 0], "to a seam"),
    ("shirt", {}, "back", "screen-print", 34, [270, 120], "to a seam"),
    ("shirt", {}, "front", "screen-print", 90, [0, 2], "to a seam"),
    ("shirt", {"chest": 3000}, "back", "screen-print", 34, [0, 60], "from 380 to 760 mm"),
    ("shirt", {"sleeve": "none"}, "back", "screen-print", 34, [0, 60], "a sleeve is short or long"),
    ("shirt", {}, "back", "screen-print", 34, [0, 650], "below the collar"),
    ("shirt", {}, "back", "sublimation", 34, [0, 60], "nobody puts"),
    ("shirt", {}, "round", "screen-print", 34, [0, 60], "no face called"),
    ("shirt", {"waist": 5}, "back", "screen-print", 34, [0, 60], "no size called"),
    ("shirt", {}, "side", "woven", 34, [0, 60], "up to 30 mm"),
    ("bag", {}, "front", "screen-print", 34, [0, 60], None),
    ("bag", {}, "front", "screen-print", 34, [0, 20], "below the mouth"),
    ("bag", {}, "front", "screen-print", 34, [-70, 48], "sewn end of a handle"),
    ("shirt", {}, "side", "woven", 20, [5000, 60], "within 30 mm of the seam"),
    ("bag", {}, "side", "screen-print", 34, [0, 60], "no side panel"),
    ("mug", {}, "round", "sublimation", 34, [0, 20], None),
    ("mug", {}, "round", "sublimation", 34, [0, 70], "straight wall"),
    ("mug", {}, "round", "sublimation", 34, [50, 20], "under the handle"),
    ("mug", {"wide": 30}, "round", "sublimation", 20, [0, 20], "from 40 to 160 mm"),
    ("mug", {"wide": 40}, "round", "sublimation", 130, [0, 5], "does not go round"),
    ("cup", {}, "round", "uv-print", 34, [0, 56], "straight wall"),
    ("bottle", {}, "round", "uv-print", 34, [0, 60], None),
    ("bottle", {}, "round", "uv-print", 34, [0, 160], "straight wall"),
])
def test_a_print_stands_clear_of_seams_handles_and_curves(dressed, kind, size, face, process, wide, at, says):
    change(dressed, rec.FILE, lambda d: d["goods"][0].update(kind=kind, size=size))
    one(dressed, face=face, process=process, width_mm=wide, at=at)
    found = [finding["advice"] for finding in goods.check(dressed)["findings"] if finding["kind"] == "cannot-stand-there"]
    assert [says in line for line in found] == ([True] if says else [])


def test_where_a_print_stands_on_another_thing_is_told(dressed):
    change(dressed, rec.FILE, lambda d: d["goods"][0].update(kind="keyring"))
    assert any("where the print stands on a keyring" in line for line in goods.check(dressed)["told"])




@pytest.mark.parametrize("panel, lost", [(8, "4 shapes"), (31, None)])
def test_each_separate_shape_of_one_path_is_looked_at_by_itself(three, panel, lost):
    folder, shape = three
    word = f'<path fill="{ink(folder, "white")}" d="' + "".join(f"M{x} 6H{x + 3}V18H{x}Z" for x in (4, 10, 16, 22, 28)) + '"/>'
    draw(folder, shape("deep", 2, 2, panel, 20) + word)
    found = [row for row in goods.check(folder)["findings"] if row["kind"] == "cannot-be-seen"]
    assert [row["text"] for row in found] == (["white"] if lost else []) and (not lost or lost in found[0]["advice"])


def test_dots_too_small_to_see_alone_are_still_looked_at_together(three):
    folder, shape = three
    dots = f'<path fill="{ink(folder, "white")}" d="' + "".join(f"M{x} 6h.6v.6h-.6Z" for x in range(4, 30, 2)) + '"/>'
    draw(folder, shape("deep", 2, 14, 30, 6) + dots)
    assert [(row["kind"], row["text"]) for row in goods.check(folder)["findings"] if row["kind"] == "cannot-be-seen"] == [("cannot-be-seen", "white")]
