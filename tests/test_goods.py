"""Clothes and things: each print is measured at its real size, with one planted fault for each finding."""
import json
import shutil
import sys

import pytest

from design_os_brand import checks, gates, goods, kit, record as rec
from shipped import ROOT, change

SOUND = '<rect x="2" y="2" width="30" height="8" fill="{ink}"/><rect x="2" y="14" width="30" height="8" fill="{ink}"/>'


def ink(brand, role):
    from design_os_brand import compose
    return next(compose.hex_of(c["srgb"]) for c in rec.load(brand)["colours"] if c["role"] == role)


def draw(brand, body):
    (brand / "goods").mkdir(exist_ok=True)
    (brand / "goods/back.svg").write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 34 24">{body}</svg>', encoding="utf-8")


@pytest.fixture
def dressed(brand):
    """A brand with one shirt whose print keeps every limit. Its first colour is the ink and its second the cloth."""
    roles = [c["role"] for c in rec.load(brand)["colours"]]
    change(brand, rec.FILE, lambda d: d.update(goods=[{
        "id": "shirt", "object": "A shirt", "kind": "shirt", "use": "Worn at work", "colour": roles[1],
        "prints": [{"id": "back", "file": "goods/back.svg", "face": "back", "process": "screen-print", "width_mm": 34, "at": [0, 60], "colours": [roles[0]],
                    "where": "Between the shoulders", "smallest_letter_mm": 12}]}]))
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
    one(dressed, width_mm=2)
    assert kinds(dressed) == {"line", "gap"}


@pytest.mark.parametrize("body, expected", [
    ('<rect x="2" y="2" width="30" height="0.4" fill="{ink}"/>', "line"),
    ('<rect x="2" y="2" width="30" height="8" fill="{ink}"/><rect x="2" y="10.2" width="30" height="8" fill="{ink}"/>', "gap"),
    ('<rect x="2" y="2" width="30" height="8" fill="#12ab9c"/>', "other-ink"), ("", "empty")])
def test_each_fault_of_a_drawing_is_named(dressed, body, expected):
    draw(dressed, body.format(ink=ink(dressed, rec.load(dressed)["goods"][0]["prints"][0]["colours"][0])))
    assert kinds(dressed) == {expected}


def test_each_fault_of_the_record_is_named(dressed):
    one(dressed, smallest_letter_mm=4)
    assert kinds(dressed) == {"letter"}
    one(dressed, smallest_letter_mm=12, area_mm={"size": [30, 40], "from": "the maker's price list"})
    assert kinds(dressed) == {"larger-than-the-print-area"}


def test_ink_in_the_colour_of_the_cloth_cannot_be_seen(dressed):
    change(dressed, rec.FILE, lambda d: d["goods"][0].update(colour=d["goods"][0]["prints"][0]["colours"][0]))
    assert kinds(dressed) == {"cannot-be-seen"}


def test_a_colour_nobody_wrote_down_is_named(dressed):
    change(dressed, rec.FILE, lambda d: d["goods"][0].update(colour="sky"))
    assert kinds(dressed) == {"no-such-colour"}


def test_the_number_of_the_maker_replaces_the_pack(dressed):
    one(dressed, smallest_letter_mm=4, printer_limits=[{"limit": "goods-smallest-letter", "value": 3, "evidence": "Mail from the maker, 3 May"}])
    assert goods.check(dressed)["ok"]


def test_what_no_source_says_is_told_and_never_passed_in_silence(dressed):
    one(dressed, process="burning")
    told = goods.check(dressed)["prints"]["shirt/back"]["not verified"]
    assert len(told) == 2 and all("ask the maker" in line for line in told)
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
    ("shirt", {}, "back", "screen-print", 34, [0, 650], "below the collar"),
    ("shirt", {}, "back", "sublimation", 34, [0, 60], "nobody puts"),
    ("shirt", {}, "round", "screen-print", 34, [0, 60], "no face called"),
    ("shirt", {"waist": 5}, "back", "screen-print", 34, [0, 60], "no size called"),
    ("shirt", {}, "side", "woven", 34, [0, 60], "up to 30 mm"),
    ("bag", {}, "front", "screen-print", 34, [0, 60], None),
    ("bag", {}, "front", "screen-print", 34, [0, 20], "below the mouth"),
    ("bag", {}, "front", "screen-print", 34, [-70, 48], "sewn end of a handle"),
    ("bag", {}, "side", "screen-print", 34, [0, 60], "no side panel"),
    ("mug", {}, "round", "sublimation", 34, [0, 20], None),
    ("mug", {}, "round", "sublimation", 34, [0, 70], "straight wall"),
    ("mug", {}, "round", "sublimation", 34, [50, 20], "under the handle"),
    ("mug", {"wide": 20}, "round", "sublimation", 100, [0, 5], "does not go round"),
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
