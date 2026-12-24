"""Nửa đường: a tea box cut on the diagonal. It swings open on its bottom left edge into two slopes with the pass between them.

    python source/halfway.py            writes everything in halfway/ and the surface halfway-box in brand.json
    python source/halfway.py --prove    plants one fault per movement check and shows that each check stops

Sheet: x runs along the strip and is 0 at the hinge, y is 0 at the front edge of the strip and D at the back. Millimetres.
Space: x to the right, y away from the reader, z up; the hinge is the line x = 0, z = 0.
The low half stands on the base and keeps still. The high half hangs on the left side and swings.
"""
import json
import sys
import tempfile
from math import atan2, cos, degrees, hypot, pi, radians, sin, tan
from pathlib import Path

import numpy as np
import shapely
from shapely import affinity
from shapely.geometry import LineString, MultiPoint, Point, Polygon, box
from shapely.ops import polygonize, unary_union

from design_os_brand import artwork, colour, compose, dieline, fold, mark, poses, record as rec, typeface

HERE = Path(__file__).resolve().parents[1]
NAME = "halfway"
SURFACE = "halfway-box"
MARGIN = 10

# ---- sizes -----------------------------------------------------------------------------------------------------

W, D, H = 78.0, 54.0, 120.0      # the closed block
BOARD = 0.5                      # folding board, 350 to 400 g/m2
AIR = 0.5                        # from the diagonal to the printed face of each lid: together 1 mm, for lids that bulge
SIDE = 0.75                      # a lid is this much narrower on each side where its tucks go down: board and 0.25 of play
EAR = 0.25                       # and this much where it rests on the triangles
TUCK = 15.0
GLUE = 14.0
NOTCH_WIDE, NOTCH_DEEP, NOTCH_FOOT, NOTCH_AT = 18.0, 9.0, 13.0, 27.0   # room for a finger; it lies inside the printed road
LOCK_AT, NECK, SHOULDER, SLIT, SLIT_WIDE, SLIT_IN = 34.0, 22.0, 26.0, 23.8, 0.7, 9.0   # the tongue, from the peak
TONGUE_IN = 13.0
GRAMS, TEA, POUCH_ML = 400, 27, 150      # board per square metre; 25 g of tea and its pouch; the room 25 g of loose leaf takes

LONG = hypot(W, H)
STEEP = atan2(H, W)              # 57 degrees at the foot of the low lid
FLAT = pi / 2 - STEEP            # 33 degrees at the foot of the high lid


def rounded(points, radii):
    """The outline with some corners turned into arcs of short lines."""
    out = []
    for i, p in enumerate(points):
        r = radii.get(i, 0)
        if not r:
            out.append(p)
            continue
        a, b = points[i - 1], points[(i + 1) % len(points)]
        u, v = ([(q[k] - p[k]) / hypot(q[0] - p[0], q[1] - p[1]) for k in (0, 1)] for q in (a, b))
        both = hypot(u[0] + v[0], u[1] + v[1])
        half = atan2(hypot(u[0] - v[0], u[1] - v[1]), both)
        middle = [p[k] + (u[k] + v[k]) / both * r / sin(half) for k in (0, 1)]
        start, stop = ([p[k] + w[k] * r / tan(half) - middle[k] for k in (0, 1)] for w in (u, v))
        begin = atan2(start[1], start[0])
        swing = (atan2(stop[1], stop[0]) - begin + pi) % (2 * pi) - pi
        steps = max(2, round(abs(swing) * r / 0.5))
        out += [(middle[0] + r * cos(begin + swing * k / steps), middle[1] + r * sin(begin + swing * k / steps)) for k in range(steps + 1)]
    return out


# where a point of the closed block (x, z) lies on the sheet, for each upright wall
def low_front(x, z):
    return W + z, x - W


def low_back(x, z):
    return W + z, D + W - x


def high_front(x, z):
    return -z, -x


def high_back(x, z):
    return -z, D + x


def diagonal(down, out):
    """A point (x, z): `down` from the peak along the diagonal, `out` from it towards the high half."""
    return W - down * cos(STEEP) - out * sin(STEEP), H - down * sin(STEEP) + out * cos(STEEP)


def on_diagonal(out, x=None, z=None):
    """The other coordinate of the line that runs beside the diagonal."""
    if x is not None:
        return x * H / W + out * LONG / W
    return z * W / H - out * LONG / H


def blank(air=AIR, slit_shift=0.0, end_gap=0.2, corner_play=7.0, slit_long=0.0):
    """Every panel of the one piece, as outlines on the sheet. The sizes in brackets are what the movement checks may spoil."""
    rest = air + BOARD                                        # the triangles end one board below the lid
    right_high, top_wide = on_diagonal(-air, x=W), on_diagonal(air, z=H)
    low_long, high_long = right_high / sin(STEEP), top_wide / cos(STEEP)
    p = {"base": [(0, 0), (W, 0), (W, D), (0, D)], "right": [(W, 0), (W + right_high, 0), (W + right_high, D), (W, D)],
         "left": [(-H, 0), (0, 0), (0, D), (-H, D)], "top": [(-H - top_wide, 0), (-H, 0), (-H, D), (-H - top_wide, D)]}

    # the four triangles, one board inside the wall that their flap is glued to
    tri_low = [(W, BOARD), (W, on_diagonal(-rest, x=W)), (on_diagonal(-rest, z=BOARD), BOARD)]
    tri_high = [(0, H - BOARD), (0, on_diagonal(rest, x=0)), (on_diagonal(rest, z=H - BOARD), H - BOARD)]
    for name, place, triangle in (("low-front", low_front, tri_low), ("low-back", low_back, tri_low),
                                  ("high-front", high_front, tri_high), ("high-back", high_back, tri_high)):
        p[name] = [place(*q) for q in triangle]
    for name, place in (("glue-low-front", low_front), ("glue-low-back", low_back)):
        p[name] = rounded([place(*q) for q in ((W - 1.5, BOARD), (W - 5, BOARD - GLUE), (24, BOARD - GLUE), (8, BOARD))], {1: 2, 2: 2})
    for name, place in (("glue-high-front", high_front), ("glue-high-back", high_back)):
        p[name] = rounded([place(*q) for q in ((1.5, H - BOARD), (5, H - BOARD + GLUE), (56, H - BOARD + GLUE), (70, H - BOARD))], {1: 2, 2: 2})

    # the lids hang on the peaks and end just above the board of the hinge
    end_low = low_long - (BOARD + BOARD * cos(STEEP) + end_gap) / sin(STEEP)
    end_high = high_long - (BOARD + BOARD * cos(FLAT) + end_gap) / sin(FLAT)
    for name, start, way, end, peak, foot in (("low-lid", W + right_high, 1, end_low, FLAT, STEEP),
                                              ("high-lid", -H - top_wide, -1, end_high, STEEP, FLAT)):
        ear_peak, ear_foot = 6.0, end - 9.0

        def put(points, back=False):
            return [(start + way * u, D - y if back else y) for u, y in points]
        bite = [(end, NOTCH_AT - NOTCH_WIDE / 2), (end - NOTCH_DEEP, NOTCH_AT - NOTCH_FOOT / 2),
                (end - NOTCH_DEEP, NOTCH_AT + NOTCH_FOOT / 2), (end, NOTCH_AT + NOTCH_WIDE / 2)]
        shape = [(0, EAR), (ear_peak, EAR), (ear_peak, SIDE), (ear_foot, SIDE), (ear_foot, EAR), (end, EAR), *bite, (end, D - EAR),
                 (ear_foot, D - EAR), (ear_foot, D - SIDE), (ear_peak, D - SIDE), (ear_peak, D - EAR), (0, D - EAR)]
        p[name] = put(rounded(shape, {6: 1.5, 7: 2.5, 8: 2.5, 9: 1.5}))
        # the ends of a tuck are cut flatter than the corner they go down into
        slope_peak, slope_foot = (min(radians(45), corner - radians(corner_play)) for corner in (peak, foot))
        for side in ("front", "back"):
            begin, stop = ear_peak + 0.5, ear_foot - 0.5
            lead = TUCK / tan(slope_peak)
            if name == "high-lid" and side == "back":          # room for the tongue
                begin, lead = LOCK_AT + SHOULDER / 2 + 6, TUCK / tan(radians(60))
            flap = [(begin, SIDE), (begin + lead, SIDE - TUCK), (stop - TUCK / tan(slope_foot), SIDE - TUCK), (stop, SIDE)]
            p[f"{name}-{side}"] = put(rounded(flap, {1: 4, 2: 4}), side == "back")

    # the tongue of the low back wall goes over the edge of the high back wall and down into its slit
    root, fold_at, half = -rest, rest + SLIT_IN - SLIT_WIDE / 2, NECK / 2
    middle = LOCK_AT
    p["tongue"] = [low_back(*diagonal(*q)) for q in ((middle - half, root), (middle - half, fold_at), (middle + half, fold_at), (middle + half, root))]
    p["low-back"] = [*p["low-back"][:2], p["tongue"][0], p["tongue"][3], p["low-back"][2]]   # the foot of the tongue on the slope edge
    wide = SHOULDER / 2
    p["tongue-tip"] = [low_back(*diagonal(*q)) for q in rounded(
        [(middle - half, fold_at), (middle - half, fold_at + 1.6), (middle - wide, fold_at + 4), (middle - 7.5, fold_at + TONGUE_IN),
         (middle + 7.5, fold_at + TONGUE_IN), (middle + wide, fold_at + 4), (middle + half, fold_at + 1.6), (middle + half, fold_at)],
        {2: 1.2, 3: 3, 4: 3, 5: 1.2})]
    at, slit = middle + slit_shift, SLIT + slit_long
    hole = [high_back(*diagonal(*q)) for q in ((at - slit / 2, fold_at), (at - slit / 2, fold_at + SLIT_WIDE),
                                               (at + slit / 2, fold_at + SLIT_WIDE), (at + slit / 2, fold_at))]
    return {name: Polygon(points) for name, points in p.items()}, {"hole-slit": Polygon(hole)}


