from types import SimpleNamespace

import pytest
from shapely.geometry import MultiPolygon, Polygon, box as frame
from shapely.ops import unary_union

from boxes import BODY, box, fixed_limits, kinds, lay  # noqa: F401
from design_os_brand import artwork, compose, record as rec

WIDE = 251
HILL = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 251 40"><path d="M0 10C60 -10 190 30 251 {end}V40H0Z" '
        'fill="#dd9933"/></svg>')
FLOOD = [{"panels": BODY + ["lid", "lid-tuck", "base", "base-tuck"], "colour": "paper"}]


@pytest.fixture
def scene(box):
    def run(end=10, **change):
        (box / "box/hill.svg").write_text(HILL.format(end=end), encoding="utf-8")
        art = artwork.load(box, rec.load(box)["surfaces"][0]) if (box / "box/artwork.svg").read_text().startswith("<svg") else None
        width = sum(p.bounds[2] - p.bounds[0] for n, p in art.box.panels.items() if n in BODY) if art else WIDE
        plan = {"panels": BODY, "file": "box/hill.svg", "x": 0, "y": 80, "width": width, "wraps": True, **change}
        return lay(box, floods=FLOOD, scenes=[plan])
    lay(box)
    return run


def test_a_scene_runs_behind_all_four_sides(box, scene):
    result = scene()
    assert result["ok"], result["findings"]
    art = artwork.load(box, rec.load(box)["surfaces"][0])
    hill = unary_union([s.area for s in art.grounds if s.fill == "#dd9933"])
    assert all(hill.intersection(art.box.panels[n]).area > 100 for n in BODY)
    assert hill.intersection(art.box.panels["base"]).area == pytest.approx(0, abs=0.01)


def test_a_scene_that_does_not_meet_itself(scene):
    finding, = [f for f in scene(end=18)["findings"] if f["kind"] == "seam-step"]
    assert finding["measured_mm"] == pytest.approx(8, abs=0.5)


def test_a_scene_that_does_not_wrap_may_end_anywhere(scene):
    assert "seam-step" not in kinds(scene(end=18, wraps=False))


def test_text_contrast_is_judged_on_the_scene(box, scene):
    scene()
    word = {"panel": "front", "kind": "text", "x": 25, "y": 112, "size_mm": 4, "font": "body", "colour": "paper", "lines": ["Trà"]}
    mark = {"panel": "front", "kind": "mark", "x": 25, "y": 20, "width": 30}
    result = lay(box, floods=FLOOD, items=[mark, word],
                 scenes=[{"panels": BODY, "file": "box/hill.svg", "x": 0, "y": 80, "width": 252}])
    assert [f["advice"] for f in result["findings"] if f["kind"] == "contrast"] == ["#ffffff on #dd9933 is hard to read"]


def test_a_white_road_drawn_over_the_ink_is_not_missing_bleed(box, scene):
    scene()
    road = '<path d="M90 60L120 60L160 20L150 20Z" fill="#ffffff"/></svg>'
    (box / "box/hill.svg").write_text(HILL.format(end=10).replace("</svg>", road), encoding="utf-8")
    plan = {"panels": BODY, "file": "box/hill.svg", "x": 0, "y": 80, "width": 251, "wraps": True}
    assert "bleed" not in kinds(lay(box, floods=FLOOD, scenes=[plan]))


def test_scene_fields_are_checked(box, scene):
    with pytest.raises(compose.LayoutError, match="unknown field colour"):
        scene(colour="sun")


def test_the_mark_in_one_colour_is_still_the_mark(box):
    dark = [{"panels": BODY, "colour": "ink"}]
    mark = {"panel": "front", "kind": "mark", "x": 25, "y": 20, "width": 30, "recolour": {"ink": "paper", "sun": "paper"}}
    assert "mark-drift" not in kinds(lay(box, floods=dark, items=[mark]))


def test_a_picture_cut_at_the_edge_leaves_no_crumb():
    hill, crumb = frame(0, 0, 10, 12), frame(20, 9.9, 20.2, 12)
    shape = SimpleNamespace(area=MultiPolygon([hill, crumb]), fill="#000000", even_odd=False)
    assert compose._Page.clipped(shape, (1, 0, 0), frame(0, 0, 30, 10), {}, "").count("M") == 1


def test_one_shape_is_always_the_same_text():
    """Another machine gives the parts back in another order, from another corner, the other way round."""
    ring, hole = [(0, 0), (9, 0), (9, 9), (0, 9)], [(2, 2), (2, 4), (4, 4), (4, 2)]
    first, second = Polygon(ring, [hole, [(6, 6), (6, 8), (8, 8), (8, 6)]]), frame(20.0004, 0, 30, 5)
    again = Polygon((ring[2:] + ring[:2])[::-1], [[(8, 8), (8, 6), (6, 6), (6, 8)], hole[::-1]])
    moved = Polygon([(30, 5), (20.0001, 5), (20.0001, 0), (30, 0)])
    text = compose.path_of(MultiPolygon([first, second]))
    assert text == compose.path_of(MultiPolygon([moved, again])) and text.count("Z") == 4
    assert compose.path_of(first) != compose.path_of(Polygon(ring))
