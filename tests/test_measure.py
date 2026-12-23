import math

import pytest
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

from design_os_brand import measure


def test_bar_width_is_measured():
    assert measure.narrowest(box(0, 0, 100, 3)) == pytest.approx(3, abs=0.05)
    neck = unary_union([box(0, 0, 30, 30), box(30, 14, 70, 15.2), box(70, 0, 100, 30)])
    assert measure.narrowest(neck) == pytest.approx(1.2, abs=0.05)


def test_dot_is_measured_by_its_diameter():
    assert measure.narrowest(unary_union([box(0, 0, 50, 50), Point(80, 10).buffer(2)])) == pytest.approx(4, abs=0.1)


def test_square_corners_are_not_thin_parts():
    assert measure.thin_spots(box(0, 0, 50, 50), 10) == []


def test_thin_spot_has_its_place_and_width():
    neck = unary_union([box(0, 0, 30, 30), box(30, 14, 70, 15.2), box(70, 0, 100, 30)])
    spots = measure.thin_spots(neck, 2)
    assert len(spots) == 1
    assert spots[0].x == pytest.approx(50, abs=1) and spots[0].y == pytest.approx(14.6, abs=0.3)
    assert spots[0].width == pytest.approx(1.2, abs=0.05)
    assert measure.thin_spots(neck, 1.1) == []


def test_long_sharp_point_is_a_thin_part():
    needle = Polygon([(0, 0), (100, 4), (0, 8)])
    assert len(measure.thin_spots(needle, 2)) == 1


def test_gap_between_two_parts():
    ink = unary_union([box(0, 0, 40, 40), box(40.5, 0, 80, 40)])
    spots = measure.thin_spots(measure.background(ink), 1)
    assert len(spots) == 1 and spots[0].width == pytest.approx(0.5, abs=0.03)
    assert spots[0].x == pytest.approx(40.25, abs=0.1)


def test_small_hole_closes_up():
    ink = Point(50, 50).buffer(40).difference(Point(50, 50).buffer(0.6))
    spots = measure.thin_spots(measure.background(ink), 2)
    assert len(spots) == 1 and spots[0].width == pytest.approx(1.2, abs=0.05)
    assert measure.thin_spots(measure.background(ink), 1) == []


def test_wide_shape_has_no_gap():
    assert measure.thin_spots(measure.background(box(0, 0, 40, 40)), 5) == []


def test_curved_ring():
    ring = Point(0, 0).buffer(50, 64).difference(Point(0, 0).buffer(48.5, 64))
    assert measure.narrowest(ring) == pytest.approx(1.5, abs=0.06)
    assert math.isclose(measure.thin_spots(ring, 2)[0].width, 1.5, abs_tol=0.06)


def test_short_neck_between_two_notches():
    neck = Polygon([(0, 0), (40, 0), (50, 9.7), (60, 0), (100, 0), (100, 20), (60, 20), (50, 10.3), (40, 20), (0, 20)])
    spots = measure.thin_spots(neck, 2)
    assert len(spots) == 1 and spots[0].x == pytest.approx(50, abs=0.2)
    assert measure.narrowest(neck) == pytest.approx(0.6, abs=0.15)


def test_nearly_touching_circles():
    ink = unary_union([Point(0, 0).buffer(20, 64), Point(40.3, 0).buffer(20, 64)])
    assert measure.narrowest(measure.background(ink)) == pytest.approx(0.3, abs=0.12)


@pytest.mark.parametrize("sides", [3, 4, 5, 6, 8, 12, 200])
def test_regular_shapes_have_no_thin_part(sides):
    corners = [(50 * math.cos(2 * math.pi * i / sides), 50 * math.sin(2 * math.pi * i / sides)) for i in range(sides)]
    assert measure.thin_spots(Polygon(corners), 10) == []
    assert measure.thin_spots(measure.background(Polygon(corners)), 10) == []


def test_shapes_that_touch_in_one_point_have_no_width():
    pinch = Polygon([(0, 0), (40, 0), (50, 10), (60, 0), (100, 0), (100, 20), (60, 20), (50, 10.0000001), (40, 20), (0, 20)])
    assert measure.narrowest(pinch) == pytest.approx(0, abs=0.001)


@pytest.mark.parametrize("half_angle", [10, 15, 20, 30])
def test_inner_angle_of_a_letter_is_not_a_gap(half_angle):
    depth = 10
    open_half = depth * math.tan(math.radians(half_angle))
    letter = Polygon([(0, 0), (50 - open_half, 0), (50, depth), (50 + open_half, 0), (100, 0), (100, 20), (0, 20)])
    assert measure.thin_spots(measure.background(letter), 1) == []
    assert measure.narrowest(measure.background(letter)) > 5


@pytest.mark.parametrize("length", [2.5, 4, 40])
def test_short_and_long_slots_are_gaps(length):
    slotted = box(0, 0, 100, 50).difference(box(49.5, 0, 50.5, length))
    spots = measure.thin_spots(measure.background(slotted), 2)
    assert len(spots) == 1 and spots[0].width == pytest.approx(1, abs=0.05)


def test_a_gap_beside_a_small_round_end_is_measured_between_the_edges():
    big, small = Point(0, 0).buffer(5, 128), Point(6 + 0.25, 0).buffer(1, 128)
    bridge = LineString([(0, 0), (0, -12), (6.25, -12), (6.25, 0)]).buffer(0.8)
    spot, = [s for s in measure.thin_spots(measure.background(unary_union([big, small, bridge])), 0.35)]
    assert spot.width == pytest.approx(0.25, abs=0.01)
