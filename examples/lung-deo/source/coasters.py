"""Nối đường: four coasters of 90 mm. Any edge of any one meets any edge of any other, so the road always goes on.

    python source/coasters.py            writes coasters/ and the surface coasters in brand.json
    python source/coasters.py --prove    plants one fault for each check and shows that each check stops

The land is cut from the level lines of cos(2 pi x / 90) + cos(2 pi y / 90). On every edge that is the same curve, a mirror image about its
middle, and every level line crosses the edge at a right angle. The bumps that make the four differ are multiplied by a window that is zero,
and flat, on the edge. Past the edge the field mirrors itself, so a crooked cut still joins.
"""
import copy
import math
import sys

import numpy as np
from shapely import affinity, remove_repeated_points
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

from halfway import below
from land import BUD, LEAF, OFF, PAPER, PINE, Piece, judged, limit, parts, proved, read, seen_along, smooth, told, turned_over, widest, words

FOLDER = IDENT = "coasters"
SIDE, HALF = 90.0, 45.0
ROAD, ROW = 8.4, 0.95
GUTTER = 10.0                    # between two coasters on the sheet: room for the bleed of both
STEP = 0.25                      # grid of the field
MARK = 58
SQUARE, REACH = box(-HALF, -HALF, HALF, HALF), box(-HALF - OFF, -HALF - OFF, HALF + OFF, HALF + OFF)

across = lambda y: -1 + math.cos(2 * math.pi * y / SIDE)          # the level that crosses an edge y mm from its middle
inside = lambda x: 1 + math.cos(2 * math.pi * x / SIDE)
TO_CORNER = [across(y) for y in (8.6, 12.4, 16.2, 20.0, 23.8, 27.6, 31.4, 35.2, 39.0)]
TO_MIDDLE = [inside(x) for x in (35, 31.2, 27.4, 23.6, 19.8, 16, 12.2, 8.4, 4.6)]
DARK, LIGHT = across(25.7), inside(25.5)


def way(start, *points, end=None):
    """A road from one edge to another. It runs straight outside the coaster and for the first 7 mm inside, so it crosses the edge at a right angle."""
    out = {"top": (0, 1), "bottom": (0, -1), "right": (1, 0), "left": (-1, 0)}
    run = lambda edge: [(out[edge][0] * r, out[edge][1] * r) for r in (62, 54, HALF, 38)]
    return smooth(run(start) + list(points) + (run(end)[::-1] if end else []))


def arc(x, y, first, last, r, n):
    return [(x + r * math.cos(a), y + r * math.sin(a)) for a in np.radians(np.linspace(first, last, n))]


RING = 37.4                      # middle of the road round the glass; its inside is the foot of a 66 mm glass
WINDING = [(-26, -3.5), (-12, -9), (0, 0), (12, 9), (26, 3.5)]
KINDS = {                        # every coaster has a road at the middle of all four edges
    "bend": ([way("top", (4.5, 24), (15, 11), (27, 3.5), end="right"), way("left", (-25, -4), (-12, -14), (-4, -26), end="bottom")],
             [(-1.8, -19, 15, 15, 13), (-1.5, 20, -17, 13, 15), (1.4, 23, 24, 15, 15), (1.2, -26, -25, 13, 13)]),
    "hairpin": ([way("top", (4, 31.8), (12, 29.6), (20, 29), *arc(22.5, 21.4, 82, -82, 7.6, 7), (20, 13.7), (8, 14), (-6, 14.6), (-18, 11.5), (-28, 4), end="left"),
                 way("right", (26, -4), (13, -14), (4, -26), end="bottom")],
                [(-1.5, 4, 21, 24, 8), (1.3, -25, 27, 13, 12), (-1.2, -13, -15, 17, 13), (1.2, 27, -27, 13, 13)]),
    "fork": ([way("left", *WINDING, end="right"), way("top", (1, 29), (5.5, 20), (13.5, 12), (24, 5.2), (30, 2.4)), way("bottom", (-1, -29), (-5.5, -20), (-13.5, -12), (-24, -5.2), (-30, -2.4))],
             [(-1.9, -17, 12, 14, 14), (-1.9, 17, -12, 14, 14), (1.3, 27, 26, 13, 13), (1.3, -27, -26, 13, 13)]),
    "stop": ([way("top"), way("bottom"), way("left"), way("right"), arc(0, 0, 0, 360, RING, 181)], [])}
NAMES = list(KINDS)
FRONT_AT = {"bend": (0, 1), "hairpin": (1, 1), "fork": (0, 0), "stop": (1, 0)}               # column and row from below
PLACE = {**{n: ((c + 0.5) * (SIDE + GUTTER), (r + 0.5) * (SIDE + GUTTER)) for n, (c, r) in FRONT_AT.items()},
         **{f"{n}-back": ((3.5 - c) * (SIDE + GUTTER), (r + 0.5) * (SIDE + GUTTER)) for n, (c, r) in FRONT_AT.items()}}    # the sheet turns over sideways


