import json
import shutil
from pathlib import Path

import pytest

import fontmaker
from design_os_brand import artwork, compose, limits, record as rec

LIMITS = {"bleed": 3, "safe-from-cut": 3, "safe-from-fold": 2, "glue-ink-overlap": 2, "smallest-text-coated-board": 5}
MASTER = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 50"><rect width="60" height="50" fill="#1a3326"/>'
          '<circle cx="85" cy="25" r="15" fill="#dd9933"/></svg>')
BODY = ["left", "front", "right", "back"]


@pytest.fixture(autouse=True)
def fixed_limits(monkeypatch):
    rows = {k: {"id": k, "value": str(v), "basis": "standard", "claims": ["test"]} for k, v in LIMITS.items()}
    monkeypatch.setattr(limits, "table", lambda: rows)


@pytest.fixture
def box(brand):
    data = rec.load(brand)
    shutil.copy(Path(__file__).parent / "data/tuck-box-80x45x120.svg", brand / "box/dieline.svg")
    (brand / "mark/master.svg").write_text(MASTER, encoding="utf-8")
    fontmaker.make(brand / "fonts/body.ttf")
    data["colours"] = [{"role": "ink", "name": "Leaf", "srgb": [26 / 255, 51 / 255, 38 / 255]},
                       {"role": "sun", "name": "Sun", "srgb": [221 / 255, 153 / 255, 51 / 255]},
                       {"role": "paper", "name": "Rice", "srgb": [1, 1, 1]}]
    data["surfaces"][0].update(mark_width_mm=30, layout="box/layout.json")
    data["surfaces"][0]["dieline"]["size_mm"] = {"width": 80, "depth": 45, "height": 120}
    rec.save(brand, data)
    return brand


def lay(folder, **change):
    plan = {"floods": [{"panels": BODY + ["lid", "lid-tuck", "base", "base-tuck"], "colour": "paper"}],
            "items": [{"panel": "front", "kind": "mark", "x": 25, "y": 20, "width": 30},
                      {"panel": "front", "kind": "text", "x": 40, "y": 60, "size_mm": 4, "font": "body",
                       "colour": "ink", "align": "middle", "lines": ["Trà Mây", "Ngàn"], "leading": 1.4}]}
    plan.update(change)
    (folder / "box/layout.json").write_text(json.dumps(plan, ensure_ascii=False), encoding="utf-8")
    compose.write(folder, "tea-box")
    return artwork.check(folder)


def kinds(result):
    return [f["kind"] for f in result["findings"]]


def redraw(folder, old, new):
    path = folder / "box/artwork.svg"
    text = path.read_text(encoding="utf-8")
    assert old in text
    path.write_text(text.replace(old, new, 1), encoding="utf-8")


def test_good_artwork_passes(box):
    result = lay(box)
    assert result["ok"], result["findings"]
    assert result["surfaces"][0]["mark_width_mm"] == pytest.approx(30, abs=0.01)


def test_flood_reaches_past_the_cut_and_only_a_little_onto_the_glue(box):
    lay(box)
    art = artwork.load(box, rec.load(box)["surfaces"][0])
    assert art.background.bounds[2] == pytest.approx(280.9 + 3, abs=0.02)
    assert art.background.intersection(art.box.panels["glue"].buffer(-0.01)).bounds[0] == pytest.approx(30 - 2, abs=0.02)


def test_missing_bleed_names_the_panel(box):
    lay(box)
    redraw(box, '<g id="background">', '<g id="background" transform="translate(1.5 0)">')
    result = artwork.check(box)
    assert "bleed" in kinds(result) and any(f["panel"] == "lid" for f in result["findings"] if f["kind"] == "bleed")


def test_text_too_close_to_a_fold(box):
    result = lay(box, items=[{"panel": "front", "kind": "mark", "x": 1, "y": 20, "width": 30}])
    finding, = result["findings"]
    assert finding["kind"] == "safe-area" and finding["panel"] == "front" and finding["measured_mm"] == pytest.approx(1, abs=0.05)