# ---- the dieline -----------------------------------------------------------------------------------------------

def drawn(panels, holes):
    """The dieline file, its shift on the page and the size of the blank. Edges that two panels share are creases, all others are cuts."""
    names, creases = list(panels), []
    for i, one in enumerate(names):
        for two in names[i + 1:]:
            ends = [q for q in {*panels[one].exterior.coords, *panels[two].exterior.coords} if max(panels[n].exterior.distance(Point(q)) for n in (one, two)) < 1e-6]
            if len(ends) > 1:
                first = min(ends)
                creases.append(LineString([first, max(ends, key=lambda q: hypot(q[0] - first[0], q[1] - first[1]))]))
    whole = unary_union(list(panels.values()))
    left, top, right, bottom = whole.bounds
    move = (MARGIN - left, MARGIN - top)

    def rows(shape):
        out = []
        for part in getattr(shape, "geoms", [shape]):
            points = list(getattr(part, "coords", []))
            out += [(a[0] + move[0], a[1] + move[1], b[0] + move[0], b[1] + move[1]) for a, b in zip(points, points[1:])]
        return "".join('<line x1="{:.3f}" y1="{:.3f}" x2="{:.3f}" y2="{:.3f}"/>'.format(*r) for r in out)

    every = unary_union([p.exterior for p in panels.values()])
    turned = unary_union(creases)
    cuts = [part for part in every.geoms if turned.distance(part.interpolate(0.5, normalized=True)) > 1e-4] + [h.exterior for h in holes.values()]
    names = "".join(f'<circle id="{n}" cx="{q.x + move[0]:.2f}" cy="{q.y + move[1]:.2f}" r="0.5"/>'
                    for n, q in [(n, (p.difference(unary_union(list(holes.values()))) if not n.startswith("hole") else p).representative_point())
                                 for n, p in [*panels.items(), *holes.items()]])
    width, height = right - left, bottom - top
    text = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width + 2 * MARGIN:.2f} {height + 2 * MARGIN:.2f}" fill="none" stroke="#000000" stroke-width="0.2">'
            f'<g id="CUT">{"".join(rows(c) for c in cuts)}</g><g id="CREASE" stroke-dasharray="3 1.5">{"".join(rows(c) for c in creases)}</g><g id="PERF"></g><g id="GLUE"></g>'
            f'<g id="NAMES" stroke="none">{names}</g></svg>\n')
    return text, move, {"width": round(width, 2), "height": round(height, 2)}


def boxed(panels, holes):
    """The blank as the tool reads it back from its own file."""
    text, move, size = drawn(panels, holes)
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "d.svg"
        path.write_text(text, encoding="utf-8")
        return dieline.read(path, "drawn", size), text, move, size


# ---- how it stands ---------------------------------------------------------------------------------------------

SHUT = {"right": 90, "left": 90, "top": 90, "low-front": 90, "low-back": 90, "high-front": 90, "high-back": 90,
        "glue-low-front": 90, "glue-low-back": 90, "glue-high-front": 90, "glue-high-back": 90,
        "low-lid": 180 - degrees(FLAT), "high-lid": 180 - degrees(STEEP),
        "low-lid-front": 90, "low-lid-back": 90, "high-lid-front": 90, "high-lid-back": 90,
        "tongue": -1, "tongue-tip": 20}                       # the tongue lies on the wall and bends down through the slit
GLUED = [["glue-low-front", "base"], ["glue-low-back", "base"], ["glue-high-front", "top"], ["glue-high-back", "top"]]


def stood(angle=0.0, **more):
    """One entry of the poses file. `angle` is how far the high half has swung open: 0 is shut, 90 lies on the table."""
    folds = {**SHUT, "left": 90 - angle, **more}
    if angle > 0:
        folds.update({"tongue": -10, "tongue-tip": 4})         # pulled out of the slit it leans outwards, clear of the low lid
    if angle >= 90:
        folds["tongue"] = -160                                 # both hands are free now: pressed back it hides behind the slope
    return {"surface": SURFACE, "root": "base", "at": [0, 0, 0], "across": [1, 0, 0], "down": [0, 1, 0], "folds": folds}


# ---- the checks of the movement --------------------------------------------------------------------------------

LOW = ["base", "right", "low-front", "low-back", "glue-low-front", "glue-low-back", "low-lid", "low-lid-front", "low-lid-back"]
HIGH = ["left", "top", "high-front", "high-back", "glue-high-front", "glue-high-back", "high-lid", "high-lid-front", "high-lid-back"]
TONGUE = ["tongue", "tongue-tip"]
WIDE_OPEN = -60                  # a lid turned right over the peak


def points(placed, names):
    return [placed[n].at(*q) for n in names for q in placed[n].area.exterior.coords]


def side_view(placed, names):
    """The outline of some panels seen along the hinge."""
    return MultiPoint([(x, z) for x, _, z in points(placed, names)]).convex_hull


def deep(one, two):
    """How far the second outline reaches into the first. The first must be the thick one."""
    both = one.intersection(two)
    return max((one.exterior.distance(Point(q)) for q in both.exterior.coords), default=0.0) if both.area > 1e-3 else 0.0


def thick(placed, lid):
    """A lid in side view with its board on the inside, as four corners."""
    spot, (x0, y0, x1, y1) = placed[lid], placed[lid].area.bounds
    ends = [spot.at(x, (y0 + y1) / 2) for x in (x0, x1)]
    return Polygon([(p[0] - k * BOARD * spot.printed[0], p[2] - k * BOARD * spot.printed[2]) for k, p in ((0, ends[0]), (0, ends[1]), (1, ends[1]), (1, ends[0]))])


