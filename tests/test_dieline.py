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


@pytest.mark.parametrize("name, style", [("tuck-123-bottom-90x60x130", "tuck-123-bottom"),
                                         ("crash-lock-box-90x60x130", "crash-lock-box")])
def test_other_boxes_with_the_same_order(name, style):
    box = dieline.read(DATA / f"{name}.svg", style, TALL)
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
