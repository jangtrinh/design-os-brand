import math

import pytest

from design_os_brand import svg

HEAD = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100">'


def shapes(body, head=HEAD):
    return svg.read_text(head + body + "</svg>")


def test_plain_shapes_become_areas():
    found = shapes('<rect x="10" y="10" width="20" height="30" fill="#112233"/>'
                   '<circle cx="50" cy="50" r="10" fill="#112233"/>'
                   '<path d="M0 0H10V10H0Z" fill="#112233"/>')
    areas = [round(s.area.area, 2) for s in found.shapes]
    assert areas[0] == 600 and areas[2] == 100
    assert areas[1] == pytest.approx(math.pi * 100, rel=0.001)


def test_arc_commands_stay_round():
    found = shapes('<path d="M40 50 A10 10 0 1 0 60 50 A10 10 0 1 0 40 50Z" fill="#000000"/>')
    assert found.shapes[0].area.area == pytest.approx(math.pi * 100, rel=0.001)


def test_group_moves_and_scales():
    found = shapes('<g transform="translate(10 0) scale(2)"><rect width="5" height="5" fill="#000000"/></g>')
    assert found.shapes[0].area.bounds == (10, 0, 20, 10)
    turned = shapes('<g transform="rotate(90 50 50)"><rect x="50" y="40" width="10" height="5" fill="#000"/></g>')
    assert [round(v, 6) for v in turned.shapes[0].area.bounds] == [55, 50, 60, 60]


def test_overlapping_letters_do_not_get_holes():
    twice = "M0 0H20V20H0Z M10 10H30V30H10Z"
    assert shapes(f'<path d="{twice}" fill="#000"/>').shapes[0].area.area == 700
    assert shapes(f'<path d="{twice}" fill="#000" fill-rule="evenodd"/>').shapes[0].area.area == 600


def test_opposite_direction_makes_a_hole():
    ring = "M0 0H30V30H0Z M10 10V20H20V10Z"
    assert shapes(f'<path d="{ring}" fill="#000"/>').shapes[0].area.area == 800


def test_group_colour_is_inherited_and_ids_are_kept():
    found = shapes('<g id="symbol" fill="#ABCDEF"><path d="M0 0H1V1Z"/></g>')
    assert found.shapes[0].fill == "#abcdef" and found.shapes[0].groups == ("symbol",)


def test_nothing_drawn_for_fill_none():
    assert shapes('<rect width="5" height="5" fill="none"/>').shapes == []


@pytest.mark.parametrize("body, words", [
    ('<text x="1" y="1">a</text>', "<text>"),
    ('<image href="a.png" width="1" height="1"/>', "<image>"),
    ('<script>1</script>', "<script>"),
    ('<style>path{fill:red}</style>', "<style>"),
    ('<use href="#a"/>', "<use>"),
    ('<filter id="f"/>', "<filter>"),
    ('<linearGradient id="g"/>', "<linearGradient>"),
    ('<foreignObject/>', "<foreignObject>"),
    ('<path d="M0 0H1V1Z" fill="url(#g)"/>', "url("),
    ('<path d="M0 0H1V1Z" stroke="#000"/>', "stroke"),
    ('<path d="M0 0H1V1Z" style="fill:#000"/>', "style"),
    ('<path d="M0 0H1V1Z" opacity="0.5"/>', "opacity"),
    ('<path d="M0 0H1V1Z" fill-opacity="0.5"/>', "opacity"),
    ('<path d="M0 0H1V1Z" onclick="x()"/>', "onclick"),
    ('<path d="M0 0H1V1Z" mask="url(#m)"/>', "mask"),
    ('<path d="M0 0H1V1Z" fill="red"/>', "'red'"),
    ('<path d="M0 0H1V1Z"/>', "no fill"),
    ('<path d="M0 0 Q" fill="#000"/>', "path data"),
    ('<path d="M0 0H5" fill="#000"/>', "no area"),
    ('<svg width="10" height="10" viewBox="0 0 1000 1000"><path d="M0 0H900V1H0Z" fill="#000"/></svg>', "inside another"),
    ('<g transform="rotate()"><path d="M0 0H1V1Z" fill="#000"/></g>', "'rotate()' cannot be read"),
    ('<path transform="matrix(1 2)" d="M0 0H1V1Z" fill="#000"/>', "cannot be read"),
])
def test_unsafe_or_unprintable_parts_are_named(body, words):
    with pytest.raises(svg.SvgError) as error:
        shapes(body)
    assert words in str(error.value)


def test_all_problems_are_listed_at_once():
    with pytest.raises(svg.SvgError) as error:
        shapes('<text>a</text><image/>')
    assert "<text>" in str(error.value) and "<image>" in str(error.value)


def test_entities_and_missing_view_box_are_refused():
    with pytest.raises(svg.SvgError, match="DOCTYPE"):
        svg.read_text('<!DOCTYPE svg [<!ENTITY a "b">]>' + HEAD + "</svg>")
    with pytest.raises(svg.SvgError, match="viewBox"):
        svg.read_text('<svg xmlns="http://www.w3.org/2000/svg"/>')
    with pytest.raises(svg.SvgError, match="not valid"):
        svg.read_text("<svg")