def test_text_too_close_to_the_cut(box):
    result = lay(box, items=[{"panel": "front", "kind": "mark", "x": 25, "y": 102.5, "width": 30}])
    finding, = [f for f in result["findings"] if f["kind"] == "safe-area"]
    assert finding["limit_mm"] == 3 and finding["measured_mm"] == pytest.approx(2.5, abs=0.05)


def test_ink_on_the_glue_flap(box):
    result = lay(box, floods=[{"panels": BODY + ["glue"], "colour": "paper"}])
    assert "glue" in kinds(result)


def test_drawing_across_a_fold(box):
    result = lay(box, items=[{"panel": "front", "kind": "mark", "x": 70, "y": 20, "width": 30}])
    assert [f["panel"] for f in result["findings"]] == ["front"] and result["findings"][0]["measured_mm"] < 0


def test_mark_that_drifted_from_the_master(box):
    lay(box)
    redraw(box, 'id="mark-1"', 'id="mark-1" data-note="x"')
    assert artwork.check(box)["ok"]
    (box / "mark/master.svg").write_text(MASTER.replace('r="15"', 'r="12"'), encoding="utf-8")
    assert kinds(artwork.check(box)) == ["mark-drift"]


def test_mark_smaller_than_the_size_it_was_checked_at(box):
    result = lay(box, items=[{"panel": "front", "kind": "mark", "x": 25, "y": 20, "width": 20}])
    assert kinds(result) == ["mark-size"]


def test_no_mark_at_all(box):
    assert kinds(lay(box, items=[])) == ["no-mark"]


def test_colour_that_is_not_in_the_record(box):
    lay(box)
    redraw(box, 'fill="#ffffff"', 'fill="#fffffe"')
    assert kinds(artwork.check(box)) == ["colour"]


def test_reversed_mark_keeps_its_shape(box):
    result = lay(box, floods=[{"panels": BODY, "colour": "ink"}],
                 items=[{"panel": "front", "kind": "mark", "x": 25, "y": 20, "width": 30, "recolour": {"ink": "paper"}}])
    assert result["ok"], result["findings"]


def test_text_below_the_smallest_size(box):
    items = [{"panel": "front", "kind": "mark", "x": 25, "y": 20, "width": 30},
             {"panel": "back", "kind": "text", "x": 10, "y": 20, "size_mm": 1.5, "font": "body", "colour": "ink",
              "lines": ["Nhỏ"]}]
    finding, = lay(box, items=items)["findings"]
    assert finding["kind"] == "text-size" and finding["text"] == "Nhỏ" and finding["measured_pt"] == pytest.approx(4.25, abs=0.01)


def test_text_whose_outline_does_not_match_its_words(box):
    lay(box)
    redraw(box, 'data-text="Ngàn"', 'data-text="Ngàn Hoa"')
    assert kinds(artwork.check(box)) == ["text-changed"]


def test_loose_shape(box):
    lay(box)
    redraw(box, "</svg>", '<rect x="100" y="100" width="2" height="2" fill="#ffffff"/></svg>')
    assert kinds(artwork.check(box)) == ["loose"]


def test_different_page(box):
    lay(box)
    redraw(box, 'viewBox="0 0 295.9', 'viewBox="0 0 290.9')
    assert kinds(artwork.check(box)) == ["page"]


def test_unknown_words_in_a_layout_are_refused(box):
    with pytest.raises(compose.LayoutError, match="lidd"):
        lay(box, floods=[{"panels": ["lidd"], "colour": "paper"}])
    with pytest.raises(compose.LayoutError, match="gold"):
        lay(box, floods=[{"panels": ["front"], "colour": "gold"}])
    with pytest.raises(compose.LayoutError, match="sizemm"):
        lay(box, items=[{"panel": "front", "kind": "text", "x": 1, "y": 1, "sizemm": 4, "font": "body", "colour": "ink",
                         "lines": ["a"]}])
    with pytest.raises(compose.LayoutError, match="size_mm"):
        lay(box, items=[{"panel": "front", "kind": "text", "x": 1, "y": 1, "font": "body", "colour": "ink", "lines": ["a"]}])
