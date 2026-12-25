"""The drinkware and the bag without Blender: sizes, where a print lands, and one broken input for each check."""
import struct
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).parents[1] / "studio"))
from goods import bag, cup, values  # noqa: E402


def png(folder, wide, high, name="art.png"):
    """Only the header, which is all the checks read."""
    file = folder / name
    file.write_bytes(b"\x89PNG\r\n\x1a\n" + struct.pack(">I4sII", 13, b"IHDR", wide, high))
    return str(file)


def goods(folder, kind="mug", width=60, tall=30, at=(0, 20), process="uv-print", size=None, face="round"):
    one = {"id": "art", "face": face, "process": process, "png": png(folder, width * 10, tall * 10), "page": [0, 0, width, tall],
           "width_mm": width, "at": list(at)}
    return {"id": "thing", "kind": kind, "prints": [one], **({"size": size} if size else {})}


def test_each_vessel_has_a_default_size_and_a_straight_band():
    for kind in cup.KINDS:
        body = cup.shape({"id": "x", "kind": kind})
        low, up = body["band"]
        assert 0 < low < up <= body["top"] <= body["high"]
        assert body["radius"] * 2 == values.SIZES[kind]["wide"]


def test_a_size_of_the_brand_replaces_the_default():
    body = cup.shape({"id": "x", "kind": "mug", "size": {"wide": 90}})
    assert (body["radius"], body["high"]) == (45, values.SIZES["mug"]["high"])


def test_a_print_is_placed_from_the_front_and_down_from_the_face_top(tmp_path):
    one, = cup.placed(goods(tmp_path, at=(-40, 20)))
    assert (one["middle"], one["width"]) == (-40, 60)
    assert (one["top"], one["bottom"]) == (96 - 20, 96 - 50)


def test_on_a_bottle_the_face_ends_under_the_shoulder(tmp_path):
    one, = cup.placed(goods(tmp_path, "bottle", process="engraving", at=(0, 10)))
    assert one["top"] == 235 - cup.CAP - cup.SHOULDER - 10


def test_a_wrap_may_pass_the_back_of_a_mug(tmp_path):
    assert cup.placed(goods(tmp_path, width=220, at=(-66, 20)))


def test_the_shape_is_one_closed_wall_with_thickness():
    body = cup.shape({"id": "x", "kind": "mug"})
    pieces = cup.profile(body)
    for (first, _), (then, _) in zip(pieces, pieces[1:]):
        assert first[-1] == pytest.approx(then[0])
    assert pieces[0][0][0][0] == 0 and pieces[-1][0][-1][0] == 0
    assert min(r for r, z in pieces[-1][0] if z > 30) == pytest.approx(body["radius"] - body["wall"])


@pytest.mark.parametrize("change, word", [
    ({"size": {"wide": 20}}, "from 40 to 160 mm"),
    ({"size": {"tall": 90}}, "no size called"),
    ({"face": "back"}, "no face called"),
    ({"process": "woven"}, "nobody puts"),
    ({"width": 300, "at": (0, 20)}, "does not go round"),
    ({"at": (0, 1)}, "straight wall"),
    ({"tall": 90}, "straight wall"),
    ({"at": (60, 20)}, "under the handle"),
])
def test_what_cannot_be_made_is_named(tmp_path, change, word):
    with pytest.raises(values.GoodsError, match=word):
        cup.placed(goods(tmp_path, **change))


def test_a_cup_has_no_handle_to_hit(tmp_path):
    assert cup.placed(goods(tmp_path, "cup", at=(66, 20)))


def test_a_stretched_or_broken_png_is_refused(tmp_path):
    thing = goods(tmp_path)
    thing["prints"][0]["png"] = png(tmp_path, 600, 600, "square.png")
    with pytest.raises(values.GoodsError, match="stretched"):
        cup.placed(thing)
    thing["prints"][0]["png"] = str(tmp_path / "gone.png")
    with pytest.raises(values.GoodsError, match="cannot be read"):
        cup.placed(thing)
    (tmp_path / "gone.png").write_text("<svg/>")
    with pytest.raises(values.GoodsError, match="not a PNG"):
        cup.placed(thing)


def test_a_kind_of_another_maker_is_refused():
    with pytest.raises(values.GoodsError, match="not a bag"):
        cup.shape({"id": "x", "kind": "bag"})


def test_the_cache_name_changes_with_the_shape_values():
    size = values.SIZES["bag"]
    assert values.kept("bag", size, ".npz") == values.kept("bag", dict(size), ".npz")
    assert values.kept("bag", size, ".npz") != values.kept("bag", {**size, "wide": 400}, ".npz")