def weight(placed, names, pouch=None, extra=None):
    """Grams and centre of gravity of some panels, with a pouch at a point and an extra load at another."""
    loads = [(placed[n].area.area * GRAMS / 1e6, placed[n].at(*placed[n].area.centroid.coords[0])) for n in names]
    loads += [load for load in (pouch, extra) if load]
    total = sum(g for g, _ in loads)
    return total, [sum(g * p[k] for g, p in loads) / total for k in range(3)]


def movement(box_, angle_shut=0.0, nudge=0.0, load=None, tea_ml=POUCH_ML, table=90.0, lean=0.0):
    """Everything the box claims to do, as rows of (claim, measured, limit, unit, holds). The arguments after the first are faults to plant."""
    rows = []

    def row(claim, value, limit, unit, more=False):
        rows.append((claim, round(value, 2), limit, unit, value >= limit - 1e-6 if more else value <= limit + 1e-6))

    def at(angle, **more):
        placed = fold.fold(box_, stood(angle, **more))
        if nudge:
            left = placed["left"]
            left.zero = (left.zero[0] - nudge, *left.zero[1:])
        return placed
    glued = [[f"{SURFACE}:{a}", f"{SURFACE}:{b}"] for a, b in GLUED]
    crossed = lambda placed: len(list(fold.check("swing", list(placed.values()), glued)))

    # the swing
    cuts, into, apart = 0, 0.0, 0.0
    for angle in range(0, 91, 3):
        placed = at(angle)
        cuts += crossed(placed)
        into = max(into, deep(side_view(placed, LOW), side_view(placed, HIGH)))
        apart = max(apart, *(max(abs(a - b) for a, b in zip(placed["base"].at(*corner(box_, 0, y)), placed["left"].at(*corner(box_, 0, y)))) for y in (0, D)))
    row("panels that cut or miss their glue, 0 to 90 degrees", cuts, 0, "")
    row("one half reaches into the other, 0 to 90 degrees", into, BOARD, "mm")
    row("the hinge line of the two halves comes apart", apart, 0.05, "mm")

    # shut
    placed = at(angle_shut)
    faces = {"base": (2, 0), "top": (2, H), "left": (0, 0), "right": (0, W), "low-front": (1, 0), "high-front": (1, 0), "low-back": (1, D), "high-back": (1, D)}
    row("shut, an outer face stands off the block", max(abs(p[axis] - at_) for name, (axis, at_) in faces.items() for p in points(placed, [name])), 0.5, "mm")
    low, high = placed["low-lid"], placed["high-lid"]
    gap = min(abs(low.flat(high.at(*q))[2]) if low.flat(high.at(*q))[2] > 0 else low.flat(high.at(*q))[2] for q in high.area.exterior.coords)
    row("shut, air between the two lids", gap, 0.5, "mm", True)
    mass, middle = weight(placed, HIGH, (TEA, (W / 3, D / 2, 2 * H / 3)))
    row("shut and upright, its own weight holds the high half shut with", mass * 9.81e-3 * (middle[0] * cos(radians(lean)) - middle[2] * sin(radians(lean))), 2, "N mm", True)

    # open on the table
    placed = at(table)
    row("open, an underside stands off the table", max(abs(p[2]) for p in points(placed, ["base", "left"])), 0.5, "mm")
    halves = {"low": (LOW + TONGUE, 0, W, (2 * W / 3, D / 2, H / 3)), "high": (HIGH, -H, 0, (-2 * H / 3, D / 2, W / 3))}
    for filled in (True, False):
        words, here = "full" if filled else "empty", at(table)
        bodies = {t: weight(here, names, (TEA, pouch) if filled else None) for t, (names, _, _, pouch) in halves.items()}
        for title, (names, left, right, _) in halves.items():
            c = bodies[title][1]
            row(f"open, the {words} {title} half alone falls over only when tilted by", degrees(atan2(min(c[0] - left, right - c[0], c[1], D - c[1]), c[2])) - lean, 10, "degrees", True)
        for title, (names, left, right, pouch) in halves.items():
            # a lid turned over its peak pulls its half outwards; the hinge then has to lift the other half
            turned = at(table, **{f"{title}-lid": WIDE_OPEN})
            tip = (load, points(turned, [f"{title}-lid"])[6]) if load else None
            g, c = weight(turned, names, (TEA, pouch) if filled else None, tip)
            edge, way = (right, 1) if title == "low" else (left, -1)
            other_g, other_c = bodies["high" if title == "low" else "low"]
            far = -H if title == "low" else W
            held = other_g * abs(other_c[0] - far) / abs(far) * abs(edge)
            row(f"open, {words}, {title} lid over its peak: moment left to hold the pack down", 9.81e-3 * (g * way * (edge - c[0]) + held), 1, "N mm", True)

    # each lid on its own
    for title, other in (("low", HIGH), ("high", LOW)):
        lid, start = f"{title}-lid", SHUT[f"{title}-lid"]
        cuts, into, clear = 0, 0.0, 99.0
        for turn in [start - k * 4 for k in range(int((start - WIDE_OPEN) / 4) + 1)]:
            here = at(90, **{lid: turn})
            cuts += crossed(here)
            into = max(into, deep(side_view(here, other), thick(here, lid)))      # measured in the other half: the lid itself is only one board deep
            clear = min(clear, min(q[1] for q in thick(here, lid).exterior.coords) - BOARD)
        row(f"the {title} lid cuts a panel while it opens", cuts, 0, "")
        row(f"the {title} lid reaches into the other half while it opens", into, BOARD, "mm")
        row(f"the {title} lid ends above the board of the hinge by", clear, 0.15, "mm", True)

    # the tongue on its way through the slit: the high half turns about the hinge, the tongue keeps still
    placed = at(0)
    wider = bow(placed, box_)
    row("the tongue is wider than its slit on one side, and must bow, by", wider, 1.5, "mm")
    row("the shoulder of the tongue holds behind the end of the slit by", wider, 0.6, "mm", True)

    # tea
    for title, names in (("low", LOW), ("high", HIGH)):
        inside = side_view(at(0), [n for n in names if n not in ("right", "base", "left", "top")] + (["base", "right"] if title == "low" else ["left", "top"]))
        room = inside.buffer(-BOARD, join_style="mitre").area * (D - 2 * BOARD) / 1000
        row(f"25 g of tea fills this much of the {title} half", 100 * tea_ml / room, 75, "%")
    return rows


def corner(box_, x, y):
    """A point of the drawing on the page that the tool reads."""
    left, top = box_.panels["base"].bounds[:2]
    return left + x, top + y


def bow(placed, box_):
    """How far the tongue stands past an end of the slit at the worst moment of its way in."""
    wall, worst = placed["high-back"], 0.0
    hole = Polygon(wall.area.interiors[0])
    ends = sorted((wall.at(*q)[::2] for q in hole.exterior.coords), key=lambda q: hypot(*q))
    near, far = hypot(*ends[0]), hypot(*ends[-1])
    line_out = max(Polygon([(0, 0), (W, H), (x, z)]).area * 2 / LONG for x, z in ends)
    for name in TONGUE:
        spot = placed[name]
        for q in LineString(spot.area.exterior.coords).segmentize(0.5).coords:
            x, _, z = spot.at(*q)
            out = Polygon([(0, 0), (W, H), (x, z)]).area * 2 / LONG
            if (H * x - W * z) < 0 and out >= line_out - 0.8:             # this point passes the slit; the turn keeps its distance to the hinge
                cross_at = (hypot(x, z) ** 2 - line_out ** 2) ** 0.5
                low_end, high_end = ((e ** 2 - line_out ** 2) ** 0.5 for e in (near, far))
                worst = max(worst, low_end - cross_at, cross_at - high_end)
    return worst


def told(rows):
    for claim, value, limit, unit, holds in rows:
        print(f"  {'ok  ' if holds else 'FAIL'} {claim}: {value:g} {unit} (limit {limit:g})")
    return [r for r in rows if not r[-1]]


