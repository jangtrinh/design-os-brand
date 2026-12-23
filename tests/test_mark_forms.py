"""A small drawing of the mark for small sizes, and marks and words that stand on the side of a pack."""
import pytest

from boxes import BODY, MASTER, box, fixed_limits, kinds, lay  # noqa: F401
from design_os_brand import artwork, compose, mark, record as rec

FINE = MASTER.replace('<rect width="60"', '<rect x="60.2" width="9.6" height="50" fill="#1a3326"/><rect width="60"')
MARK = {"panel": "front", "kind": "mark", "x": 25, "y": 20, "width": 30}


def small_form(folder, form="small"):
    (folder / "mark/master.svg").write_text(FINE, encoding="utf-8")
    (folder / "mark/small.svg").write_text(MASTER, encoding="utf-8")
    data = rec.load(folder)
    data["mark"]["forms"] = [{"id": "small", "file": "mark/small.svg", "use": "under 40 mm"}]
    if form:
        data["surfaces"][0]["mark_form"] = form
    rec.save(folder, data)
    return data


def test_the_surface_is_checked_with_the_form_it_uses(box):
    small_form(box, form=None)
    assert not mark.audit(box)["ok"]
    small_form(box)
    result = mark.audit(box)
    assert result["ok"] and result["surfaces"][0]["form"] == "small"


def test_the_artwork_carries_that_form_and_not_the_master(box):
    small_form(box)
    assert "mark-drift" not in kinds(lay(box, items=[MARK]))
    data = rec.load(box)
    del data["surfaces"][0]["mark_form"]
    rec.save(box, data)
    assert "mark-drift" in kinds(artwork.check(box))


def test_a_form_that_is_not_in_the_record_is_an_error(box):
    data = small_form(box, form="tiny")
    assert any("/surfaces/0/mark_form" in found for found in rec.problems(data))


def test_two_forms_with_one_name_are_an_error(box):
    data = small_form(box)
    data["mark"]["forms"] *= 2
    assert any("/mark/forms/1/id" in found for found in rec.problems(data))


@pytest.mark.parametrize("turn", [90, 180, 270, 33.5])
def test_a_turned_mark_is_still_the_same_mark_at_the_same_size(box, turn):
    result = lay(box, items=[{**MARK, "turn": turn}])
    assert "mark-drift" not in kinds(result) and "mark-size" not in kinds(result)
    assert result["surfaces"][0]["mark_width_mm"] == pytest.approx(30, abs=0.01)


@pytest.mark.parametrize("turn", [90, 180, 270])
def test_a_turned_mark_keeps_its_top_left_corner(box, turn):
    lay(box, items=[{**MARK, "turn": turn}])
    data = rec.load(box)
    art = artwork.load(box, data["surfaces"][0])
    shapes = [s.area for s in art.content["front"]]
    left, top = art.box.panels["front"].bounds[:2]
    assert min(a.bounds[0] for a in shapes) == pytest.approx(left + 25, abs=0.01)
    assert min(a.bounds[1] for a in shapes) == pytest.approx(top + 20, abs=0.01)


def test_a_mark_turned_by_hand_after_composing_is_found(box):
    lay(box, items=[MARK])
    path = box / "box/artwork.svg"
    text = path.read_text(encoding="utf-8")
    assert text.count(") scale(") == 1
    path.write_text(text.replace(") scale(", ") rotate(20) scale("), encoding="utf-8")
    assert "mark-drift" in kinds(artwork.check(box))


@pytest.mark.parametrize("turn", [90, 180, 270, 12.5])
def test_turned_words_are_still_checked_as_words(box, turn):
    words = {"panel": "front", "kind": "text", "x": 40, "y": 60, "size_mm": 4, "font": "body", "colour": "ink", "turn": turn,
             "align": "middle", "lines": ["Trà Mây", "Ngàn"]}
    assert "text-changed" not in kinds(lay(box, items=[MARK, words]))
    path = box / "box/artwork.svg"
    path.write_text(path.read_text(encoding="utf-8").replace('data-text="Ngàn"', 'data-text="Ngàn mây"'), encoding="utf-8")
    assert "text-changed" in kinds(artwork.check(box))


@pytest.mark.parametrize("turn", [-90, 360, True, "90"])
def test_a_turn_is_degrees_below_a_full_circle(box, turn):
    with pytest.raises(compose.LayoutError, match="turn must be"):
        lay(box, items=[{**MARK, "turn": turn}])


def on_ink(folder, ground):
    """A mark knocked out of a dark panel, with a spot-ink dot beside it. The gap between them is 0.3 mm."""
    (folder / "mark/master.svg").write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 50"><rect width="60" height="50" fill="#1a3326"/>'
        '<rect x="61" width="39" height="50" fill="#dd9933"/></svg>', encoding="utf-8")
    data = rec.load(folder)
    data["colours"].append({"role": "deep", "name": "Deep", "srgb": [0, 0, 60 / 255], "cmyk": [90, 80, 0, 40]})
    rec.save(folder, data)
    panels = BODY + ["lid", "lid-tuck", "base", "base-tuck"]
    return lay(folder, floods=[{"panels": panels, "colour": ground}], items=[{**MARK, "recolour": {"ink": "paper"}}])


def test_a_gap_that_one_ink_prints_needs_only_the_one_ink_width(box):
    assert "narrow-gap" not in kinds(on_ink(box, "ink"))


def test_a_gap_that_several_inks_print_needs_the_wider_one(box):
    result = on_ink(box, "deep")
    assert [f["limit_mm"] for f in result["findings"] if f["kind"] == "narrow-gap"] == [0.5]