def coaster(kind):
    """[(shape, colour)] from back to front, as far out as the bleed."""
    roads, bumps = KINDS[kind]
    grid = np.arange(-HALF - OFF - 1, HALF + OFF + 1 + STEP, STEP)
    x, y = np.meshgrid(grid, grid)
    window = (np.cos(math.pi * x / SIDE) * np.cos(math.pi * y / SIDE)) ** 2
    field = np.cos(2 * math.pi * x / SIDE) + np.cos(2 * math.pi * y / SIDE)
    for high, cx, cy, wide, long in bumps:
        field = field + high * window * np.exp(-((x - cx) / wide) ** 2 - ((y - cy) / long) ** 2)
    road = unary_union([LineString(r).buffer(ROAD / 2, cap_style="flat", quad_segs=16) for r in roads])
    fillet = 1.6 if kind == "stop" else 2.4                      # where two roads meet, far enough from the edge to leave it alone
    road = road.buffer(fillet, quad_segs=16).buffer(-fillet - 0.8, quad_segs=16).buffer(0.8, quad_segs=16).intersection(REACH)
    pine, bud = below(field - DARK, grid, grid), below(LIGHT - field, grid, grid)
    rows, middle = [], Point(0, 0).buffer(RING, quad_segs=64)
    if kind == "stop":
        pine, bud = pine.union(middle), Polygon()
        rows = [Point(0, 0).buffer(r, quad_segs=48).exterior.buffer(ROW / 2, quad_segs=6) for r in (20.5, 23.6, 26.7, 29.8)]
    frame = box(grid[0], grid[0], grid[-1], grid[-1]).exterior.buffer(0.3)
    for level in (*TO_CORNER, *TO_MIDDLE):
        line = remove_repeated_points(unary_union([p.boundary for p in parts(below(field - level, grid, grid))]).difference(frame), 0.02)
        loops = [q for q in getattr(line, "geoms", [line]) if not (q.is_ring and Polygon(q).area < 60)]      # no small ring with a dot in it: it looks like an eye
        line = unary_union(loops).difference(middle) if kind == "stop" else unary_union(loops)
        rows.append(line.buffer(ROW / 2, cap_style="flat", quad_segs=6))
    rows = unary_union(rows).intersection(REACH).difference(road.buffer(1.3, join_style="mitre"))
    rows = unary_union([p for p in parts(rows) if p.area > 5 or p.distance(REACH.exterior) < 0.01])
    pine, bud = pine.intersection(REACH), bud.intersection(REACH)
    land = REACH.difference(pine).difference(bud)
    return [(REACH, LEAF), (bud, BUD), (pine, PINE), (rows.intersection(land), BUD), (rows.intersection(bud), LEAF), (rows.intersection(pine), LEAF), (road, PAPER)]


def picture():
    out = []
    for kind in NAMES:
        x, y = PLACE[kind]
        out += [(turned_over(affinity.translate(shape, x, y)), ink) for shape, ink in coaster(kind) if not shape.is_empty]
    return out


def lettering():
    items = []
    words(items, "stop", HALF, HALF + 2.6, 7.6, "display", "paper", ["Nghỉ chân"], align="middle")
    for kind in NAMES:
        items.append({"panel": f"{kind}-back", "kind": "mark", "x": (SIDE - MARK) / 2, "y": 27, "width": MARK})
        words(items, f"{kind}-back", HALF, 62, 3.4, "label", "pine", ["Xoay tấm lót,", "ghép cạnh nào cũng liền."], align="middle", leading=1.4)
    return items


def positions():
    """Three joined and the fourth on its way, then the same four in another order."""
    def lie(kind, x, y, turn):
        """x and y are the middle of the coaster on the table."""
        c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
        a, d = (c, s, 0), (s, -c, 0)
        return {"surface": IDENT, "id": kind, "root": kind, "at": [round(p - HALF * (q + r), 4) for p, q, r in zip((x, y, 0), a, d)], "across": [round(v, 6) for v in a], "down": [round(v, 6) for v in d]}
    first = [lie("stop", -45, 45, 0), lie("bend", -45, -45, 0), lie("fork", 45, -45, 0), lie("hairpin", 66, 64, 24)]
    second = [lie("bend", -135, 0, 90), lie("fork", -45, 0, 0), lie("stop", 45, 0, 0), lie("hairpin", 135, 0, 270)]
    return [{"name": "Ghép ba tấm, xoay tấm thứ tư", "turn": 0, "tilt": 62, "packs": first}, {"name": "Xếp thành hàng", "turn": 0, "tilt": 62, "packs": second}]


# ---- checks, all read from the finished artwork ------------------------------------------------------------------

def edges(art, deep):
    """The colours along each edge, `deep` mm inside it (outside when negative), walked with the coaster on the left. Millimetres from the middle of the edge."""
    out = {}
    for kind in NAMES:
        x0, y0, x1, y1 = art.box.panels[kind].bounds
        near = [s for s in art.grounds if s.area.intersects(box(x0 - OFF, y0 - OFF, x1 + OFF, y1 + OFF))]
        lines = {"bottom": ((x0, y1 - deep), (x1, y1 - deep)), "right": ((x1 - deep, y1), (x1 - deep, y0)),
                 "top": ((x1, y0 + deep), (x0, y0 + deep)), "left": ((x0 + deep, y0), (x0 + deep, y1))}
        for side, ends in lines.items():
            out[kind, side] = [(p - HALF, q - HALF, ink) for p, q, ink in seen_along(near, LineString(ends))]
    return out