def prove():
    """One fault for each claim, so that every check is seen to stop."""
    sound = boxed(*blank())[0]
    faults = [("the lids are drawn 1 mm past the diagonal", boxed(*blank(air=-1.0))[0], {}), ("the hinge of one half slips 1 mm", sound, {"nudge": 1.0}),
              ("the high half stops 1.5 degrees before it is shut", sound, {"angle_shut": 1.5}), ("the high half stops at 80 degrees", sound, {"table": 80.0}),
              ("60 g hangs on the end of an open lid", sound, {"load": 60}), ("the lids are 1.5 mm too long", boxed(*blank(end_gap=-1.0))[0], {}),
              ("the ends of the tucks are cut 12 degrees steeper than their corner", boxed(*blank(corner_play=-12.0))[0], {}),
              ("the slit sits 5 mm too low", boxed(*blank(slit_shift=5.0))[0], {}), ("the tea needs 200 ml a half", sound, {"tea_ml": 200}),
              ("the table slopes 40 degrees", sound, {"lean": 40}), ("the lids are 9 mm too long", boxed(*blank(end_gap=-8.0))[0], {}),
              ("the slit is 2 mm too long", boxed(*blank(slit_long=2.0))[0], {})]
    missed, seen = 0, set()
    for title, box_, how in faults:
        print(f"fault: {title}")
        found = [r for r in movement(box_, **how) if not r[-1]]
        told(found)
        missed += not found
        seen |= {claim for claim, *_ in found}
    print("fault: the mark is 62 mm wide")
    panels = blank()[0]
    around = [r for r in room_around(landscape(panels), panels, 62) if not r[-1]]
    told(around)
    missed += not around
    unseen = [claim for claim, *_ in movement(sound) if claim not in seen]
    print(f"faults not caught: {missed}; claims that no fault has stopped: {len(unseen)}")
    for claim in unseen:
        print("  ", claim)
    return missed + len(unseen)


# ---- the picture: one landscape over the whole sheet -----------------------------------------------------------

PINE, LEAF, BUD, PAPER = "#235142", "#54a44c", "#b6cf4b", "#ffffff"
PITCH, ROW, FIRST = 2.7, 0.8, 0.62              # tea rows: spacing, width, and the first one from the edge of its hill
RIGHT_HIGH, TOP_WIDE = on_diagonal(-AIR, x=W), on_diagonal(AIR, z=H)
MARK_SHAPE = 65.444 / 178.38                     # height to width of mark/master.svg
SLOPE = RIGHT_HIGH / sin(STEEP)                  # length of both lids, from the peak to the valley
PEAK_Y = 37.0                                    # the road goes over both peaks here, so it meets itself when the box is shut


def curve(way, steps=14):
    """A smooth line through the given points."""
    around, out = [way[0], *way, way[-1]], []
    for a, b, c, d in zip(around, around[1:], around[2:], around[3:]):
        for k in range(steps):
            t = k / steps
            out.append(tuple(0.5 * (2 * q + (r - p) * t + (2 * p - 5 * q + 4 * r - s) * t ** 2 + (3 * q - p - 3 * r + s) * t ** 3)
                             for p, q, r, s in zip(a, b, c, d)))
    return [*out, way[-1]]


def low_slope(along, y):
    """A point of the open landscape on the sheet, seen from the low half. `along` is 0 in the valley and SLOPE at the right peak."""
    return W + RIGHT_HIGH + SLOPE - along, y


def high_slope(along, y):
    """The same for the high half: 0 in the valley and -SLOPE at the left peak."""
    return -H - TOP_WIDE - SLOPE - along, y


def soft(shape, r):
    """The same shape with its corners and dents rounded."""
    return shape.buffer(-r, quad_segs=16).buffer(2 * r, quad_segs=16).buffer(-r, quad_segs=16)


def parts(shape):
    return [g for g in getattr(shape, "geoms", [shape]) if g.geom_type == "Polygon" and not g.is_empty]


def even(field, millimetres, step):
    """Smooth a grid with a bell of this width."""
    reach = int(3 * millimetres / step)
    bell = np.exp(-0.5 * (np.arange(-reach, reach + 1) * step / millimetres) ** 2)
    bell /= bell.sum()
    for axis in (0, 1):
        wide = np.pad(field, [(reach, reach) if k == axis else (0, 0) for k in (0, 1)], mode="edge")
        field = np.apply_along_axis(np.convolve, axis, wide, bell, mode="valid")
    return field


def below(field, xs, ys):
    """The area where a grid is negative, as polygons."""
    field = np.where(np.abs(field) < 1e-9, 1e-9, field)
    a, b, c, d = field[:-1, :-1], field[:-1, 1:], field[1:, 1:], field[1:, :-1]
    code = (a > 0) * 1 + (b > 0) * 2 + (c > 0) * 4 + (d > 0) * 8
    j, i = np.meshgrid(np.arange(len(xs) - 1), np.arange(len(ys) - 1))
    step = xs[1] - xs[0]
    with np.errstate(all="ignore"):
        side = {"N": (xs[j] + step * a / (a - b), ys[i]), "S": (xs[j] + step * d / (d - c), ys[i + 1]),
                "W": (xs[j], ys[i] + step * a / (a - d)), "E": (xs[j + 1], ys[i] + step * b / (b - c))}
    ends = {1: "WN", 2: "NE", 3: "WE", 4: "ES", 6: "NS", 7: "WS", 8: "SW", 9: "SN", 11: "SE", 12: "EW", 13: "EN", 14: "NW", 5: "WNES", 10: "NESW"}
    lines = []
    for number, pair in ends.items():
        here = code == number
        for k in range(0, len(pair), 2):
            p, q = side[pair[k]], side[pair[k + 1]]
            lines.append(np.stack([np.stack([p[0][here], p[1][here]], 1), np.stack([q[0][here], q[1][here]], 1)], 1))
    lines = np.round(np.concatenate(lines), 6)
    net = unary_union([box(xs[0] + 0.05, ys[0] + 0.05, xs[-1] - 0.05, ys[-1] - 0.05).boundary, *shapely.linestrings(lines)])   # the lines cross the frame, so every face closes
    found = []
    for piece in polygonize(net):
        q = piece.representative_point()
        if field[int(round((q.y - ys[0]) / step)), int(round((q.x - xs[0]) / step))] < 0:
            found.append(piece)
    return unary_union(found)


def country(field, hills, step=0.6):
    """Divide a field between hills, as the top of the tea box does: each hill takes the ground that is nearest to its crest.

    A hill is (crest, how far it reaches, ground, rows, number of rows). Returns the same list with an area for the crest.
    """
    left, top, right, bottom = field.buffer(2, join_style="mitre").bounds          # the frame of the grid lies outside the field
    xs, ys = np.arange(left, right + step, step), np.arange(top, bottom + step, step)
    grid = shapely.points(*np.meshgrid(xs, ys))
    reach = [even(shapely.distance(grid, crest) - far, 1.3, step) for crest, far, *_ in hills]
    areas = []
    for i, one in enumerate(reach):
        others = np.min([r for j, r in enumerate(reach) if j != i], axis=0)
        areas.append(below(even((one - others) / 2, 3.2, step), xs, ys))
    # the small gaps where three hills meet go to the hill that has most of the edge
    for gap in parts(field.difference(unary_union(areas)).buffer(0.001)):
        near = max(range(len(areas)), key=lambda i: areas[i].buffer(0.05).intersection(gap.boundary).length)
        areas[near] = areas[near].union(gap.buffer(0.02))
    return [(area.intersection(field), *rest) for area, (_, _, *rest) in zip(areas, hills)]


def rows(shape, count, start=FIRST, outward=False, smooth=4.0):
    """Tea rows beside the edge of a hill, inside or outside, at one spacing."""
    lines = []
    for k in range(count):
        d = (k + start) * PITCH
        ring = shape.buffer(d + smooth, quad_segs=24).buffer(-smooth, quad_segs=24) if outward else (
            shape.buffer(-d - smooth, quad_segs=24).buffer(smooth, quad_segs=24))
        lines += [part.boundary for part in getattr(ring, "geoms", [ring]) if part.area > 130]
    return unary_union([line.buffer(ROW / 2, quad_segs=6) for line in lines]) if lines else Polygon()


