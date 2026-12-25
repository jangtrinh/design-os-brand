"""The shirt and the cap without Blender: values, defaults, where a print may stand, the cache key, and one broken input for each check."""
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "studio/goods"))

import cap  # noqa: E402
import drape  # noqa: E402
import values  # noqa: E402


def art(face="back", process="screen-print", width=260, at=(0, 80), page=(0, 0, 260, 300)):
    return {"id": "mark", "face": face, "process": process, "png": "mark.png", "page": list(page), "width_mm": width, "at": list(at)}


def shirt(*prints, **size):
    return {"id": "tee", "kind": "shirt", "cloth": "#f3f1ec", "size": size, "prints": list(prints)}


def hat(*prints, **size):
    return {"id": "hat", "kind": "cap", "cloth": "#d8d0bc", "size": size, "prints": list(prints)}


def test_shirt_takes_usual_sizes_and_faces_its_print_up():
    shape = drape.shape_of(shirt(art("front", at=(0, 60))), {})
    assert (shape["chest"], shape["long"], shape["sleeve"], shape["face"]) == (580, 720, "short", "front")
    assert drape.shape_of(shirt(), {})["face"] == "back"


def test_print_is_measured_down_from_the_collar_seam():
    shape = drape.shape_of(shirt(art()), {})
    top = drape.top_of("back", 720)
    assert shape["zones"] == [[-130.0, round(top + 80, 1), 130.0, round(top + 380, 1)]]
    assert drape.top_of("front", 720) > top > 0


def test_cache_key_follows_the_shape_and_not_the_colour():
    one = drape.cache_file(drape.shape_of(shirt(art()), {}))
    other = {**shirt(art()), "cloth": "#000000"}
    assert drape.cache_file(drape.shape_of(other, {})) == one
    assert drape.cache_file(drape.shape_of(shirt(art()), {"seed": 3})) != one
    assert drape.cache_file(drape.shape_of(shirt(art()), {"fold": 0.5})) != one
    assert drape.cache_file(drape.shape_of(shirt(art(), chest=600), {})) != one


@pytest.mark.parametrize("goods, item, says", [
    (shirt(chest=900), {}, "chest"),
    (shirt(long=100), {}, "long"),
    (shirt(sleeve="none"), {}, "sleeve"),
    (shirt(waist=1), {}, "no size called"),
    (shirt(), {"face": "side"}, "back or its front"),
    (shirt(), {"fold": 9}, "fold"),
    (shirt(art(width=700)), {}, "does not fit"),
    (shirt(art(at=(0, 600))), {}, "does not fit"),
    (shirt(art(width=10_000_000)), {}, "does not fit"),
    (shirt(art(process="engraving")), {}, "nobody puts"),
    (shirt(art(face="sleeve")), {}, "no face called"),
    (shirt(art("side", width=16, at=(0, 340), page=(0, 0, 16, 16))), {}, "woven label"),
])
def test_shirt_refuses(goods, item, says):
    with pytest.raises(values.GoodsError, match=says):
        drape.shape_of(goods, item)


def test_pattern_scales_with_the_size():
    small = drape.Pattern(drape.shape_of(shirt(chest=500, long=650), {}))
    usual = drape.Pattern(drape.shape_of(shirt(), {}))
    assert small.pit[0] == pytest.approx(usual.pit[0] * 500 / 580)
    assert small.hem[:, 1].max() == pytest.approx(usual.hem[:, 1].max() * 650 / 720)


def test_crown_goes_round_the_head_and_the_visor_meets_it():
    crown = cap.Crown(580, 105)
    th = np.linspace(-np.pi, np.pi, 2001)
    ring = np.stack([crown.a * np.sin(th), crown.b * np.cos(th)], 1)
    assert np.linalg.norm(np.diff(ring, axis=0), axis=1).sum() == pytest.approx(580, rel=0.01)
    assert crown.plain(np.array(0.0), np.array(1.0))[2] == pytest.approx(128)
    assert crown.rim_z(np.array(0.0)) == pytest.approx(crown.rim_front(0.0))


def test_cap_pattern_returns_to_the_same_place():
    panel = cap.Panel(cap.Crown(580, 105), 0)
    spots = np.array([[0.0, 60.0], [-30.0, 80.0], [35.0, 100.0]])
    th, t = panel.angles(spots)
    assert np.abs(panel.pattern(th, t) - spots).max() < 0.5


def test_cap_takes_usual_sizes_and_a_mark_on_the_front():
    mark = art("front", "embroidery", 70, (0, 58), (0, 0, 80, 50))
    assert cap.shape_of(hat(mark), {}) == {"round": 580, "front": 105, "face": "front"}


@pytest.mark.parametrize("goods, item, says", [
    (hat(round=900), {}, "round"),
    (hat(front=20), {}, "front"),
    (hat(), {"face": "top"}, "no face called"),
    (hat(art("front", "embroidery", 70, (0, 2), (0, 0, 80, 50))), {}, "below the button"),
    (hat(art("front", "embroidery", 200, (0, 40), (0, 0, 200, 50))), {}, "wider than"),
    (hat(art("front", "sublimation", 70, (0, 58), (0, 0, 80, 50))), {}, "nobody puts"),
])
def test_cap_refuses(goods, item, says):
    with pytest.raises(values.GoodsError, match=says):
        cap.shape_of(goods, item)


@pytest.mark.parametrize("face", ["back", "front"])
def test_the_check_and_the_cut_piece_share_their_seams(face):
    pattern, outline = drape.Pattern(drape.shape_of(shirt(chest=640, long=760), {"face": face})), values.placing.body(face, 640, 760)
    for seam in (pattern.shoulder[:-1], pattern.armhole[1:], pattern.side, pattern.neck(0)[0]):
        assert max(abs(values.placing.room(outline, *spot)) for spot in seam) < 0.1
    assert values.placing.room(outline, 0, 430) == pytest.approx(320, abs=2) and values.placing.room(outline, 400, 400) < 0


def test_what_blender_reads_needs_no_library():
    """Blender brings its own Python, with numpy and without the libraries of this package."""
    import ast
    for path in (Path(values.placing.__file__), Path(values.__file__)):
        names = {alias.name.split(".")[0] for line in ast.walk(ast.parse(path.read_text(encoding="utf-8"))) if isinstance(line, ast.Import) for alias in line.names}
        names |= {line.module.split(".")[0] for line in ast.walk(ast.parse(path.read_text(encoding="utf-8"))) if isinstance(line, ast.ImportFrom)}
        assert names <= {"functools", "math", "hashlib", "json", "sys", "tempfile", "pathlib", "design_os_brand"}, path.name
