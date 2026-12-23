"""Print artwork stood up in space: the right place, the right side, and the view through a hole."""
import json
import re

import pytest

from design_os_brand import dieline, poses, record as rec


def lines(group, rows):
    return f'<g id="{group}">' + "".join(f'<line x1="{a}" y1="{b}" x2="{c}" y2="{d}"/>' for a, b, c, d in rows) + "</g>"


CARD = lines("CUT", [(0, 0, 60, 0), (60, 0, 60, 30), (60, 30, 0, 30), (0, 30, 0, 0),
                     (30, 10, 50, 10), (50, 10, 50, 20), (50, 20, 30, 20), (30, 20, 30, 10)]) + lines("CREASE", [(20, 0, 20, 30)])
NAMES = '<g id="NAMES"><circle id="spine" cx="10" cy="15"/><circle id="leaf" cx="25" cy="5"/><circle id="hole-road" cx="40" cy="15"/></g>'


@pytest.fixture
def card(brand):
    page = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 60 30">'
    (brand / "box/card.svg").write_text(f"{page}{CARD}{NAMES}</svg>", encoding="utf-8")
    (brand / "box/card-art.svg").write_text(f'{page}<g id="background"><path d="M0 0H60V30H0Z" fill="#112233"/></g></svg>', encoding="utf-8")
    data = rec.load(brand)
    data["surfaces"][0].update(id="card", artwork="box/card-art.svg",
                               dieline={"generator": "hand", "style": "drawn", "size_mm": {"width": 60, "height": 30}, "svg": "box/card.svg"})
    rec.save(brand, data)
    return brand


LEAF = {"surface": "card", "panel": "leaf", "at": [0, 0, 30], "across": [1, 0, 0], "down": [0, 0, -1]}


def numbers(path):
    return [tuple(float(v) for v in pair) for pair in re.findall(r"[ML]([-\d.]+) ([-\d.]+)", path)]


def test_a_hole_is_cut_out_of_its_panel_and_is_not_a_panel(card):
    cut = rec.load(card)["surfaces"][0]["dieline"]
    form = dieline.read(card / cut["svg"], cut["style"], cut["size_mm"])
    assert set(form.panels) == {"spine", "leaf"}
    assert form.panels["leaf"].area == 40 * 30 - 200 and form.blank.area == 60 * 30 - 200


def test_a_face_stands_where_the_file_says(card):
    _, body, (left, top, right, bottom) = poses.view(card, {"turn": 0, "tilt": 0, "faces": [LEAF]})
    assert (left, top, right, bottom) == pytest.approx((0, -30, 40, 0))
    assert numbers(body)[:1] and max(x for x, _ in numbers(body)) == pytest.approx(40)


def test_the_print_shows_from_the_front_and_bare_board_from_behind(card):
    front = poses.view(card, {"faces": [LEAF]})[1]
    behind = poses.view(card, {"turn": 212, "faces": [LEAF]})[1]
    assert "#art-card" in front and "#art-card" not in behind and poses.BOARD in behind


def test_the_hole_stays_open_in_the_picture(card):
    defs, body, _ = poses.view(card, {"faces": [LEAF]})
    assert re.search(r'<clipPath id="clip-card-leaf"><path d="M[^M]+M[^"]+" clip-rule="evenodd"', defs)
    assert body.count('fill-rule="evenodd"') == 2


def test_nearer_faces_are_drawn_later_and_a_layer_wins_over_distance(card):
    far, near = {**LEAF, "at": [0, 40, 30]}, {**LEAF, "at": [0, 0, 30]}
    order = lambda faces: [m for m in re.findall(r'matrix\(\S+ \S+ \S+ \S+ (\S+) ', poses.view(card, {"faces": faces})[1])]
    assert order([near, far]) == order([far, near])
    assert order([near, {**far, "layer": 1}]) == order([near, far])[::-1]


def test_the_light_turns_with_the_viewer(card):
    shade = lambda turn, face: re.findall(r'fill-opacity="([\d.]+)"', poses.view(card, {"turn": turn, "faces": [face]})[1])
    behind = {**LEAF, "at": [40, 0, 30], "across": [-1, 0, 0]}
    assert shade(32, LEAF) == shade(212, behind)


@pytest.mark.parametrize("change, words", [
    ({"across": [2, 0, 0]}, "square to each other"),
    ({"down": [0.6, 0, -0.8]}, "square to each other"),
    ({"panel": "lid"}, "has no panel lid"),
    ({"colour": "red"}, "look at colour"),
])
def test_a_face_that_would_lie_is_refused(card, change, words):
    with pytest.raises(poses.PoseError, match=words):
        poses.view(card, {"name": "open", "faces": [{**LEAF, **change}]})


def test_a_sheet_holds_every_position_at_one_scale(card):
    plan = {"poses": [{"name": "shut", "faces": [LEAF]}, {"name": "open", "faces": [LEAF, {"points": [[0, 0, 0], [40, 0, 0], [40, -20, 0]], "fill": "#ffffff"}]}]}
    (card / "box/poses.json").write_text(json.dumps(plan), encoding="utf-8")
    text = poses.sheet(card, "box/poses.json")
    assert text.count("<defs>") == 2 and "p1-art-card" in text and "p2-art-card" in text and "scale(" not in text


def test_an_empty_plan_is_refused(card):
    (card / "box/poses.json").write_text('{"poses": []}', encoding="utf-8")
    with pytest.raises(poses.PoseError, match="at least one pose"):
        poses.sheet(card, "box/poses.json")
