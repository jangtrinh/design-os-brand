"""Find where a shape is thinner than a limit, and how thin it is there.

Three views of the same question, because each one misses what another finds:
walls between two outlines (exact distance), necks where a shape splits when worn down,
and pieces that vanish when everything thinner than the limit is wiped away.
The four constants describe shapes, not printing. Printing limits come from the knowledge pack.
"""
from dataclasses import dataclass
from itertools import combinations

from shapely.geometry import Point, Polygon, box
from shapely.ops import nearest_points, polylabel

ROUND = 32
DUST = 0.005
BAR = 0.7
NEEDLE = 6


@dataclass
class Spot:
    x: float
    y: float
    width: float


def _pieces(area):
    if isinstance(area, Polygon):
        return [] if area.is_empty else [area]
    return [part for child in getattr(area, "geoms", []) for part in _pieces(child)]


def _walls(area, limit):
    """Two outlines of one piece closer than the limit: a wall, or a gap when `area` is the background."""
    for piece in _pieces(area):
        for one, other in combinations([piece.exterior, *piece.interiors], 2):
            width = one.distance(other)
            if width < limit:
                a, b = nearest_points(one, other)
                yield Spot((a.x + b.x) / 2, (a.y + b.y) / 2, width)


def _necks(area, limit):
    """Places where one piece falls apart when half the limit is worn off every edge."""
    for piece in _pieces(area):
        parts = _pieces(piece.buffer(-limit / 2, ROUND))
        for index, part in enumerate(parts[1:], 1):
            a, b = min((nearest_points(part, other) for other in parts[:index]), key=lambda p: p[0].distance(p[1]))
            yield Spot((a.x + b.x) / 2, (a.y + b.y) / 2, _neck_width(piece, a, b, limit))


def _neck_width(piece, a, b, limit):
    """The widest round tool that still passes from a to b."""
    low, high = 0.0, limit
    while high - low > limit * 0.01:
        middle = (low + high) / 2
        # a and b stay inside after a smaller cut, because they were inside after the cut of the full limit
        joined = any(part.covers(a) and part.covers(b) for part in _pieces(piece.buffer(-middle / 2, ROUND).buffer(1e-9)))
        low, high = (middle, high) if joined else (low, middle)
    return low


def _lost(area, limit, needles=True):
    """Pieces that vanish: dots, bars, slots, and points so long that a real length goes missing.

    A plain corner also loses its tip, at every size, in every letter M or A. It ends in nothing, so it fills
    about half of the space in front of its mouth. A bar or a slot fills nearly all of it.
    """
    kept = area.buffer(-limit / 2, ROUND).buffer(limit / 2 * 1.001, ROUND)
    for piece in _pieces(area.difference(kept)):
        if 4 * piece.area / piece.length < limit * DUST:
            continue
        mouth = piece.buffer(limit * 0.01).intersection(kept)
        if len(_pieces(mouth)) != 1:
            yield piece
            continue
        reach = _reach(piece, kept, limit)
        if reach > limit and (piece.area > BAR * reach * mouth.length / 2 or needles and reach > NEEDLE * limit):
            yield piece


def _reach(piece, kept, limit):
    points = piece.exterior.segmentize(max(limit / 4, piece.length / 400)).coords
    return max(kept.distance(Point(p)) for p in points)


def _as_spot(piece):
    low_x, low_y, high_x, high_y = piece.bounds
    middle = polylabel(piece, max(min(high_x - low_x, high_y - low_y) / 200, 1e-9))
    return Spot(middle.x, middle.y, 2 * piece.exterior.distance(middle))


def thin_spots(area, limit):
    """Places where `area` is thinner than `limit`, thinnest first. One place is reported once."""
    points = [*_walls(area, limit), *_necks(area, limit)]
    spots = []
    for piece in _lost(area, limit):
        spot, around = _as_spot(piece), piece.buffer(limit)
        same = [p for p in points if around.contains(Point(p.x, p.y))]
        points = [p for p in points if p not in same]
        spot.width = min([spot.width, *(p.width for p in same)])
        spots.append(spot)
    for point in sorted(points, key=lambda p: p.width):
        if all(Point(point.x, point.y).distance(Point(s.x, s.y)) > limit for s in spots):
            spots.append(point)
    return sorted(spots, key=lambda s: s.width)


def narrowest(area, precision=0.002):
    """The width at which something is first lost, found by halving. It does not depend on any limit."""
    low_x, low_y, high_x, high_y = area.bounds
    low, high = 0.0, max(high_x - low_x, high_y - low_y)
    exact = min((spot.width for spot in _walls(area, high)), default=high)
    if exact == 0:
        return 0.0
    high = min(high, exact)

    def loses(width):
        return any(True for _ in _necks(area, width)) or any(True for _ in _lost(area, width, needles=False))

    if not loses(high):
        return high
    nothing = high * 1e-5
    while high - low > precision * high:
        if high < nothing:
            return 0.0
        middle = (low + high) / 2
        low, high = (low, middle) if loses(middle) else (middle, high)
    return (low + high) / 2


def background(ink):
    """Everything around and inside the ink, with a margin wide enough that the frame itself is never a gap."""
    low_x, low_y, high_x, high_y = ink.bounds
    margin = 2 * max(high_x - low_x, high_y - low_y)
    return box(low_x - margin, low_y - margin, high_x + margin, high_y + margin).difference(ink)
