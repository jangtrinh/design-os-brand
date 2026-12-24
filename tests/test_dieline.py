from pathlib import Path

import pytest

from design_os_brand import dieline

DATA = Path(__file__).parent / "data"
TUCK = {"width": 80, "depth": 45, "height": 120}
TALL = {"width": 90, "depth": 60, "height": 130}


@pytest.fixture
def tuck():
    return dieline.read(DATA / "tuck-box-80x45x120.svg", "tuck-box", TUCK)


def test_panels_have_names_and_sizes(tuck):
    assert set(tuck.panels) == {"glue", "left", "front", "right", "back", "lid", "lid-tuck", "base", "base-tuck",
                                "top-left", "top-right", "bottom-left", "bottom-right"}
    left, top, right, bottom = tuck.panels["front"].bounds
    assert right - left == pytest.approx(80.23, abs=0.05) and bottom - top == pytest.approx(120, abs=0.05)
    assert tuck.panels["left"].bounds[2] == pytest.approx(left, abs=0.02)


def test_panels_cover_the_blank_without_overlap(tuck):
    total = sum(p.area for p in tuck.panels.values())
    assert tuck.blank.area == pytest.approx(total, rel=1e-6)


def test_cut_and_fold_edges_are_known(tuck):
    front = tuck.panels["front"]
    assert front.boundary.intersection(tuck.folds.buffer(0.02)).length == pytest.approx(80.23 + 2 * 120, abs=0.5)
    assert front.boundary.intersection(tuck.cuts.buffer(0.02)).length == pytest.approx(80.23, abs=0.5)


def test_the_flaps_that_lie_side_by_side_are_not_one_lid():
    """This file has four short flaps on top, each cut from the next. Two of them used to pass for a lid and its tuck."""
    with pytest.raises(dieline.DielineError, match="two panels of this box would be called"):
        dieline.read(DATA / "four-short-flaps-90x60x130.svg", "tuck-box", TALL)


def test_a_lid_that_does_not_reach_the_other_side_is_refused(tmp_path):
    good = (DATA / "tuck-box-80x45x120.svg").read_text(encoding="utf-8")
    (tmp_path / "short.svg").write_text(good.replace('y1="30.00"', 'y1="45.00"').replace('y2="30.00"', 'y2="45.00"'), encoding="utf-8")
    with pytest.raises(dieline.DielineError, match="nothing on this dieline closes the top"):
        dieline.read(tmp_path / "short.svg", "tuck-box", TUCK)


@pytest.mark.parametrize("size", [(60, 60, 90), (74, 74, 86), (90, 40, 120), (120, 50, 90)])
@pytest.mark.parametrize("style", dieline.BOXES)
def test_every_box_it_makes_has_a_lid_that_covers_the_top(style, size, tmp_path):
    if not dieline.generator():
        pytest.skip("design-os-origami is not installed here")
    size = dict(zip(("width", "depth", "height"), size))
    (tmp_path / "box.svg").write_text(dieline.generate(style, size), encoding="utf-8")
    left, top, right, bottom = dieline.read(tmp_path / "box.svg", style, size).panels["lid"].bounds
    assert right - left > size["width"] - dieline.ALLOWANCE_MM and bottom - top >= size["depth"]


def test_the_box_with_a_locking_bottom_has_the_same_order():
    box = dieline.read(DATA / "tuck-123-bottom-90x60x130.svg", "tuck-123-bottom", TALL)
    assert {"glue", "left", "front", "right", "back"} <= set(box.panels)
    widths = [round(box.panels[n].bounds[2] - box.panels[n].bounds[0]) for n in ("left", "front", "right", "back")]
    assert widths == [60, 90, 60, 90]


def test_unknown_style_is_not_guessed():
    with pytest.raises(dieline.DielineError, match="pillow-box"):
        dieline.read(DATA / "tuck-box-80x45x120.svg", "pillow-box", TUCK)


def test_size_must_match_the_record():
    with pytest.raises(dieline.DielineError, match="do not match"):
        dieline.read(DATA / "tuck-box-80x45x120.svg", "tuck-box", {**TUCK, "width": 70})


def test_generator_runs_and_the_result_reads_back(tmp_path):
    if not dieline.generator():
        pytest.skip("design-os-origami is not installed here")
    text = dieline.generate("tuck-box", {"width": 60, "depth": 30, "height": 90})
    (tmp_path / "box.svg").write_text(text, encoding="utf-8")
    assert "front" in dieline.read(tmp_path / "box.svg", "tuck-box", {"width": 60, "depth": 30, "height": 90}).panels


def _leaf(names, closed=True):
    """A small folded card: two panels, one crease, and pleats across the second."""
    sides = [(0, 0, 60, 0), (60, 0, 60, 30), (60, 30, 0, 30)] + ([(0, 30, 0, 0)] if closed else [])
    line = lambda group, rows: f'<g id="{group}">' + "".join(f'<line x1="{a}" y1="{b}" x2="{c}" y2="{d}"/>' for a, b, c, d in rows) + "</g>"
    marks = "".join(f'<circle id="{name}" cx="{x}" cy="15"/>' for name, x in names)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 60 30">{line("CUT", sides)}{line("CREASE", [(20, 0, 20, 30)])}'
            f'{line("PLEAT", [(35, 0, 35, 30), (50, 0, 50, 30)])}<g id="NAMES">{marks}</g></svg>')


def test_a_hand_drawn_form_has_named_panels_and_pleats_do_not_split_them(tmp_path):
    (tmp_path / "d.svg").write_text(_leaf([("spine", 10), ("leaf", 40)]))
    form = dieline.read(tmp_path / "d.svg", "drawn", {"width": 60, "height": 30})
    assert {n: p.area for n, p in form.panels.items()} == {"spine": 600, "leaf": 1200}
    assert round(form.folds.length) == 90


@pytest.mark.parametrize("names, closed, size, words", [
    ([("spine", 10)], True, 60, "exactly one name; it has 0"),
    ([("a", 10), ("a", 40)], True, 60, "two panels are called a"),
    ([("a", 10), ("b", 40), ("c", 45)], True, 60, "it has 2"),
    ([("a", 10), ("b", 40), ("c", 90)], True, 60, "outside every closed panel"),
    ([("a", 10), ("b", 40)], True, 61, "is 60 x 30 mm and the record says 61 x 30 mm"),
    ([("a", 10), ("b", 40)], False, 60, "outside every closed panel"),
])
def test_a_hand_drawn_form_is_refused_with_the_reason(tmp_path, names, closed, size, words):
    (tmp_path / "d.svg").write_text(_leaf(names, closed))
    with pytest.raises(dieline.DielineError, match=words):
        dieline.read(tmp_path / "d.svg", "drawn", {"width": size, "height": 30})


def test_a_hand_drawn_form_cannot_be_generated():
    with pytest.raises(dieline.DielineError, match="drawn by hand"):
        dieline.generate("drawn", {"width": 60, "height": 30})