def tote(folder, **given):
    given = {"width": 240, "tall": 150, "at": (0, 120), "process": "screen-print", "face": "front", **given}
    return goods(folder, "bag", **given)


def test_a_bag_shows_the_chosen_face_and_keeps_the_other(tmp_path):
    body = bag.layout(tote(tmp_path), "back")
    assert (body["wide"], body["high"], body["handle"], body["strap"]) == (380, 420, 300, 28)
    assert body["seen"] == [] and body["other"][0]["box"] == [-120, 120, 120, 270]


@pytest.mark.parametrize("change, seen, word", [
    ({"width": 370}, "front", "between its seams"),
    ({"at": (0, 10)}, "front", "between its seams"),
    ({"at": (0, 40)}, "front", "sewn end of a handle"),
    ({"face": "side"}, "front", "no side panel"),
    ({}, "side", "no side panel"),
    ({"size": {"wide": 100}}, "front", "from 150 to 800 mm"),
    ({"size": {"strap": 90}}, "front", "strap"),
])
def test_what_a_bag_cannot_be_is_named(tmp_path, change, seen, word):
    with pytest.raises(values.GoodsError, match=word):
        bag.layout(tote(tmp_path, **change), seen)


def test_a_stretched_png_is_refused_on_a_bag(tmp_path):
    thing = tote(tmp_path)
    thing["prints"][0]["png"] = png(tmp_path, 100, 100, "square.png")
    with pytest.raises(values.GoodsError, match="stretched"):
        bag.layout(thing)


@pytest.mark.parametrize("hang", [False, True])
def test_folds_keep_the_width_of_a_print_and_never_cross_the_layers(hang):
    body = bag.layout({"id": "x", "kind": "bag"})
    at = bag.surface(body, seed=3, hang=hang)
    u = np.linspace(190 - 120, 190 + 120, 400)
    for v in (60, 130, 270):
        row = at(u, np.full_like(u, v))
        assert np.linalg.norm(np.diff(row, axis=0), axis=1).sum() == pytest.approx(240, rel=0.01)
    uu, vv = np.meshgrid(np.linspace(0, 380, 90), np.linspace(0, 420, 90))
    seen, other = at(uu, vv, 0), at(uu, vv, 1)
    gap = (other[..., 1] - seen[..., 1]) if hang else (seen[..., 2] - other[..., 2])
    assert gap.min() > 1.2 and min(seen[..., 2].min(), other[..., 2].min()) > 0


@pytest.mark.parametrize("hang", [False, True])
def test_folds_keep_the_height_of_a_print(hang):
    body = bag.layout({"id": "x", "kind": "bag"})
    at = bag.surface(body, seed=3, hang=hang)
    v = np.linspace(120, 280, 300)
    for u in (80, 114, 150, 190, 230, 266, 300):
        column = at(np.full_like(v, u), v)
        assert np.linalg.norm(np.diff(column, axis=0), axis=1).sum() == pytest.approx(160, rel=0.03), u


@pytest.mark.parametrize("hang", [False, True])
def test_a_handle_is_sewn_to_the_face_and_stays_above_the_table(hang):
    body = bag.layout({"id": "x", "kind": "bag"})
    at = bag.surface(body, hang=hang)
    for layer in (0, 1):
        line, side, run = bag.handle_path(body, at, layer, hang)
        assert line[:, 2].min() >= bag.STRAP_THICK / 2 - 1e-6 and run[-1] > 2 * body["handle"]
        assert np.linalg.norm(side, axis=1) == pytest.approx(body["strap"] / 2)
        if hang or not layer:
            assert np.linalg.norm(line[0] - at(0.3 * 380, bag.SEWN, layer)) < 5


def test_the_same_seed_gives_the_same_folds():
    body = bag.layout({"id": "x", "kind": "bag"})
    assert bag.creases(body, 4, False) == bag.creases(body, 4, False) != bag.creases(body, 5, False)


def test_the_wall_is_straight_wherever_a_print_may_stand():
    for kind in cup.KINDS:
        body = cup.shape({"id": "x", "kind": kind})
        low, up = body["band"]
        outer = [spot for piece, skin in cup.profile(body) if skin == 0 for spot in piece]
        curved = [z for r, z in outer if r < body["radius"] - 1e-6]
        assert not [z for z in curved if low - 1e-6 < z < up - 0.6 and z < body["top"]], kind