# the road in the open landscape: (along, y). It winds on both slopes, crosses the peaks at PEAK_Y and runs down the outer walls
ROAD_LOW = [(-10, 27), (0, 27), (12, 27.6), (24, 34), (36, 41), (46, 38), (50, 27), (55, 15), (65, 10.5), (75, 17), (79, 29), (86, 40), (96, 42), (103, 33), (107, 22),
            (115, 18.5), (122, 26), (128, 34.5), (136, PEAK_Y), (SLOPE, PEAK_Y), (148, PEAK_Y), (155, 34), (161, 25), (170, 19), (180, 23), (188, 34), (199, 39), (210, 33),
            (218, 21), (229, 15), (241, 21), (252, 32), (262, 38), (272, 41)]
ROAD_HIGH = [(10, 27), (0, 27), (-12, 26.4), (-24, 20), (-35, 13.5), (-45, 17), (-49, 28), (-55, 39), (-65, 43.5), (-75, 36), (-79, 24.5), (-86, 14), (-96, 11.5), (-103, 20),
             (-107, 31), (-114, 36.5), (-121, 29), (-127, 24), (-133, 30), (-138, PEAK_Y - 0.6), (-SLOPE, PEAK_Y), (-148, PEAK_Y), (-157, 34), (-166, 34.5), (-176, 41),
             (-187, 43), (-198, 37), (-208, 31.5), (-219, 33), (-229, 38), (-240, 42), (-252, 40)]


def road_wide(along):
    """Widest in the valley and at the outer feet, 2 mm at the peaks."""
    along = abs(along)
    if along < SLOPE:
        return 2.0 + 18.0 * (1 - along / SLOPE) ** 2.2
    return 2.0 + 9.5 * min(1.3, (along - SLOPE) / 118) ** 1.5


def flow(way, millimetres=2.5, step=0.5):
    """The road without kinks: even steps along the line, smoothed with a bell of this width."""
    line = LineString(curve(way))
    spots = np.array([line.interpolate(k * step).coords[0] for k in range(int(line.length / step) + 1)])
    reach = int(3 * millimetres / step)
    bell = np.exp(-0.5 * (np.arange(-reach, reach + 1) * step / millimetres) ** 2)
    wide = np.pad(spots, ((reach, reach), (0, 0)), mode="reflect", reflect_type="odd")
    return [tuple(q) for q in np.stack([np.convolve(wide[:, k], bell / bell.sum(), mode="valid") for k in (0, 1)], 1)]


def road(way):
    """One closed outline, on the sheet. `along` runs on past the valley so that the cut edge there has its bleed."""
    spot, way = (low_slope if way is ROAD_LOW else high_slope), flow(way)
    return unary_union([LineString([spot(*a), spot(*b)]).buffer(road_wide((a[0] + b[0]) / 2) / 2, quad_segs=12) for a, b in zip(way, way[1:])])


