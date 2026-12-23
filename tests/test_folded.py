from pathlib import Path

import pytest

from design_os_brand import dieline, folded

SIZE = {"width": 80, "depth": 45, "height": 120}


@pytest.fixture
def tuck():
    return dieline.read(Path(__file__).parent / "data/tuck-box-80x45x120.svg", "tuck-box", SIZE)


def place(matrix, point):
    a, b, c, d, e, f = matrix
    return a * point[0] + c * point[1] + e, b * point[0] + d * point[1] + f


def test_neighbouring_panels_meet_on_their_shared_fold(tuck):
    edges = {}
    for side, (one, two) in folded.VIEWS.items():
        for name in (one, two, "top"):
            flat, space = folded._corners(tuck, SIZE, name)
            edges[side, name] = folded._matrix(flat, [folded._seen(p, SIZE, side) for p in space])
    front, right, lid = (tuck.panels[n].bounds for n in ("front", "right", "lid"))
    assert place(edges["front", "front"], (front[2], front[1])) == pytest.approx(place(edges["front", "right"], (right[0], right[1])), abs=0.01)
    assert place(edges["front", "front"], (front[0], front[1])) == pytest.approx(place(edges["front", "top"], (lid[0], lid[3])), abs=0.01)
    back, left = tuck.panels["back"].bounds, tuck.panels["left"].bounds
    assert place(edges["back", "back"], (back[2], back[3])) == pytest.approx(place(edges["back", "left"], (left[0], left[3])), abs=0.01)


def test_letters_are_never_mirrored(tuck):
    for side, names in folded.VIEWS.items():
        for name in names:
            flat, space = folded._corners(tuck, SIZE, name)
            a, b, c, d, *_ = folded._matrix(flat, [folded._seen(p, SIZE, side) for p in space])
            assert a * d - b * c > 0 and a > 0 and d > 0, name


def test_the_drawing_reuses_the_artwork(tuck):
    svg, bounds = folded.view(tuck, SIZE, "front")
    assert svg.count('<use href="#art"') == 3 and bounds[2] > bounds[0]