def step(one, two):
    """The largest step where two edges lie against each other, or None when the colours do not even follow in the same order. One of them is walked backwards."""
    back = [(-q, -p, ink) for p, q, ink in reversed(two)]
    if [ink for *_, ink in one] != [ink for *_, ink in back]:
        return None
    return max(abs(a - b) for r, s in zip(one, back) for a, b in zip(r[:2], s[:2]))


def check(art):
    rows, trim, over = [], edges(art, 0.02), edges(art, -3.1)
    fine = limit("smallest-gap", IDENT)                          # a step narrower than the finest gap that prints is not seen as a step
    steps = [step(one, two) for one in trim.values() for two in trim.values()]
    wrong = sum(s is None or s > fine for s in steps)
    rows.append(("every edge meets every edge", wrong == 0, f"{len(steps)} pairs, {wrong} wrong, largest step {max((s for s in steps if s is not None), default=0):.3f} mm, {fine:g} at most"))
    runs = [widest(over[k]) for k in over]
    off = max(max(abs(p + ROAD / 2), abs(q - ROAD / 2)) for p, q in runs)
    rows.append(("the road runs into the bleed at all 16 edges", off <= fine, f"its sides lie within {off:.3f} mm of their place 3.1 mm outside the cut, {fine:g} at most"))
    short, long = edges(art, 1.0), edges(art, -1.0)
    steps = [step(one, two) for one in short.values() for two in long.values()]
    rows.append(("two cuts that are each 1 mm off still join", all(s is not None and s <= fine for s in steps), f"largest step {max((9 if s is None else s) for s in steps):.2f} mm, {fine:g} at most"))
    glass = min(Point(q).distance(Point(*_middle(art, "stop"))) for q in _ring(art).coords)
    rows.append(("a 66 mm glass stands inside the ring", glass >= 33, f"{2 * glass:.1f} mm inside the road"))
    return rows


def _middle(art, kind):
    x0, y0, x1, y1 = art.box.panels[kind].bounds
    return (x0 + x1) / 2, (y0 + y1) / 2


def _ring(art):
    """The inner edge of the road round the glass."""
    x, y = _middle(art, "stop")
    road = next(s.area for s in reversed(art.grounds) if s.fill == PAPER and s.area.distance(Point(x, y)) < HALF)
    return min((r for p in parts(road) for r in p.interiors if Polygon(r).contains(Point(x, y))), key=lambda r: Polygon(r).area)


def prove():
    art = read(IDENT)

    def broken(change, *kinds):
        """The same artwork with the road of some coasters changed. What was under it shows as land."""
        other = copy.copy(art)
        other.grounds = list(art.grounds)
        for kind in kinds:
            x, y = _middle(art, kind)
            here = box(x - 49, y - 49, x + 49, y + 49)
            n = max(i for i, s in enumerate(art.grounds) if s.fill == PAPER and here.buffer(1).contains(s.area) and s.area.area < 5000)
            other.grounds[n] = type("Shape", (), {"area": change(art.grounds[n].area, (x, y)), "fill": PAPER})
        return check(other)
    return proved(check(art), [("one road is printed 1 mm to the side", "every edge meets every edge", broken(lambda a, m: affinity.translate(a, 1, 1), "bend")),
                   ("one road leans by 15 degrees", "two cuts that are each 1 mm off still join", broken(lambda a, m: affinity.rotate(a, 15, origin=(m[0], m[1] - 45)), "bend")),
                   ("the roads stop at the cut", "the road runs into the bleed at all 16 edges", broken(lambda a, m: a.intersection(box(m[0] - 45, m[1] - 45, m[0] + 45, m[1] + 45)), *NAMES)),
                   ("the road spreads outside the cut", "two cuts that are each 1 mm off still join", broken(lambda a, m: a.union(a.difference(box(m[0] - 45, m[1] - 45, m[0] + 45, m[1] + 45)).buffer(1)), "fork")),
                   ("the ring is drawn 6 % smaller", "a 66 mm glass stands inside the ring", broken(lambda a, m: affinity.scale(a, 0.94, 0.94, origin=m), "stop"))])


def main():
    panels = {n: turned_over(affinity.translate(SQUARE, *PLACE[n])) for n in PLACE}
    piece = Piece(FOLDER, IDENT, "", panels)
    piece.write("Bốn tấm lót ly Nối đường, 90 × 90 mm, tờ in tráng bồi lên bìa dày 1,5 mm; nửa trái là mặt trước, nửa phải là mặt sau", MARK, picture(), lettering(), positions=positions())
    return len([*told(IDENT), *judged(check(read(IDENT)))])


if __name__ == "__main__":
    raise SystemExit(1 if (prove() if "--prove" in sys.argv else main()) else 0)