def landscape(panels):
    """Every shape from back to front, on the sheet: [(shape, colour)]."""
    blank_ = unary_union(list(panels.values()))
    out = []
    ways = unary_union([road(ROAD_LOW), road(ROAD_HIGH)])
    verge = ways.buffer(0.7)
    near = blank_.buffer(5, join_style="mitre")

    def put(shape, ground, lines=None, ink=None, bare=None):
        out.append((shape.intersection(near), ground))
        if lines is not None:
            plant(shape, lines, ink, bare)

    def plant(shape, lines, ink, bare=None):
        lines = lines.intersection(shape.buffer(2)).difference(verge)
        lines = lines.difference(bare) if bare else lines
        lines = lines.buffer(-0.3).buffer(0.3).intersection(shape).intersection(near)          # round ends in a field, straight ones at a crease
        out.append((unary_union([g for g in getattr(lines, "geoms", [lines]) if g.area > 5]), ink))

    def over_the_peak(area, x):
        """A hill that touches the crease of the peak runs on behind it, so its rows do not turn round at the crease."""
        strip = area.intersection(box(x - 0.3, -60, x + 0.3, D + 60))
        return unary_union([area, *(box(x - 25, q.bounds[1], x + 25, q.bounds[3]).difference(field_side(area, x)) for q in parts(strip))])

    def field_side(area, x):
        return box(x, -90, x + 400, D + 90) if area.representative_point().x > x else box(x - 400, -90, x, D + 90)

    def cover(field, hills, peak, windows=None):
        """Hills that share their edges. The grounds overlap by a hair, so that no light line shows between two of one colour; rows come last."""
        found = [(area, rows(over_the_peak(area, peak), count), ground, ink) for area, ground, ink, count in country(field, hills)]
        windows = windows or [lambda shape: shape]
        for window in windows:
            for area, _, ground, _ in found:
                put(window(area).buffer(0.15), ground)
        for window in windows:
            for area, lines, _, ink in found:
                plant(window(area), window(lines), ink)

    page = box(-360, -90, 360, 145)
    out.append((page.intersection(near), PAPER))

    def crest(spot, *stops):
        return LineString(curve([spot(*q) for q in stops]))

    # ---- the lids: hills from the air. The peak is a ridge, so its rows run beside the edge on both faces of the board
    low_field = box(W + RIGHT_HIGH, -30, W + RIGHT_HIGH + SLOPE + 25, D + 30)
    low_hills = [(LineString([low_slope(SLOPE, -30), low_slope(SLOPE, D + 30)]), 6, LEAF, BUD, 3),
                 (crest(low_slope, (-14, -6), (10, 0), (34, 14)), 11, BUD, LEAF, 4), (crest(low_slope, (-14, 52), (6, 58), (24, 56)), 9, LEAF, BUD, 4),
                 (crest(low_slope, (44, -14), (50, 2)), 8, PINE, LEAF, 4), (crest(low_slope, (46, 66), (58, 50), (66, 26)), 9, LEAF, BUD, 4),
                 (crest(low_slope, (74, -12), (84, 6), (95, 28)), 10, BUD, LEAF, 4), (crest(low_slope, (84, 70), (94, 58)), 9, PINE, LEAF, 4),
                 (crest(low_slope, (112, 66), (114, 50), (115, 32)), 9, BUD, LEAF, 4), (crest(low_slope, (112, -10), (124, 6)), 9, PINE, LEAF, 4)]
    high_field = box(-H - TOP_WIDE - SLOPE - 25, -30, -H - TOP_WIDE, D + 30)
    high_hills = [(LineString([high_slope(-SLOPE, 32), high_slope(-SLOPE, D + 30)]), 6, LEAF, BUD, 3), (LineString([high_slope(-SLOPE, -30), high_slope(-SLOPE, 24)]), 4.4, PINE, LEAF, 1),
                  (crest(high_slope, (14, 0), (-10, -6), (-26, -4)), 11, BUD, LEAF, 4), (crest(high_slope, (14, 60), (-10, 54), (-34, 38)), 11, LEAF, BUD, 4),
                  (crest(high_slope, (-42, 68), (-50, 56)), 9, PINE, LEAF, 4), (crest(high_slope, (-46, -12), (-56, 6), (-65, 28)), 10, LEAF, BUD, 4),
                  (crest(high_slope, (-72, 66), (-84, 48), (-95, 26)), 10, BUD, LEAF, 4), (crest(high_slope, (-82, -16), (-94, -4)), 9, PINE, LEAF, 4),
                  (crest(high_slope, (-104, -14), (-112, 6), (-114, 24)), 9, LEAF, BUD, 4), (crest(high_slope, (-112, 62), (-124, 48)), 9, PINE, LEAF, 4)]
    cover(low_field, low_hills, W + RIGHT_HIGH)
    cover(high_field, high_hills, -H - TOP_WIDE)

    # the tucks show as a thin line beside the cut: one colour, that of the wall next to them
    for start, way, ink in ((W + RIGHT_HIGH, 1, LEAF), (-H - TOP_WIDE, -1, BUD)):
        for y0, y1 in ((-30, SIDE), (D - SIDE, D + 30)):
            first = LOCK_AT + SHOULDER / 2 + 5.5 if way < 0 and y0 > 0 else 6          # that tuck is shorter: it leaves room for the tongue
            along = sorted((start + way * first, start + way * (SLOPE - 10)))
            put(box(along[0], y0, along[1], y1), ink)

    # ---- the low half: front, right and back are one mountain, seen from the side. Its ridge is the edge of the triangles
    ridge = Polygon([(W - 60, -95), low_front(-2, -3), (W + RIGHT_HIGH, 0), (W + RIGHT_HIGH, D), low_back(-2, -3), (W - 60, D + 95)])
    walls = box(W - 3.5, -95, W + RIGHT_HIGH, D + 95)
    beside = unary_union([walls, box(W + RIGHT_HIGH - 60, D, W + RIGHT_HIGH + 40, D + 60)]).difference(low_field)
    put(ridge.buffer(40, join_style="mitre").intersection(beside), LEAF, rows(ridge, 4, smooth=9), BUD)
    middle_hill = Polygon([(W - 30, -90), *curve([low_front(60, 20), low_front(70, 40), (W + 62, 0), (W + 74, 12), (W + 84, 28), (W + 90, 43), (W + 88, D), low_back(66, 86),
                                                  low_back(54, 66), low_back(40, 40)]), (W - 30, D + 90)])
    put(middle_hill.intersection(walls), BUD, rows(middle_hill, 5, smooth=9), LEAF)
    front_hill = Polygon([(W - 30, -90), *curve([low_front(1.5, -8), low_front(8, 5.5), low_front(21.5, 27), low_front(38, 43.5), low_front(58, 56), low_front(W, 66), (W + 66, 9), (W + 58, 20),
                                                 (W + 48, 31), (W + 54, 43), (W + 68, D), low_back(66, 76), low_back(48, 63), low_back(30, 38), low_back(12, 9), low_back(2, -8)]), (W - 30, D + 90)])
    deep_in = front_hill.buffer(-3.2 * PITCH, quad_segs=24)
    quiet = unary_union([Polygon([low_front(x, z) for x, z in ((-6, -9), (-6, 24), (20, 26.5), (50, 29), (73, 33), (76, 33), (76, -9))]),
                         Polygon([low_back(x, z) for x, z in ((6, -9), (16, 18), (36, 38), (46, 50), (W, 50), (W, -9))]).intersection(deep_in)])
    put(front_hill.intersection(walls), PINE, rows(front_hill, 5, smooth=9), LEAF, quiet)
    foot = Polygon([(W - 30, -90), *curve([low_front(70, -20), (W + 8, 4), (W + 20, 14), (W + 26, 26), (W + 19, 40), (W + 9, D - 2), low_back(75, 1), low_back(70, -16)]), (W - 30, D + 90)])
    put(foot.intersection(walls), LEAF, rows(foot, 4, smooth=6), BUD)
    # the tongue is dark on both of its neighbours, so a hand finds it
    beyond_edge = Polygon([low_back(*diagonal(*q)) for q in ((-20, -AIR - BOARD), (-20, 90), (120, 90), (120, -AIR - BOARD))])
    put(unary_union([panels[n] for n in TONGUE]).buffer(5, join_style="mitre").intersection(beyond_edge), PINE)

    # ---- the high half: sky, one light ridge along the cut, and the foot of the hills on the left side
    far_ridge = Polygon([(5, -90), *curve([high_front(80, 134), high_front(68.5, 112), high_front(57, 95), high_front(40.5, 72), high_front(22, 52), high_front(10, 42), high_front(0, 37),
                                           (-33, 14), (-27, 30), (-29, 44), high_back(0, 34), high_back(11, 41), high_back(25, 53), high_back(42, 74), high_back(57, 96), high_back(66, 112),
                                           high_back(80, 134)]), (5, D + 90)])
    above = box(-H - 1, -95, 3.5, D + 95).difference(box(-H - 20, 0, -H, D))
    put(far_ridge.intersection(above), BUD)
    leaf_hill = Polygon([(6, -60), *curve([high_front(26, 32), high_front(14, 22), high_front(6, 18), high_front(0, 19), (-23, 13), (-17, 29), (-13, 43), high_back(0, 17), high_back(8, 21),
                                           high_back(16, 27), high_back(26, 34)]), (6, D + 60)])
    put(leaf_hill.intersection(above), LEAF, rows(leaf_hill, 4, smooth=6), BUD)
    # ---- the top, and as much of it as hangs over the edges of the walls below
    corner_at, far_end = -H - TOP_WIDE, -H

    def over(d, y):
        return corner_at + d, y
    calm = Polygon([over(*q) for q in ((-8, -20), (-8, 24), (9, 25), (22, 29.5), (60, 29), (72, 24), (100, 16), (100, -20))])
    top_field = box(corner_at, -32, -H + 42, D + 32)
    top_hills = [(LineString([over(0, 32), over(0, D + 40)]), 5, LEAF, BUD, 2), (calm, 1.5, PINE, LEAF, 1), (LineString([over(22, D + 26), over(33, 49)]), 9, BUD, LEAF, 4),
                 (LineString([over(48, D + 26), over(54, 52)]), 7, PINE, LEAF, 3), (Point(over(TOP_WIDE, D)), 15, LEAF, BUD, 4), (LineString([over(100, 24), over(118, 30)]), 9, BUD, LEAF, 4),
                 (LineString([over(108, 60), over(120, 60)]), 6, PINE, LEAF, 3)]
    edge = curve([(-H + 7, -95), (-H + 5, -78), (-H + 4.5, -64), (-H + 6.5, -50), (-H + 5, -34), (-H + 4.5, -18), (-H + 8, 0), (-H + 13, 13), (-H + 19, 27), (-H + 25, 40), (-H + 22, D),
                  (-H + 15, D + 12), (-H + 8.5, D + 26), (-H + 6, D + 42), (-H + 7.5, D + 58), (-H + 5, D + 80), (-H + 6, D + 95)])
    cap = Polygon([(-H - 20, -95), *edge, (-H - 20, D + 95)])
    put(cap.intersection(above), PINE)
    flat = unary_union([box(corner_at, -6, far_end, D + 6), cap.intersection(box(far_end - 1, 0, 0, D))])
    sides = [(90, (-H, 0), cap.intersection(box(-H - 3.5, -90, -H + 40, 0))), (-90, (-H, D), cap.intersection(box(-H - 3.5, D, -H + 40, D + 90)))]
    cover(top_field, top_hills, corner_at, [lambda shape, side=side: affinity.rotate(shape, side[0], origin=side[1]).intersection(side[2]) for side in sides]
          + [lambda shape: shape.intersection(flat)])
    # ---- the base
    near_ground = Polygon([*curve([high_front(12, 5), high_front(0, 8), (-6, 14), (-10, 29), (-8, 44), high_back(0, 5), high_back(12, 4)]), (W + 0.5, D + 12), (W + 0.5, -12)])
    put(near_ground, PINE, rows(near_ground, 2, smooth=6).intersection(box(-40, -20, -1, D + 20)), LEAF)
    return [(shape, ink) for shape, ink in out if not shape.is_empty] + [(ways.intersection(near).difference(box(-20, -20, W + 0.5, 80)).difference(box(-H, -5, 0, D + 5).difference(cap.buffer(0.6))), PAPER)]


def scene_text(shapes, move, size):
    """The picture as a drawing of the whole page. The first shape fills the page, so the layout places it at scale 1."""
    wide, high = size["width"] + 2 * MARGIN, size["height"] + 2 * MARGIN
    body = [f'<path d="M0 0H{wide:.2f}V{high:.2f}H0Z" fill="{PAPER}"/>']
    page = box(0, 0, wide, high)
    for shape, ink in shapes:
        d = compose.path_of(affinity.translate(shape, *move).intersection(page).simplify(0.01))
        if d:
            body.append(f'<path d="{d}" fill="{ink}"/>')
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {wide:.2f} {high:.2f}">{"".join(body)}</svg>\n'


# ---- the words --------------------------------------------------------------------------------------------------

ONE_WHITE = {"leaf": "paper", "pine": "paper"}
MARK_WIDE = 46                                   # the widest that keeps its clear space below the cut; 62 mm does not fit
MARK_AT = {"front": (W - 4.8, 4.8), "top": (7, 5.5)}     # the lower right corner on the front, the lower left one on the top
TURNS = {"high-front": (high_front, 270), "low-front": (low_front, 90), "low-back": (low_back, 90), "high-back": (high_back, 270),
         "left": (lambda y, z: (-z, y), 270), "right": (lambda y, z: (W + z, y), 90), "top": (lambda x, y: (-H - x, y), 180), "base": (lambda x, y: (x, y), 0)}


def layout(panels, move, size):
    """Where everything lies. Words are placed on the walls of the shut block; the turn makes them upright there."""
    items = []

    def at(panel, a, b):
        left, top = panels[panel].bounds[:2]
        x, y = TURNS[panel][0](a, b)
        return round(x - left, 2), round(y - top, 2)

    def words(panel, a, b, size_mm, font, ink, lines, **more):
        x, y = at(panel, a, b)
        turn = {"turn": TURNS[panel][1]} if TURNS[panel][1] else {}
        items.append({"panel": panel, "kind": "text", "x": x, "y": y, "size_mm": size_mm, "font": font, "colour": ink, "lines": lines, **turn, **more})

    def picture(panel, a, b, wide, high, **more):
        """a and b are the corner with the smallest numbers."""
        corners = [at(panel, a, b), at(panel, a + wide, b + high)]
        turn = {"turn": TURNS[panel][1]} if TURNS[panel][1] else {}
        items.append({"panel": panel, "x": min(c[0] for c in corners), "y": min(c[1] for c in corners), "width": wide, **turn, **more})

    tall = MARK_WIDE * MARK_SHAPE
    # front: the high half carries the tea, the low half the mark
    words("high-front", 6.5, 97.5, 11.5, "display", "pine", ["Trà xanh"], label="product-name")
    words("high-front", 6.8, 89.5, 4.4, "text", "black", ["một tôm hai lá"])
    words("high-front", 6.5, 72.5, 11, "display", "pine", ["50 g"], label="net-quantity")
    words("high-front", 6.8, 66, 4.4, "text", "black", ["2 gói × 25 g"], label="net-quantity")
    picture("low-front", MARK_AT["front"][0] - MARK_WIDE, MARK_AT["front"][1], MARK_WIDE, tall, kind="mark", recolour=ONE_WHITE)
    picture("top", *MARK_AT["top"], MARK_WIDE, tall, kind="mark", recolour=ONE_WHITE)
    # back: how to brew on the low half, why it tastes so on the high half
    for z, big, small in ((41, "3 g", "cho 150 ml nước"), (26.3, "80 °C", "nước sôi để nguội bớt"), (11.6, "2 phút", "ủ, rồi rót cạn")):
        words("low-back", W - 6, z, 9, "display", "paper", [big])
        words("low-back", W - 6, z - 4.8, 2.9, "label", "paper", [small])
    words("high-back", 6, 89, 7, "display", "pine", ["Chậm lớn,", "đậm vị."], leading=1.15, align="end")
    words("high-back", 6, 75.2, 2.7, "label", "black", ["Ở lưng chừng đèo, đêm", "lạnh làm búp trà lớn", "chậm. Búp nhỏ, dày", "và đậm."], leading=1.5, align="end")
    left, top = panels["tongue"].bounds[:2]
    x, y = low_back(*diagonal(LOCK_AT, 2.45))         # one word on the tongue, along the cut
    items.append({"panel": "tongue", "kind": "text", "x": round(x - left, 2), "y": round(y - top, 2), "size_mm": 4.4, "font": "display", "colour": "paper", "lines": ["Mở"],
                  "align": "middle", "turn": round(90 + degrees(STEEP), 2)})
    # left side: the legal lines
    z = 88.0
    for label, lines in (("ingredients", ["Thành phần: 100% búp trà xanh"]), ("storage", ["Bảo quản: nơi khô mát,", "đậy kín sau khi mở"]),
                         ("warnings", ["Cảnh báo: không dùng khi trà ẩm,", "mốc hoặc có mùi lạ"]), ("made-on", ["Ngày sản xuất: xem ở đáy hộp"]),
                         ("best-before", ["Hạn sử dụng: 18 tháng", "kể từ ngày sản xuất"]), ("origin", ["Sản xuất tại Việt Nam"]),
                         ("responsible", ["Cơ sở trà Lưng Đèo (tên giả định)", "1 đường Ví Dụ, phường Mẫu,", "Việt Nam"])):
        words("left", D - 6, round(z, 2), 2.4, "label", "black", lines, label=label, leading=1.45)
        z -= 2.4 * 1.45 * len(lines) + 1.3
    # base
    words("base", 7, 11, 3, "label", "paper", ["Ngày sản xuất, số lô"])
    picture("base", 7, 13.5, 50, 13, kind="drawing", file="box/date-field.svg")
    words("base", 7, 37, 3, "label", "paper", ["Mẫu thử của design-os-brand,", "không phải hàng bán"], leading=1.4)

    shown = [n for n in panels if not n.startswith("glue")]
    left, top = panels[shown[0]].bounds[:2]
    behind = {"panels": shown, "file": f"{NAME}/landscape.svg", "x": round(-left - move[0], 3), "y": round(-top - move[1], 3), "width": round(size["width"] + 2 * MARGIN, 2)}
    return {"floods": [{"panels": shown, "colour": "paper"}], "scenes": [behind], "items": items}


def room_around(shapes, panels, wide=MARK_WIDE):
    """The free ground around each mark, to the nearest edge or other colour, and what the record asks for."""
    share = json.loads((HERE / "brand.json").read_text(encoding="utf-8"))["mark"]["clear_space"]["share_of_height"]
    tall, (right, low), (x, y) = wide * MARK_SHAPE, MARK_AT["front"], MARK_AT["top"]
    marks = {"low-front": [low_front(right - wide, low), low_front(right, low + tall)], "top": [(-H - x, y), (-H - x - wide, y + tall)]}
    out = []
    for panel, corners in marks.items():
        mark_, covered, near = MultiPoint(corners).envelope, Polygon(), [panels[panel].exterior.distance(MultiPoint(corners).envelope)]
        for shape, ink in reversed(shapes):
            seen = shape.difference(covered).buffer(-0.05)
            covered = covered.union(shape)
            if ink != PINE and not seen.is_empty:
                near.append(mark_.distance(seen) - 0.05)
        inside = panels[panel].buffer(1e-6).covers(mark_)
        out.append((f"free ground around the mark on {panel}", round(min(near) if inside else 0.0, 2), round(share * tall, 2), "mm", inside and min(near) >= share * tall))
    return out


# ---- the positions ----------------------------------------------------------------------------------------------

def pouch():
    """A plain bag of 25 g in the low half, 137 ml with flat sides: its face to the slope, its top seal and the side towards the reader."""
    front, back = 3, D - 3
    across = lambda a, b: [[a[0], front, a[1]], [b[0], front, b[1]], [b[0], back, b[1]], [a[0], back, a[1]]]
    return [{"points": across((13, 3), (69, 90)), "fill": "#c6d6bd", "edge": "#6f8f6a"}, {"points": across((69, 90), (73.5, 101)), "fill": "#e2ebdc", "edge": "#6f8f6a"},
            {"points": [[13, front, 3], [75, front, 3], [75, front, 92], [69, front, 90]], "fill": "#b2c6a8", "edge": "#6f8f6a"}]


def positions():
    lifted = {"low-lid": -55, "low-lid-front": 60, "low-lid-back": 60}
    return {"poses": [{"name": "Đóng", "turn": 27, "tilt": 20, "packs": [stood()], "glued": pairs()},
                      {"name": "Mở nửa chừng", "turn": -20, "tilt": 26, "packs": [stood(45)], "glued": pairs()},
                      {"name": "Mở hết", "turn": -16, "tilt": 44, "packs": [stood(90)], "glued": pairs()},
                      {"name": "Nhấc một nắp", "turn": -24, "tilt": 34, "packs": [stood(90, **lifted)], "shapes": pouch(), "glued": pairs()},
                      {"name": "Mặt sau", "turn": 208, "tilt": 20, "packs": [stood()], "glued": pairs()}]}


def pairs():
    return [[f"{SURFACE}:{a}", f"{SURFACE}:{b}"] for a, b in GLUED]


# ---- the press sheet --------------------------------------------------------------------------------------------

SHEET, GRIP, BETWEEN = (1020, 720), 20, 6.35      # long side, short side, what the machine needs of each, two bleeds


def on_sheet(whole):
    """How many blanks lie on a sheet, long side of the blank along the short side of the sheet, every second one turned round."""
    one = affinity.translate(whole, -whole.bounds[0], -whole.bounds[1])
    wide, high = one.bounds[2:]
    turned, best = affinity.rotate(one, 180), (0,)

    def pitch(a, b):
        around, step = a.buffer(BETWEEN, join_style="mitre"), int(high + BETWEEN) + 1
        while step > 1 and not around.intersects(affinity.translate(b, 0, step - 1)):
            step -= 1
        return step
    for shift in range(0, int(SHEET[1] - GRIP - wide - BETWEEN) + 1, 3):
        steps = pitch(one, affinity.translate(turned, shift, 0)), pitch(affinity.translate(turned, shift, 0), one)
        count, used = 1, high + BETWEEN
        while used + steps[(count - 1) % 2] <= SHEET[0] - GRIP:
            used += steps[(count - 1) % 2]
            count += 1
        best = max(best, (count, -sum(steps) / 2, -used, shift))
    return {"up": best[0], "pitch": -best[1], "used": -best[2], "shift": best[3]}


# ---- write everything -------------------------------------------------------------------------------------------

def figures(rows, panels, size, sheet):
    found = {claim: (value, unit) for claim, value, _, unit, _ in rows}
    first = lambda start: next(v for k, v in found.items() if k.startswith(start))
    whole = unary_union(list(panels.values()))
    room = [round(POUCH_ML / first(f"25 g of tea fills this much of the {t}")[0] * 100) for t in ("low", "high")]
    n = lambda value, unit, what: {"value": round(value, 2), "unit": unit, "what": what}
    return {
        "closed": [n(W, "mm", "width"), n(D, "mm", "depth"), n(H, "mm", "height")],
        "open": [n(H + W, "mm", "length on the table"), n(D, "mm", "depth"), n(H, "mm", "height of the right peak"), n(W, "mm", "height of the left peak")],
        "cut": [n(degrees(STEEP), "degrees", "right slope"), n(degrees(FLAT), "degrees", "left slope"), n(LONG, "mm", "length of the diagonal")],
        "board": [n(BOARD, "mm", "thickness"), n(GRAMS, "g/m2", "weight of the board"), n(whole.area * GRAMS / 1e6, "g", "weight of the empty box")],
        "volume": [n(room[0], "ml", "inside the low half"), n(room[1], "ml", "inside the high half"), n(POUCH_ML, "ml", "loose leaf, 25 g")],
        "play": [n(first("shut, air between")[0], "mm", "between the two shut lids"), n(SIDE - BOARD, "mm", "each side of a lid, beside its tuck"),
                 n(first("the low lid ends above")[0], "mm", "low lid above the hinge board"), n(first("the high lid ends above")[0], "mm", "high lid above the hinge board"),
                 n(TUCK, "mm", "side tucks"), n(GLUE, "mm", "glue flaps")],
        "closure": [n(NECK, "mm", "neck of the tongue"), n(SHOULDER, "mm", "shoulders of the tongue"), n(SLIT, "mm", "slit length"), n(SLIT_WIDE, "mm", "slit width"),
                    n(first("the shoulder of the tongue")[0], "mm", "each shoulder behind the slit"), n(TONGUE_IN, "mm", "tongue behind the wall")],
        "blank": [n(size["width"], "mm", "width"), n(size["height"], "mm", "height"), n(whole.area / 100, "cm2", "board used")],
        "press-sheet": [n(SHEET[1], "mm", "short side"), n(SHEET[0], "mm", "long side"), n(sheet["up"], "blanks", "one piece, on one sheet"), n(sheet["pitch"], "mm", "mean pitch"),
                        n(sheet["shift"], "mm", "shift of every second blank"), n(100 * sheet["up"] * whole.area / (SHEET[0] * SHEET[1]), "%", "of the sheet used")],
        "movement": [{"claim": claim, "value": value, "limit": limit, "unit": unit, "holds": bool(holds)} for claim, value, limit, unit, holds in rows]}


def surface(data, size):
    """The entry in the record: press, process, material and label are those of the tea box."""
    tea = next(s for s in data["surfaces"] if s["id"] == "tea-box")
    return {"id": SURFACE, "object": "Hộp Nửa đường cho 50 g trà, hai nửa mở ra thành con đèo", "material": tea["material"], "process": tea["process"], "mark_width_mm": MARK_WIDE,
            "press": tea["press"], "dieline": {"generator": "design-os-brand", "style": "drawn", "size_mm": size, "svg": f"{NAME}/dieline.svg"}, "label": {**tea["label"], "units": {"count": 2, "each": 25}},
            "layout": f"{NAME}/layout.json", "artwork": f"{NAME}/artwork.svg", "poses": f"{NAME}/poses.json"}


def main():
    folder = HERE / NAME
    folder.mkdir(exist_ok=True)
    panels, holes = blank()
    box_, text, move, size = boxed(panels, holes)
    print("movement")
    rows = movement(box_)
    if told(rows):
        raise SystemExit("the box does not move as drawn; nothing is written")
    whole, shapes = unary_union(list(panels.values())), landscape(panels)
    if told(room_around(shapes, panels)):
        raise SystemExit("something comes too near to the mark; nothing is written")
    save = lambda name, value: (folder / name).write_text(value if isinstance(value, str) else json.dumps(value, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    save("dieline.svg", text)
    save("landscape.svg", scene_text(shapes, move, size))
    save("layout.json", layout(panels, move, size))
    save("poses.json", positions())
    save("numbers.json", figures(rows, panels, size, on_sheet(whole)))
    path = HERE / "brand.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    entry, known = surface(data, size), [s["id"] for s in data["surfaces"]]
    data["surfaces"] = [entry if s["id"] == SURFACE else s for s in data["surfaces"]] + ([] if SURFACE in known else [entry])
    rec.save(HERE, data)
    compose.write(HERE, SURFACE)
    checked()


def checked():
    """What the tool says about this surface."""
    data = rec.load(HERE)
    print("record", rec.problems(data) or "ok")
    for name, report in (("mark", mark.audit(HERE)), ("colour", colour.proof(HERE)), ("type", typeface.check(HERE)), ("artwork", artwork.check(HERE))):
        print(name, "ok" if report["ok"] else "FAIL")
        for finding in report.get("findings", []):
            print("  ", finding)
    print("poses", poses.check(HERE, f"{NAME}/poses.json") or "ok")


if __name__ == "__main__":
    if "--prove" in sys.argv:
        raise SystemExit(1 if prove() else 0)
    main()
