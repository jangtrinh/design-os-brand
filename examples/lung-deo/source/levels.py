"""Mười lăm tầng: lift the peak and a road of fifteen steps unfolds behind it, one tea sachet on each step.

The script draws two dielines (the box, and the strip with its two ribbons), folds them, moves the lid up and down and
stops when something does not fit. Run from any folder: python source/levels.py

Glued in this order: 1 the four corner flaps of the body, then those of the lid, inside the side walls. 2 The flap
glue-join under step 8, so the strip is one piece. 3 One sachet on every step. 4 The strip is folded into a closed stack
and pressed to its height. 5 The right ribbon onto the hanger and the bends 13, 11 to 1, the left one onto the bends 14,
12 to 2, its lower end on step 1 and its upper end under the roof card; the pieces between are folded inwards.
6 The roof card under the top of the lid. 7 The stack goes down into the body and the lid with it.

Points in space are (across, away, up) in millimetres. The box stands at 0, 0, 0 with its front at away = 0.
"""
import json
import sys
from math import acos, asin, atan2, ceil, cos, degrees, hypot, pi, radians, sin, sqrt, tan
from pathlib import Path

import numpy as np
from shapely import affinity, distance as shapely_distance, points as shapely_points, set_precision
from shapely.geometry import LineString, Point, Polygon, box as rect
from shapely.ops import polygonize, unary_union

from design_os_brand import artwork, colour, compose, dieline, fold, mark, poses, record as rec, svg, typeface

sys.path.insert(0, str(Path(__file__).resolve().parent))
from hills_from_above import curve, isolines, parts, softmin  # noqa: E402  the brand's own way of drawing hills

HERE = Path(__file__).resolve().parents[1]
OUT = HERE / "levels"
BOX, STRIP, BACK = "levels-box", "levels-strip", "levels-strip-back"
STEPS = 15

# ---- the tea and its sachet ---------------------------------------------------------------------------------------
NET_G = 45            # 15 sachets of 3 g: 50 g does not divide by 15, and the label must state a true sum
ML_PER_G = 6.0        # 300 ml for 50 g, the design figure of the research; pour the real tea before fixing the size
LOOSE = 1.10          # tea lying in a pouch does not fill it evenly
FILM = 0.2            # two films and the fin seal
CARD, BOARD = 0.3, 0.5    # strip and ribbons 230 g/m2; box 350 to 400 g/m2
SEAL, CLOSE = 5.0, 1.5    # flat end seal; the pouch closes to it over 1.5 times its thickness

# ---- the box, outside -----------------------------------------------------------------------------------------------
WIDE, DEEP = 100.0, 73.2      # whole numbers of CELL, so the picture closes round the lid
PLAY = 1.0            # lid over body, every side
GAP = 1.9             # strip inside body, every side: 1 mm is left where a step swings or a sachet end stands out
OVER = 24.0           # the lid reaches this far down over the body, measured upright
FALL = 44.0           # the cut falls this much over the width of the lid
HEAD = 4.0            # free height above the closed stack
FLAP = 14.0           # every glue flap

# ---- the strip and its ribbons -----------------------------------------------------------------------------------------
DROP = 14.0           # each step falls this much once the ribbons are tight
ROAD_LOW, ROAD_HIGH = 19.0, 7.5   # open band in front of the sachet, on step 1 and on step 15
REAR = 1.5            # card behind the sachet
RIBBON = 14.0         # wide enough to keep a step from tipping, narrow enough to leave the road in sight
APART = 10.0          # between two blanks on the sheet
MARGIN = 10.0
SHEET = (720, 1020)
REACH = 450.0
SLIDE = 1.0           # least air beside anything that slides
MEETS = 0.3           # the road may jump this far where it crosses a fold or changes to the other side of the card


class DoesNotWork(Exception):
    """The box does not do what it claims. The message says where."""


def need(true, words):
    if not true:
        raise DoesNotWork(words)


def pouch(volume, foot, length):
    """The pressed pouch: its thickness and the flat width of film that gives this footprint.

    Pressed between two cards a pouch is a slab with round sides. The girth of the film stays, so it gets narrower
    as it gets thicker. Each end closes to its flat seal over CLOSE times the thickness.
    """
    flat, low = foot, 0.0
    for _ in range(40):
        low, high = 0.5, 25.0
        for _ in range(50):
            t = (low + high) / 2
            section = (flat - pi * t / 2) * t + pi * t * t / 4
            low, high = (t, high) if section * (length - 2 * SEAL - CLOSE * t) < volume else (low, t)
        flat = foot + (pi / 2 - 1) * low
    return low, flat


STEP_G = NET_G / STEPS
VOLUME = STEP_G * ML_PER_G * LOOSE * 1000
BODY_W, BODY_D = WIDE - 2 * (2 * BOARD + PLAY), DEEP - 2 * (BOARD + PLAY)     # corner flaps lie on the side walls only
LONG = round(BODY_W - 2 * (2 * BOARD + GAP + CARD) - CARD, 1)                 # one step, bend to bend
STRIP_D = BODY_D - 2 * (BOARD + GAP)                                         # the deepest place of the strip, step 1
SACHET_L = LONG - 6
SACHET_D = STRIP_D - ROAD_LOW - REAR
THICK, FLAT_D = pouch(VOLUME, SACHET_D, SACHET_L)
PITCH = ceil((THICK + CARD + FILM) * 10) / 10     # one closed step; the box height follows from it
SPINE = PITCH                                     # each bend has a small upright face as high as the closed step
HANGER = PITCH + HEAD
HIGH = round(BOARD + STEPS * PITCH + HEAD + CARD + BOARD, 1)
SLOPE = FALL / WIDE
SIDE = (WIDE - BODY_W) / 2                        # from the outside of the lid to the outside of the body
FREE = 2 * DROP + SPINE                           # ribbon between two glued places: this length sets the slope


def free(side, n):
    """The free ribbon above the place where the lower end of step n + 1 is held, and where its middle crease lies.

    Closed, the upper leg lies flat under the step above, so the lower leg can pass over the thin end of the sachet.
    """
    if (side, n) == ("left", STEPS - 1):
        gap = HANGER - CARD                                    # its top end is glued under the roof card, straight above
        whole = hypot(gap + DROP, LONG - sqrt(LONG ** 2 - DROP ** 2))      # the closed bend; the open one stands further in
    else:
        shorter = CARD if (side, n) in (("left", 6), ("left", 0)) else 0       # the joint flap; the end glued on step 1
        whole, gap = FREE - shorter, SPINE - shorter
    down = gap - 1.7 * CARD                                    # the fold lies this deep: two cards and a little air
    low, high = 0.0, whole / 2
    for _ in range(50):
        out = (low + high) / 2
        low, high = (out, high) if hypot(out, gap - down) + hypot(out, down) < whole else (low, out)
    first = round(hypot(low, gap - down), 2)
    return first, round(whole - first, 2)


def spine(n):
    """Bend 8 is one card higher, because the joint flap lies under step 8."""
    return round(SPINE + (CARD if n == 8 else 0), 2)


def body_top(x):
    """The upper edge of the body, x from the left of the lid. The right wall carries the closed lid."""
    return HIGH - BOARD - SLOPE * (WIDE - SIDE - x)


def lid_low(x):
    return body_top(x) - OVER


# ---- dielines ----------------------------------------------------------------------------------------------------------


class Blank:
    """Panels as outlines. Where two touch they are joined by a fold; every other edge is cut."""

    def __init__(self):
        self.panels, self.folds, self.glue = {}, {"CREASE": [], "PERF": []}, []

    def add(self, name, points, onto=None, kind="CREASE"):
        panel = set_precision(Polygon(points), 0.01)
        need(panel.is_valid and name not in self.panels, f"panel {name} is not one clean outline")
        if onto:
            seam = panel.intersection(self.panels[onto])
            need(seam.length > 1, f"{name} does not touch {onto}")
            self.folds[kind].append(seam)
        self.panels[name] = panel
        return panel

    def moved(self, dx, dy):
        out = Blank()
        out.panels = {n: affinity.translate(p, dx, dy) for n, p in self.panels.items()}
        out.folds = {k: [affinity.translate(s, dx, dy) for s in rows] for k, rows in self.folds.items()}
        out.glue = [affinity.translate(s, dx, dy) for s in self.glue]
        return out

    def mirrored(self, wide):
        """The same blank seen from the back of a sheet `wide` mm wide. The join is no glue flap there: its glue is on the front."""
        flip, out = lambda shape: affinity.affine_transform(shape, [-1, 0, 0, 1, wide, 0]), Blank()
        out.panels = {behind(n): flip(p) for n, p in self.panels.items()}
        out.folds = {k: [flip(line) for line in rows] for k, rows in self.folds.items()}
        return out

    @property
    def area(self):
        return unary_union(list(self.panels.values()))


def behind(name):
    return "join" if name == "glue-join" else name


def _segments(shape):
    for part in getattr(shape, "geoms", [shape]):
        if hasattr(part, "exterior"):
            yield from _segments(part.exterior)
            for ring in part.interiors:
                yield from _segments(ring)
        elif not part.is_empty and part.geom_type in ("LineString", "LinearRing"):
            yield from zip(part.coords, list(part.coords)[1:])


def write_dieline(path, blanks):
    layers = {"CUT": [b.area.boundary for b in blanks], "GLUE": [g for b in blanks for g in b.glue]}
    for kind in ("CREASE", "PERF"):
        layers[kind] = [s for b in blanks for s in b.folds[kind]]
    inks = {"CUT": "#ff0000", "CREASE": "#00a040", "PERF": "#0000ff", "GLUE": "#ff00ff"}
    dash = {"CREASE": ' stroke-dasharray="4 3"', "PERF": ' stroke-dasharray="1.5 1.5"', "GLUE": ' stroke-dasharray="1 2"'}
    parts = []
    for layer, shapes in layers.items():
        rows = "".join(f'<line x1="{a[0]:.2f}" y1="{a[1]:.2f}" x2="{b[0]:.2f}" y2="{b[1]:.2f}"/>'
                       for shape in shapes for a, b in _segments(shape))
        parts.append(f'<g id="{layer}" stroke="{inks[layer]}"{dash.get(layer, "")}>{rows}</g>')
    names = ""
    for blank in blanks:
        for name, panel in blank.panels.items():
            spot = panel.representative_point()
            names += f'<circle id="{name}" cx="{spot.x:.2f}" cy="{spot.y:.2f}" r="0.5" stroke="none"/>'
    low = unary_union([b.area for b in blanks]).bounds
    need(abs(low[0] - MARGIN) < 0.01 and abs(low[1] - MARGIN) < 0.01, "the blanks do not start 10 mm from the page edge")
    page = f"{low[2] + MARGIN:.2f} {low[3] + MARGIN:.2f}"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {page}" fill="none" stroke-width="0.3">'
                    + "".join(parts) + f'<g id="NAMES">{names}</g></svg>\n', encoding="utf-8")
    return {"width": round(low[2] - low[0], 2), "height": round(low[3] - low[1], 2)}


def tray(wide, deep, left, right, up):
    """A tray cut from one piece. `left` and `right` are the heights of the side walls; front and back slope between them.

    up = 1: the front lies above the middle panel (the body, seen from below); up = -1: it lies under it (the lid).
    The front and back stand half a board inside the ends of the side walls' creases, so their flaps lie on the inside.
    """
    b, mid = Blank(), "top" if up < 0 else "base"
    name = lambda n: f"{'lid' if up < 0 else 'body'}-{n}"
    b.add(mid, [(0, 0), (wide, 0), (wide, deep), (0, deep)])
    b.add(name("left"), [(0, 0), (0, deep), (-left, deep), (-left, 0)], mid)
    b.add(name("right"), [(wide, 0), (wide, deep), (wide + right, deep), (wide + right, 0)], mid)
    edge = lambda x: left + (right - left) * x / wide
    for wall, y, way in (("front", 0 if up > 0 else deep, -1 if up > 0 else 1), ("back", deep if up > 0 else 0, 1 if up > 0 else -1)):
        x0, x1 = BOARD, wide - BOARD
        b.add(name(wall), [(x0, y), (x1, y), (x1, y + way * edge(x1)), (x0, y + way * edge(x0))], mid)
        for side, x, out, tall in (("l", x0, -1, edge(x0)), ("r", x1, 1, edge(x1))):
            short = tall - 1.5                          # the flap ends 1.5 mm before the cut edge, so it never shows
            flap = b.add(f"glue-{'lid' if up < 0 else 'body'}-{wall}-{side}",
                         [(x, y + way * 1), (x + out * FLAP, y + way * 5), (x + out * FLAP, y + way * (short - 4)), (x, y + way * short)],
                         name(wall))
            core = flap.buffer(-3)
            c = core.centroid
            b.glue.append(LineString([(c.x, core.bounds[1]), (c.x, core.bounds[3])]))
    return b


def box_blanks():
    lid = tray(WIDE, DEEP, HIGH - lid_low(0), HIGH - lid_low(WIDE), -1)
    body = tray(BODY_W, BODY_D, body_top(SIDE), body_top(WIDE - SIDE), 1)
    low = lid.area.bounds
    lid = lid.moved(MARGIN - low[0], MARGIN - low[1])
    low = body.area.bounds
    return lid, body.moved(lid.area.bounds[2] + APART - low[0], MARGIN - low[1])


def strip_depth(u):
    """The strip is the road, so it is cut narrower as it climbs. u runs down the road from the top of step 15."""
    whole = STEPS * LONG + (STEPS - 1) * SPINE
    return STRIP_D - (ROAD_LOW - ROAD_HIGH) * (1 - min(max(u / whole, 0), 1))


def strip_blanks():
    """Two pieces, joined under step 8. On the sheet the road falls to the right and its front edge is at the bottom."""
    pieces, u = [], -LONG - HANGER

    def run(blank, x, u, name, long, onto=None, kind="CREASE"):
        d0, d1 = strip_depth(u), strip_depth(u + long)
        blank.add(name, [(x, 0), (x + long, 0), (x + long, d1), (x, d0)], onto, kind)
        return x + long, u + long

    top, x = Blank(), 0.0
    x, u = run(top, x, u, "glue-roof", LONG)
    x, u = run(top, x, u, "hanger", HANGER, "glue-roof")
    before = "hanger"
    for n in range(STEPS, 8, -1):
        x, u = run(top, x, u, f"step-{n}", LONG, before, "PERF")
        x, u = run(top, x, u, f"bend-{n - 1}", spine(n - 1), f"step-{n}")
        before = f"bend-{n - 1}"
    d = strip_depth(u)
    top.add("glue-join", [(x, 0), (x + FLAP, 2), (x + FLAP, d - 2), (x, d)], before, "PERF")
    top.glue.append(LineString([(x + FLAP / 2, 5), (x + FLAP / 2, d - 5)]))
    top.glue += [LineString([(8, y), (LONG - 8, y)]) for y in (12, 40)]
    low, x, before = Blank(), 0.0, None
    for n in range(8, 0, -1):
        x, u = run(low, x, u, f"step-{n}", LONG, before, "PERF")
        if n > 1:
            x, u = run(low, x, u, f"bend-{n - 1}", SPINE, f"step-{n}")
            before = f"bend-{n - 1}"
    pieces += [top, low]
    for side in ("left", "right"):
        pieces.append(ribbon(side))
    y, out = MARGIN, []
    for piece in pieces:
        low_x, low_y, _, high_y = piece.area.bounds
        out.append(piece.moved(MARGIN - low_x, y - low_y))
        y += high_y - low_y + APART
    return out


def ribbon(side):
    """One ribbon. It is glued flat on the upright face of every second bend and folds inwards between them.

    Right under each glued place it is a row of small cuts, so the torn step takes its piece of ribbon along.
    """
    b, x, before = Blank(), 0.0, None

    def piece(name, long, kind="CREASE"):
        nonlocal x, before
        b.add(name, [(x, 0), (x + long, 0), (x + long, RIBBON), (x, RIBBON)], before, kind)
        if "hold" in name or name.startswith("glue"):
            b.glue.append(LineString([(x + long / 2, 2), (x + long / 2, RIBBON - 2)]))
        x, before = x + long, name
    if side == "left":
        piece("glue-ribbon-top", FLAP)
        piece("left-14-a", free("left", 14)[0])
        piece("left-14-b", free("left", 14)[1])
        holds = range(STEPS - 1, 0, -2)
    else:
        piece("right-hold-15", HANGER)
        holds = range(STEPS - 2, 0, -2)
        piece("right-13-a", free("right", 13)[0], "PERF")
        piece("right-13-b", free("right", 13)[1])
    for n in holds:
        piece(f"{side}-hold-{n}", spine(n))
        if n >= 2:
            piece(f"{side}-{n - 2}-a", free(side, n - 2)[0], "PERF")
            piece(f"{side}-{n - 2}-b", free(side, n - 2)[1])
    if side == "left":
        piece("glue-ribbon-end", FLAP)
    return b


# ---- how it hangs, and the positions ----------------------------------------------------------------------------------

BACK_EDGE = DEEP - 2 * BOARD - PLAY - GAP                     # where the straight back edge of the strip runs
RIGHT_END = WIDE / 2 + LONG / 2                               # the fold of the hanger, under the lid
RIBBON_Y = BACK_EDGE - REAR - SACHET_D / 2                    # the ribbons carry the sachets at their middle


def chain(lift, last=1):
    """Where every step is when the lid stands `lift` above its closed place. `last` is the lowest step still there.

    The lid pulls the upper step first. As soon as the ribbons are tight there, the next step comes up. What the lid has
    not reached yet still lies in the body. Returns ({step: (upper end, lower end)}, height of the roof card, free air).
    """
    roof = HIGH + lift - BOARD - CARD / 2
    floor = BOARD + CARD / 2 + (SPINE if last > 1 else 0)     # a torn strip stands on the bend that stayed with it
    steps = range(STEPS, last - 1, -1)
    spare = roof - floor - HANGER - (len(steps) - 1) * SPINE
    x, z, out, heading = RIGHT_END, roof - HANGER, {}, -1
    for n in steps:
        fall = min(max(spare, 0), DROP)
        spare -= fall
        upper = (x, z)
        x, z = x + heading * sqrt(LONG ** 2 - fall ** 2), z - fall
        out[n] = (upper, (x, z))
        z, heading = z - SPINE, -heading
    return out, roof, max(spare, 0)


def two_legs(p, q, legs, inward):
    """Where the middle crease of a free piece of ribbon stands between two glued places."""
    gap = hypot(q[0] - p[0], q[1] - p[1])
    along = (gap ** 2 + legs[0] ** 2 - legs[1] ** 2) / (2 * gap)
    out = sqrt(max(legs[0] ** 2 - along ** 2, 0))
    nx, nz = (q[1] - p[1]) / gap, -(q[0] - p[0]) / gap
    if nx * inward < 0:
        nx, nz = -nx, -nz
    return p[0] + (q[0] - p[0]) * along / gap + nx * out, p[1] + (q[1] - p[1]) * along / gap + nz * out


def heading(p, q):
    return degrees(atan2(q[1] - p[1], q[0] - p[0]))


def turns(route, sign):
    """Fold angles from the direction of each panel. route = [(panel, direction in degrees)], the first is the root."""
    folds = {}
    for (_, a), (name, b) in zip(route, route[1:]):
        folds[name] = round(sign * ((b - a + 180) % 360 - 180), 6)
    return folds


def strip_packs(lift, last=1):
    """The two pieces of the strip and the ribbons, folded for one height of the lid. Returns (packs, glued pairs)."""
    at, roof, _ = chain(lift, last)
    packs, glued = [], []
    route = [("glue-roof", 0.0), ("hanger", -90.0)]
    for n in range(STEPS, 8, -1):
        way = heading(*at[n]) if n in at else 0.0
        route += [(f"step-{n}", way), (f"bend-{n - 1}", -90.0)]
    route.append(("glue-join", heading(*at[8]) if 8 in at else 0.0))
    gone = [f"step-{n}" for n in range(9, last)] + [f"bend-{n}" for n in range(8, last - 1)] + (["glue-join"] if last > 8 else [])
    packs.append({"surface": STRIP, "id": "strip", "root": "glue-roof", "at": [RIGHT_END - LONG, BACK_EDGE, roof], "across": [1, 0, 0],
                  "down": [0, -1, 0], "folds": turns(route, -1), "hide": gone})
    glued.append(["strip:glue-roof", "lid:top"])
    if last <= 8:
        route = []
        for n in range(8, 0, -1):
            route.append((f"step-{n}", heading(*at[n]) if n in at else 0.0))
            route += [(f"bend-{n - 1}", -90.0)] if n > 1 else []
        slope = radians(route[0][1])
        gone = [f"step-{n}" for n in range(1, last)] + [f"bend-{n}" for n in range(1, last - 1)]
        packs.append({"surface": STRIP, "id": "strip-low", "root": "step-8", "at": [at[8][0][0], BACK_EDGE, at[8][0][1]],
                      "across": [cos(slope), 0, sin(slope)], "down": [0, -1, 0], "folds": turns(route, -1), "hide": gone})
        glued.append(["strip:glue-join", "strip-low:step-8"])
    whose = lambda n: "strip" if n >= 8 else "strip-low"
    for side, inward, sign in (("left", 1, 1), ("right", -1, -1)):
        off = -inward * CARD
        if side == "left":
            start = (RIGHT_END - LONG + off, roof - CARD)
            route, before = [("glue-ribbon-top", 180.0)], start
            root, place, across, down = "glue-ribbon-top", [start[0] + FLAP, RIBBON_Y - RIBBON / 2, start[1]], [-1, 0, 0], [0, 1, 0]
            glued.append([f"{side}:glue-ribbon-top", "strip:glue-roof"])
        else:
            start = (RIGHT_END + off, roof)
            route, before = [("right-hold-15", -90.0)], (start[0], roof - HANGER)
            root, place, across, down = "right-hold-15", [start[0], RIBBON_Y + RIBBON / 2, start[1]], [0, 0, -1], [0, -1, 0]
            glued.append([f"{side}:right-hold-15", "strip:hanger"])
        hide = []
        for n in range(STEPS - 1 if side == "left" else STEPS - 2, -1, -2):
            end = n == 0
            if n + 1 in at:                                   # the lower end of step n + 1 is held here
                x, z = at[n + 1][1]
                target = (x + off, z + (CARD if end else 0))
                knee = two_legs(before, target, free(side, n), inward)
                route += [(f"{side}-{n}-a", heading(before, knee)), (f"{side}-{n}-b", heading(knee, target))]
                if end:
                    route.append(("glue-ribbon-end", heading(at[1][1], at[1][0])))
                    glued.append([f"{side}:glue-ribbon-end", "strip-low:step-1"])
                else:
                    route.append((f"{side}-hold-{n}", -90.0))
                    glued.append([f"{side}:{side}-hold-{n}", f"{whose(n)}:bend-{n}"])
                before = (target[0], target[1] - spine(n))
            else:
                hide += [f"{side}-{n}-a", f"{side}-{n}-b"] + (["glue-ribbon-end"] if end else [f"{side}-hold-{n}"])
        packs.append({"surface": STRIP, "id": side, "root": root, "at": place, "across": across, "down": down,
                      "folds": turns(route, sign), "hide": hide})
    return packs, glued


def box_packs(lift):
    square = lambda walls: {n: 90 for n in walls}
    flaps = lambda who: [f"glue-{who}-{w}-{s}" for w in ("front", "back") for s in "lr"]
    packs = [{"surface": BOX, "id": "body", "root": "base", "at": [SIDE, BOARD + PLAY, 0], "across": [1, 0, 0], "down": [0, 1, 0],
              "folds": square(["body-front", "body-back", "body-left", "body-right", *flaps("body")])},
             {"surface": BOX, "id": "lid", "root": "top", "at": [0, DEEP, HIGH + lift], "across": [1, 0, 0], "down": [0, -1, 0],
              "folds": square(["lid-front", "lid-back", "lid-left", "lid-right", *flaps("lid")])}]
    glued = [[f"{who}:glue-{who}-{w}-{s}", f"{who}:{who}-{'left' if s == 'l' else 'right'}"]
             for who in ("lid", "body") for w in ("front", "back") for s in "lr"]
    return packs, glued


def pose(lift, last=1, **more):
    boxes, one = box_packs(lift)
    strips, two = strip_packs(lift, last)
    return {"packs": boxes + strips, "glued": one + two, **more}


def both_sides(plan):
    """A position as the viewer sees it: each panel of the strip from the side of the card that is turned to us."""
    camera = poses.Camera(plan.get("turn", poses.TURN), plan.get("tilt", poses.TILT))
    packs, now = [], {}
    for pack, panels in poses.Stage(HERE).fold({k: v for k, v in plan.items() if k != "shapes"}):
        if pack["surface"] != STRIP:
            packs.append(pack)
            continue
        gone = set(pack.get("hide", []))
        away = {n for n, spot_ in panels.items() if sum(a * b for a, b in zip(spot_.printed, camera.near)) < 0}
        root = panels[pack["root"]]
        x0, y0, x1, _ = root.area.bounds
        packs += [{**pack, "hide": sorted(gone | away)},
                  {"surface": BACK, "id": pack["id"] + "-back", "root": behind(pack["root"]), "at": list(root.at(x1, y0)),
                   "across": [-v for v in root.across], "down": list(root.down), "folds": {behind(n): -v for n, v in pack["folds"].items()},
                   "hide": sorted(behind(n) for n in panels if n in gone or n not in away)}]
        now.update({f"{pack['id']}:{n}": f"{pack['id']}-back:{behind(n)}" for n in away})
    return {**plan, "packs": packs, "glued": [[now.get(a, a), now.get(b, b)] for a, b in plan["glued"]]}


OPEN = STEPS * DROP                                           # the lift at which all fifteen steps are open


# ---- does it work? Every length below is read back from the finished dielines, not from the numbers above -----------------

FILM_G = 2 * FLAT_D * SACHET_L * 60e-6                         # film of 60 g/m2
CARD_G = 230e-6                                                # grams per mm2
STRING = 60.0                                                  # N per mm, the pull of a ribbon that is stretched
CLEAR = 3.0                                                    # the lowest step passes this far above the rim


def printed_on(path, flip, lies):
    """What a print shows, laid on the front of the strip: (ink, the white road, the words on step 8)."""
    ink, road, said = Polygon(), Polygon(), []
    for shape in svg.read(path).shapes:
        area = affinity.affine_transform(shape.area, [-1, 0, 0, 1, flip, 0]) if flip else shape.area
        if shape.fill == INK["paper"]:
            ink = ink.difference(area)
            road = area if area.bounds[2] - area.bounds[0] > 300 else road
        elif lies is not None and "text" in shape.data and area.centroid.within(lies):
            said.append(area)
        else:
            ink = ink.union(area)
    return ink, road, unary_union(said)


class Built:
    """The box as it lies in the dieline files, and what is printed on both sides of its strip."""

    def __init__(self, folder):
        self.stage = poses.Stage(folder)
        self.strip, self.box = self.stage.box(STRIP), self.stage.box(BOX)
        wide = lambda n: self.strip.panels[n].bounds[2] - self.strip.panels[n].bounds[0]
        tall = lambda n: self.strip.panels[n].area / wide(n)
        self.long = {n: wide(f"step-{n}") for n in range(1, STEPS + 1)}
        self.spine = {n: wide(f"bend-{n}") for n in range(1, STEPS)}
        self.hanger, self.step_g = wide("hanger"), {n: STEP_G + FILM_G + CARD_G * tall(f"step-{n}") * (wide(f"step-{n}") + SPINE) for n in self.long}
        self.legs = {(s, int(n)): (wide(f"{s}-{n}-a"), wide(f"{s}-{n}-b")) for s, n, end in
                     (p.split("-") for p in self.strip.panels if p.endswith("-a"))}
        self.held = {n for n in range(1, STEPS) if self._holds(n)} | ({0} if "glue-ribbon-end" in self.strip.panels else set())
        self.thick, self.squeeze, self.short_lid, self.deeper = THICK, 0.0, 0.0, 0.0
        self.long_flap, self.skimp, self.bigger = 0.0, 0.0, 0.0      # changed only to plant a fault
        self.slip, self.gap = 0.0, None
        wide = self.strip.panels["glue-roof"].bounds[0] + unary_union(list(self.strip.panels.values())).bounds[2]
        self.ink, self.road, self.words = printed_on(folder / "levels/strip-artwork.svg", 0, self._lies())
        self.back_ink, self.back_road, _ = printed_on(folder / "levels/strip-back-artwork.svg", wide, None)

    def _lies(self):
        """The front strip of step 8, where its words stand."""
        x0, y0, x1, y1 = self.strip.panels["step-8"].bounds
        return rect(x0 + 8, y0 + FRONT_OF_SACHET, x0 + 46, y1)

    def _holds(self, n):
        return any(f"{side}-hold-{n}" in self.strip.panels for side in ("left", "right"))


def hang(built, last=1, stiff=0.0, ribbons=True):
    """The shape a hanging strip takes: the least energy of weights and folds, with the ribbons as strings.

    Each flat piece is one stiff link. `stiff` is the turning force of one fold in N mm for one radian; the folds want to
    go back to the closed, folded state. Returns how far each step falls, and the whole height below the roof card.
    """
    links = [("hanger", built.hanger, 0.0)]
    for n in range(STEPS, last - 1, -1):
        links.append((f"step-{n}", built.long[n], built.step_g[n] * 9.81e-3))
        if n > 1:
            links.append((f"bend-{n - 1}", built.spine[n - 1], 0.0))
    long = np.array([v[1] for v in links])
    weight = np.array([v[2] for v in links])
    below = np.cumsum(weight[::-1])[::-1] - weight / 2
    turn = np.array([-90.0] * 2 + [90.0, 90.0, -90.0, -90.0] * STEPS)[:len(links)]
    rest = np.radians(turn)
    names = {name: i for i, (name, *_) in enumerate(links)}
    ties = []                                                  # (node, node, length): the ribbon is tight at most
    if ribbons:
        node = lambda n: names[f"step-{n + 1}"] + 1            # the lower end of step n + 1, where the ribbon is glued
        for (side, n), (a, b) in built.legs.items():
            if n + 1 < last or n not in built.held or f"step-{n + 1}" not in names:
                continue
            above = 0 if n == STEPS - 1 else node(n + 2) + 1 if n + 2 < STEPS else 1
            if n + 2 < STEPS and n + 2 not in built.held:
                continue
            extra = CARD if (side, n) in (("left", 0), ("right", 7), ("left", 6), ("left", STEPS - 1)) else 0
            shift = LONG if n == STEPS - 1 else 0
            ties.append((above, node(n), a + b + extra, shift))

    def nodes(h):
        return np.vstack([[0, 0], np.cumsum(long[:, None] * np.stack([np.cos(h), np.sin(h)], 1), 0)])

    def energy(h):
        at = nodes(h)
        pull = sum(max(hypot(*(at[j] - at[i] + (shift, 0))) - most, 0) ** 2 for i, j, most, shift in ties)
        return below @ (long * np.sin(h)) + STRING / 2 * pull + stiff / 2 * np.sum((np.diff(h, prepend=0) - rest) ** 2)

    def slope(h):
        at, push = nodes(h), np.zeros((len(h) + 1, 2))
        for i, j, most, shift in ties:
            d = at[j] - at[i] + (shift, 0)
            far = hypot(*d)
            if far > most:
                push[j] += STRING * (far - most) * d / far
                push[i] -= STRING * (far - most) * d / far
        push = np.cumsum(push[::-1], 0)[::-1][1:]
        bend = stiff * (np.diff(h, prepend=0) - rest)
        out = long * (below * np.cos(h) - np.sin(h) * push[:, 0] + np.cos(h) * push[:, 1]) + bend
        out[:-1] -= bend[1:]
        return out

    # start from the shape the ribbons are cut for, a little pushed, and let it fall
    h = np.cumsum(rest) + np.radians([(8 if t < -3 else -8) if n.startswith("step") else 2 for (n, *_), t in zip(links, np.cumsum(rest))])
    now = energy(h)
    for _ in range(3000):
        down = slope(h)
        if np.linalg.norm(down) < 1e-6:
            break
        jac = np.array([(slope(h + 1e-6 * e) - slope(h - 1e-6 * e)) / 2e-6 for e in np.eye(len(h))])
        values, vectors = np.linalg.eigh((jac + jac.T) / 2)
        move = -vectors @ ((vectors.T @ down) / np.maximum(np.abs(values), 1e-3))
        size = min(1, 0.3 / np.abs(move).max())
        while size > 1e-9 and energy(h + size * move) > now + 1e-4 * size * (move @ down):
            size /= 2
        if size <= 1e-9:
            break
        h, now = h + size * move, energy(h + size * move)
    falls = {n: float(-long[names[f"step-{n}"]] * sin(h[names[f"step-{n}"]])) for n in range(STEPS, last - 1, -1)}
    return falls, -float(np.sum(long * np.sin(h)))


def bar(p, q, thick, trim=0.0):
    long = hypot(q[0] - p[0], q[1] - p[1])
    ux, uz = (q[0] - p[0]) / long, (q[1] - p[1]) / long
    p, q = (p[0] + ux * trim, p[1] + uz * trim), (q[0] - ux * trim, q[1] - uz * trim)
    return LineString([p, q]).buffer(thick / 2, cap_style="flat")


def profile(at, thick):
    """The pressed sachet on its step, seen from the front: flat seals, closing ends, a level middle."""
    (x0, z0), (x1, z1) = sorted(at)
    long = hypot(x1 - x0, z1 - z0)
    ux, uz = (x1 - x0) / long, (z1 - z0) / long
    ramp, side = CLOSE * THICK, (long - SACHET_L) / 2
    top = [(side, FILM), (side + SEAL, FILM), (side + SEAL + ramp, thick + FILM), (long - side - SEAL - ramp, thick + FILM),
           (long - side - SEAL, FILM), (long - side, FILM)]
    points = [(side, 0), *top, (long - side, 0)]
    return Polygon([(x0 + ux * a - uz * (b + CARD / 2), z0 + uz * a + ux * (b + CARD / 2)) for a, b in points])


def section(built, lift, last=1):
    """The folded box cut from left to right: {name: outline}. It is folded from the dielines, so a wrong blank shows here."""
    out, walls = {}, {}
    for pack, panels in built.stage.fold(pose(lift, last)):
        who, gone = pack["id"], pack.get("hide", [])
        for name, spot in panels.items():
            if name in gone:
                continue
            x0, y0, x1, y1 = spot.area.bounds
            if who in ("lid", "body"):
                walls[name] = [spot.at(x, y) for x, y in spot.area.exterior.coords]
            else:
                a, b = spot.at(x0, y0), spot.at(x1, y0)
                out[name] = ((a[0], a[2]), (b[0], b[2]))
    parts = {n: bar(p, q, CARD, 2.0 if n[-2:] in ("-a", "-b") else 0.4) for n, (p, q) in out.items()}
    for n in range(last, STEPS + 1):
        parts[f"sachet-{n}"] = profile(out[f"step-{n}"], built.thick)
    for who, inward in (("lid", (1, -1)), ("body", (1, -1))):
        for side, way in zip(("left", "right"), inward):
            wall = walls[f"{who}-{side}"]
            x, low, high = wall[0][0] + way * (built.squeeze if who == "body" else 0), min(p[2] for p in wall), max(p[2] for p in wall)
            parts[f"{who}-{side}"] = rect(min(x, x + way * BOARD), low, max(x, x + way * BOARD), high)
            parts[f"{who}-{side}-flap"] = rect(min(x + way * BOARD, x + way * 2 * BOARD), low + 1, max(x + way * BOARD, x + way * 2 * BOARD), high - 1)
    top = walls["top"][0][2]
    parts["lid-top"] = rect(0, top - BOARD, WIDE, top)
    parts["body-floor"] = rect(SIDE, 0, SIDE + BODY_W, BOARD)
    return parts, walls, out


def friends(one, two):
    """Pairs that are one piece, glued, or lie on each other on purpose."""
    pair = {one, two}
    strip = lambda n: n.startswith(("step-", "bend-")) or n in ("hanger", "glue-roof", "glue-join")
    if strip(one) and strip(two):                            # joined by a fold: only neighbours on the strip
        order = ["glue-roof", "hanger"] + [w for n in range(STEPS, 0, -1) for w in (f"step-{n}", f"bend-{n - 1}")]
        return "glue-join" in pair or abs(order.index(one) - order.index(two)) == 1
    ribbon_ = lambda n: n.startswith(("left-", "right-", "glue-ribbon"))
    if ribbon_(one) and ribbon_(two):
        return one.split("-")[0] == two.split("-")[0] or "glue-ribbon-top" in pair or "glue-ribbon-end" in pair
    for a, b in ((one, two), (two, one)):
        if a.startswith("sachet") and (b == "step" + a[6:] or (a, b) == ("sachet-1", "glue-ribbon-end")):
            return True
        if ribbon_(a) and strip(b):
            n = a.split("-")
            if n[-1] in "ab" and n[-1]:                      # the upper leg lies under the step above, its lower end on the step below
                k = int(n[1])
                near = {f"step-{k + 2}", f"bend-{k + 2}", f"step-{k + 1}", f"bend-{k}"} | {"glue-roof" if k == STEPS - 1 else "", "glue-join" if k == 6 else ""}
                return b in near and (n[-1] == "a") == (b in (f"step-{k + 2}", f"bend-{k + 2}", "glue-roof", "glue-join"))
            return b in {"bend" + a[a.rindex("-"):], "hanger" if a == "right-hold-15" else "", "step-1" if a == "glue-ribbon-end" else "",
                         "glue-roof" if a == "glue-ribbon-top" else ""}
        if a.endswith("-flap") and not (strip(b) or ribbon_(b) or b.startswith("sachet")):
            return True
        # the ribbons run at the middle of the box and the corner flaps end 14 mm from its corners
        if a.endswith("-flap") and ribbon_(b):
            return True
        if a in ("lid-top", "body-floor") and b.startswith(a.split("-")[0]):
            return True
        if (a, b) == ("lid-top", "body-right"):              # the right wall carries the closed lid
            return True
    return False


def clash(parts):
    names = list(parts)
    for i, one in enumerate(names):
        for two in names[i + 1:]:
            if parts[one].distance(parts[two]) == 0 and not friends(one, two):
                area = parts[one].intersection(parts[two]).area
                if area > 0.05:
                    yield one, two, area


def check_movement(built, last=1, fine=2.5):
    """Lower and raise the lid. Nothing may cut into anything else at any height."""
    top, least = lift_out(built, last), 99.0
    for k in range(int(top / fine) + 2):
        lift = min(k * fine, top)
        parts, *_ = section(built, lift, last)
        found = list(clash(parts))
        need(not found, f"lid {lift:.1f} mm up, {STEPS + 1 - last} steps: " + ", ".join(f"{a} cuts {b}" for a, b, _ in found[:3]))
        inside = [p for n, p in parts.items() if n.startswith(("step", "bend", "sachet")) and p.bounds[1] < parts["body-right"].bounds[3]]
        for wall in ("body-left-flap", "body-right-flap"):
            least = min([least, *(p.distance(parts[wall]) for p in inside)])
    need(least >= SLIDE, f"{STEPS + 1 - last} steps pass the corner flaps at {least:.2f} mm")
    return top, least


def lift_out(built, last=1):
    """How far the lid goes up until the lowest step passes the rim, sloped as it is, by CLEAR."""
    steps = STEPS + 1 - last
    closed = (last - 1) * PITCH - (SPINE if last > 1 else 0)     # what is torn off leaves room before anything moves
    lift = max(closed, 0) + steps * DROP
    _, walls, out = section(built, lift, last)
    rim = lambda x: np.interp(x, *zip(*sorted((p[0], p[2]) for p in walls["body-front"] if p[2] > 1)))
    lows = [p for n, ends in out.items() for p in ends if not n.startswith("glue")]
    return lift + max(max(rim(x) - (z - CARD / 2) for x, z in lows) + CLEAR, 0)


def check_reach(built):
    lift = lift_out(built)
    lift += getattr(built, "table", 0.0)
    need(HIGH + lift <= REACH, f"the top of the lid must go up to {HIGH + lift:.0f} mm; an arm at a table reaches {REACH:.0f}")
    return HIGH + lift


def check_even(built, last=1):
    """The ribbons alone must hold every step at the same slope, with soft folds and with stiff ones."""
    for stiff in (0.0, SOFT_TO_STIFF[1]):
        falls, _ = hang(built, last, stiff)
        worst = max(falls.values(), key=lambda v: abs(v - DROP))
        need(abs(worst - DROP) < 0.25, f"{STEPS + 1 - last} steps left: one step falls {worst:.1f} mm, the others {DROP:g}")
    return falls


def check_tears(built):
    """Under every bend and under every glued place of a ribbon there is a row of small cuts, so one step comes off clean."""
    rows = built.strip.tears.buffer(0.05)
    seam = lambda a, b: built.strip.panels[a].intersection(built.strip.panels[b])
    pairs = [(f"bend-{n}", f"step-{n}") for n in range(1, STEPS) if n != 8] + [("bend-8", "glue-join"), ("hanger", f"step-{STEPS}")]
    for side, n in built.legs:
        if n < STEPS - 2:
            pairs.append((f"{side}-hold-{n + 2}", f"{side}-{n}-a"))
    for a, b in pairs:
        need(rows.contains(seam(a, b)), f"no row of small cuts between {a} and {b}: that step does not come off")
    return len(pairs)


def check_lid(built):
    """The lid over the body: play on every side, overlap everywhere, no flap below the edge, and what carries it."""
    _, walls, out = section(built, 0)
    span = lambda name, k: (min(p[k] for p in walls[name]), max(p[k] for p in walls[name]))
    side = [span("body-left", 0)[0] + built.squeeze - (span("lid-left", 0)[1] + 2 * BOARD), span("lid-right", 0)[0] - 2 * BOARD - span("body-right", 0)[1]]
    deep = [span("body-front", 1)[0] - (span("lid-front", 1)[1] + BOARD), span("lid-back", 1)[0] - BOARD - span("body-back", 1)[1]]
    play = min(side + deep)
    need(play >= PLAY - 0.02, f"only {play:.2f} mm of play between lid and body")
    over = []
    for wall in ("front", "back"):
        edges = {}
        for who, pick in (("lid", min), ("body", max)):
            xs = sorted({round(p[0], 2) for p in walls[f"{who}-{wall}"]})
            edges[who] = ([xs[0], xs[-1]], [pick(p[2] for p in walls[f"{who}-{wall}"] if abs(p[0] - x) < 0.1) for x in (xs[0], xs[-1])])
        for x in np.linspace(SIDE + 1, WIDE - SIDE - 1, 60):
            over.append((float(np.interp(x, *edges["body"])) - float(np.interp(x, *edges["lid"])) - built.short_lid) * cos(atan2(FALL, WIDE)))
    for name in ("left", "right"):
        over.append(span(f"body-{name}", 2)[1] - span(f"lid-{name}", 2)[0] - built.short_lid)
    need(min(over) >= 20, f"the lid reaches only {min(over):.1f} mm over the body")
    flaps = []
    for name, points in walls.items():
        if name.startswith("glue-"):
            _, who, wall, s = name.split("-")
            edge = span(f"{who}-{'left' if s == 'l' else 'right'}", 2)
            hidden = min(p[2] for p in points) - edge[0] if who == "lid" else edge[1] - max(p[2] for p in points)
            flaps.append(hidden - built.long_flap)
            need(flaps[-1] >= 1, f"the corner flap {name} ends {flaps[-1]:.1f} mm behind the cut edge")
    roof = out["glue-roof"][0][1]
    head = roof - CARD / 2 - max(max(z for _, z in ends) for n, ends in out.items() if n.startswith("step")) - CARD / 2 - built.thick - FILM
    need(head >= 2, f"only {head:.1f} mm free above the closed stack")
    rest = span("top", 2)[0] - BOARD - span("body-right", 2)[1]
    need(abs(rest) < 0.1, f"the closed lid hangs {rest:.1f} mm above the wall that must carry it")
    # carried on one side only, the lid may lean until its left wall touches the body
    lean = 2 * PLAY / (HIGH - span("lid-left", 2)[0]) * BODY_W
    need(head > lean, f"the lid may lean {lean:.1f} mm and would press on the sachets, {head:.1f} mm below it")
    return {"play": play, "overlap": min(over), "head": head, "lean": lean, "flaps": min(flaps)}


def check_depth(built):
    """Front and back: the strip and the wide flat ends of the sachets stay clear of the body."""
    spots = {}
    for pack, panels in built.stage.fold(pose(0)):
        spots.update({n: [q[1] for q in (p.at(x, y) for x, y in p.area.exterior.coords)] for n, p in panels.items()})
    front, back = max(spots["body-front"]) + BOARD, min(spots["body-back"]) - BOARD
    steps = [y for n, ys in spots.items() if n.startswith(("step", "bend", "hanger")) for y in ys]
    card = min(min(steps) - built.deeper - front, back - max(steps))
    middle = max(steps) - REAR - SACHET_D / 2
    film = min(middle - FLAT_D / 2 - front, back - middle - FLAT_D / 2)
    need(card >= SLIDE, f"the strip passes the front or back wall at {card:.1f} mm")
    need(film >= SLIDE, f"the flat ends of a sachet pass the front or back wall at {film:.1f} mm")
    return {"card": card, "film": film}


def check_glue(built):
    """No ink on either face of a glued place on the strip, no ink under a sachet's glue, and room enough for each ribbon."""
    plan, spots = pose(lift_out(built)), {}
    for pack, panels in built.stage.fold(plan):
        spots.update({f"{pack['id']}:{n}": p for n, p in panels.items()})
    least = 1e9
    for flap, wall in plan["glued"]:
        if flap.startswith(("lid", "body")):
            continue
        hold, one, two = "-hold-" in flap, spots[flap], spots[wall]
        corners = [two.flat(one.at(x, y)) for x, y in one.area.exterior.coords]
        land = Polygon([p[:2] for p in corners]).intersection(two.area)
        inset = 1.6 if hold else 4
        if not wall.startswith("lid"):                          # the lid is bare board inside
            wet = land.buffer(-inset).intersection(built.ink if corners[0][2] > 0 else built.back_ink).area
            need(wet < .1, f"{flap} is glued onto {wet:.0f} mm2 of ink")
        own = built.ink if one.flat(two.at(*two.area.centroid.coords[0]))[2] > 0 else built.back_ink
        wet = one.area.buffer(-inset).intersection(own).area
        need(wet < .1, f"{flap} has {wet:.0f} mm2 of ink on its glued side")
        if hold:
            least = min(least, land.buffer(-built.skimp).area)
    need(least >= 100, f"a ribbon is held by only {least:.0f} mm2 of glue")
    for n in range(1, STEPS + 1):                               # a sachet lies on the front of an even step, on the back of an odd one
        x0, y0, x1, _ = built.strip.panels[f"step-{n}"].bounds
        wet = sachet_glue(x0, y0, x1).buffer(-1).intersection(built.back_ink if n % 2 else built.ink).area
        need(wet < .1, f"the sachet of step {n} is glued onto {wet:.0f} mm2 of ink")
    return least


def check_road(built):
    """One white road from step 1 to the lid: it meets itself at every fold, on both sides of the card, and narrows as it climbs."""
    spots = {}
    for _, panels in built.stage.fold(pose(OPEN)):
        spots.update(panels)
    worst, wide = 0.0, []

    def edges(name, x, back):
        """Where the road crosses a fold: its two edges, measured in the folded box from front to back."""
        area = spots[name].area
        road = (built.back_road if back else built.road).intersection(LineString([(x, area.bounds[1] - 1), (x, area.bounds[3] + 1)])).intersection(area)
        if built.gap and name == built.gap:
            road = Polygon()
        need(road.geom_type == "LineString" and road.length > 1, f"the road does not reach the fold of {name} on the {'back' if back else 'front'}")
        return sorted(spots[name].at(x, y)[1] - (built.slip if back else 0) for _, y in road.coords)

    for n in range(1, STEPS):
        bend, above, below = (spots[k].area.bounds for k in (f"bend-{n}", f"step-{n + 1}", f"step-{n}"))
        for one, x, two, z in ((f"step-{n + 1}", above[2] - .05, f"bend-{n}", bend[0] + .05), (f"bend-{n}", bend[2] - .05, f"step-{n}", below[0] + .05)):
            found = [edges(name, at, back) for name, at in ((one, x), (two, z)) for back in (False, True)]
            jump = max(max(f[k] for f in found) - min(f[k] for f in found) for k in (0, 1))
            need(jump <= MEETS, f"the road jumps {jump:.2f} mm between {one} and {two}")
            worst = max(worst, jump)
        wide.append(found[0][1] - found[0][0])
    need(all(a > b for a, b in zip(wide, wide[1:])), "the road does not get narrower with every bend")
    verge = 99.0
    for name, spot_ in spots.items():
        if not name.startswith(("step-", "bend-")):
            continue
        for road in (built.road, built.back_road):
            here = max(parts(road.intersection(spot_.area)), key=lambda q: q.area)
            x0, y0, x1, y1 = spot_.area.bounds
            need(here.bounds[2] - here.bounds[0] > x1 - x0 - .1, f"the road breaks off on {name}")
            front = LineString([(x0, y0 + spot_.area.intersection(rect(x0, y0, x0 + .01, y1)).bounds[3] - y0), (x1, y1)])
            verge = min(verge, here.distance(front))
    need(verge >= 1.2, f"only {verge:.1f} mm of green is left between the road and the front edge")
    return {"folds": 2 * (STEPS - 1), "jump": worst, "low": wide[0], "high": wide[-1], "verge": verge}


def check_words(built):
    """The words on step 8 stand on bare white, clear of the hills."""
    air = built.words.distance(built.ink)
    need(built.words.area > 5 and air >= .6, f"the words on step 8 stand {air:.1f} mm from the hills")
    return air


def check_sheet(built):
    """How many of each go on one sheet of 720 x 1020 with 3.2 mm of bleed round each and 12 mm for the grippers."""
    out = {}
    for name, box in (("box", built.box), ("strip", built.strip)):
        a, b, c, d = box.blank.bounds
        w, h = c - a + 6.4 + built.bigger, d - b + 6.4
        out[name] = max(int((SHEET[1] - 12) // w) * int((SHEET[0] - 12) // h), int((SHEET[0] - 12) // w) * int((SHEET[1] - 12) // h))
        need(out[name] >= 1, f"the {name} file, {w:.0f} x {h:.0f} mm, is larger than the sheet")
    return out


SOFT_TO_STIFF = (1.0, 12.0)                                    # one whole fold, N mm for one radian: 0.02 to 0.2 for each mm


def try_out(folder):
    """Every check on the real files, then every check again with one fault planted, to prove that it can fail."""
    built = Built(folder)
    said = {"lid": check_lid(built), "depth": check_depth(built), "reach": check_reach(built), "tears": check_tears(built),
            "glue": check_glue(built), "road": check_road(built), "words": check_words(built), "sheet": check_sheet(built)}
    said["movement"] = {last: check_movement(built, last, 2.5 if last in (1, 8) else 15) for last in range(1, STEPS + 1)}
    said["even"] = {STEPS + 1 - last: check_even(built, last) for last in range(1, STEPS + 1)}
    said["free"] = {k: hang(built, 1, k, ribbons=False) for k in (0.01, *SOFT_TO_STIFF)}

    def fault(what, change, check):
        broken = Built(folder)
        change(broken)
        try:
            check(broken)
        except DoesNotWork as word:
            return f"{what}: found, \"{word}\""
        raise DoesNotWork(f"the check passes although {what}")

    def across(b):
        x = b.strip.panels["step-9"].centroid.x
        return rect(x - 2.5, 0, x + 2.5, 500)

    def both(b, change): b.road, b.back_road = change(b.road), change(b.back_road)
    def longer(b): b.legs[("right", 5)] = (b.legs[("right", 5)][0], b.legs[("right", 5)][1] + 3)
    def loose(b): b.held.discard(0)
    def blunt(b): b.strip.tears = b.strip.tears.difference(b.strip.panels["step-3"].buffer(1))
    said["faults"] = [
        fault("the sachets are 1 mm thicker", lambda b: setattr(b, "thick", THICK + 1), check_movement),
        fault("the body is 4 mm narrower", lambda b: setattr(b, "squeeze", 2.0), check_movement),
        fault("one ribbon piece is 3 mm longer", longer, check_even),
        fault("the end of step 1 is not glued to its ribbon", loose, check_even),
        fault("one bend has no row of small cuts", blunt, check_tears),
        fault("the lid is 5 mm shorter", lambda b: setattr(b, "short_lid", 5.0), check_lid),
        fault("the body is 1 mm wider", lambda b: setattr(b, "squeeze", -0.5), check_lid),
        fault("the sachets are 3 mm thicker", lambda b: setattr(b, "thick", THICK + 3), check_lid),
        fault("the strip is 0.4 mm deeper than its room", lambda b: setattr(b, "deeper", GAP - SLIDE + .4), check_depth),
        fault("the body is 0.6 mm narrower", lambda b: setattr(b, "squeeze", .3), check_movement),
        fault("the corner flaps are 3 mm longer", lambda b: setattr(b, "long_flap", 3.0), check_lid),
        fault("the ribbons are glued 1 mm short on every side", lambda b: setattr(b, "skimp", 1.0), check_glue),
        fault("the files are 300 mm longer", lambda b: setattr(b, "bigger", 300.0), check_sheet),
        fault("the front is printed all over", lambda b: setattr(b, "ink", b.strip.blank), check_glue),
        fault("the back is printed all over", lambda b: setattr(b, "back_ink", b.strip.blank), check_glue),
        fault("the back is printed 0.5 mm out of place", lambda b: setattr(b, "slip", .5), check_road),
        fault("the road stops at bend 5", lambda b: setattr(b, "gap", "bend-5"), check_road),
        fault("a hill 5 mm wide lies across the road in the middle of step 9",
              lambda b: setattr(b, "road", b.road.difference(across(b).intersection(b.strip.panels["step-9"]))), check_road),
        fault("the road is 1 mm wider on every side", lambda b: both(b, lambda road: road.buffer(1)), check_road),
        fault("the road is 1 mm wider at bend 10 only", lambda b: both(b, lambda road: road.union(road.intersection(b.strip.panels["bend-10"].buffer(3)).buffer(.5))), check_road),
        fault("the hills reach 2 mm further on step 8", lambda b: setattr(b, "ink", b.ink.buffer(2)), check_words),
        fault("the lid is lifted from a table 10 mm higher", lambda b: setattr(b, "table", 10.0), check_reach)]
    return said


# ---- the picture: hills on the skin of the lid ---------------------------------------------------------------------------
# Two ways to name a place: on the walls (u, z), u running round the box from the front left corner and z up from the
# table; on the top (x, HIGH + y), as if it were folded up above the front. So the front and the top are one plane.

CELL = 0.4
NW, ND, NB = round(WIDE / CELL), round(DEEP / CELL), ceil((HIGH - 44) / CELL)
ROUND_L = 2 * (WIDE + DEEP)
ROWS, ROW = 2.7, 0.8                                          # tea rows: distance and width, as on the brand's first box
SPILL = 3.6                                                   # the picture is drawn this far past an edge


class Skin:
    """The walls and the top of the closed lid as one folded sheet of cells, so distances run over the edges."""

    def __init__(self):
        nx = 2 * (NW + ND)
        band = np.arange(NB * nx).reshape(NB, nx)
        top = NB * nx + np.arange(ND * NW).reshape(ND, NW)
        size = band.size + top.size
        up, down, east, west = (np.arange(size) for _ in range(4))
        west[band], east[band] = np.roll(band, 1, 1), np.roll(band, -1, 1)
        up[band[1:]], down[band[:-1]] = band[:-1], band[1:]
        up[top[:-1]], down[top[1:]] = top[1:], top[:-1]
        west[top[:, 1:]], east[top[:, :-1]] = top[:, :-1], top[:, 1:]
        front, right, back, left = np.split(band[0], [NW, NW + ND, 2 * NW + ND])
        for wall, rim, link in ((front, top[0], down), (right, top[:, -1], east), (back, top[-1, ::-1], up), (left, top[::-1, 0], west)):
            up[wall], link[rim] = rim, wall
        self.links = up, down, east, west
        u, z = (np.arange(nx) + .5) * CELL, HIGH - (np.arange(NB) + .5) * CELL
        x, y = (np.arange(NW) + .5) * CELL, (np.arange(ND) + .5) * CELL
        self.x, self.y = np.empty(size), np.empty(size)
        self.x[band], self.y[band] = u[None], z[:, None]
        self.x[top], self.y[top] = x[None], HIGH + y[:, None]
        # each chart: cells with a border from the next panel, their places, and the part of the picture it speaks for
        pad = 10
        around = np.arange(-pad, nx + pad) % nx
        walls = np.vstack([up[band[0]][around], band[:, around]])[::-1]
        roof = np.pad(top, 1, mode="edge")
        roof[0, 1:-1], roof[-1, 1:-1], roof[1:-1, 0], roof[1:-1, -1] = front, back[::-1], left[::-1], right
        self.charts = [(walls, (np.arange(-pad, nx + pad) + .5) * CELL, HIGH - (np.arange(NB, -1, -1) - .5) * CELL,
                        rect(-SPILL, 48, ROUND_L + SPILL, HIGH)),
                       (roof, (np.arange(-1, NW + 1) + .5) * CELL, HIGH + (np.arange(-1, ND + 1) + .5) * CELL, rect(0, HIGH, WIDE, HIGH + DEEP))]

    def _spread(self, u, fixed, reach):
        up, down, east, west = self.links
        for _ in range(int(reach / CELL * 1.3)):
            a, b = np.minimum(u[east], u[west]), np.minimum(u[up], u[down])
            low, gap = np.minimum(a, b), np.abs(a - b)
            new = np.where(gap >= CELL, low + CELL, (a + b + np.sqrt(np.maximum(2 * CELL ** 2 - gap ** 2, 0))) / 2)
            u = np.where(fixed, u, np.minimum(u, new))
        return u

    def far(self, *shapes, reach=90):
        """Distance along the skin from these shapes."""
        u = np.full(len(self.x), 1e6)
        for shape in shapes:
            for turn in (-ROUND_L, 0, ROUND_L):
                d = shapely_distance(shapely_points(np.where(self.y > HIGH, 1e4 if turn else 0, turn) + self.x, self.y), shape)
                u = np.where((d < 1.5) & (d < u), d, u)
        return self._spread(u, u < 1e5, reach)

    def calm(self, u, times):
        up, down, east, west = self.links
        for _ in range(times):
            u = u + (u[up] + u[down] + u[east] + u[west] - 4 * u) / 8
        return u

    def even(self, m, reach=24):
        """The same outline with true distances inside it, so the rows keep one distance. Negative inside."""
        up, down, east, west = self.links
        near = m / np.maximum(np.hypot(m[east] - m[west], m[up] - m[down]) / (2 * CELL), .15)
        fixed = np.abs(near) < 1.2
        return -self._spread(np.where(fixed, -near, np.where(m > 0, -1.0, 1e6)), fixed | (m > 0), reach)

    def lines(self, u, level):
        found = []
        for index, xs, ys, part in self.charts:
            for line in isolines(u[index], xs, ys, level):
                found += [g for g in parts(line.intersection(part)) if g.geom_type == "LineString" and g.length > 0]
        return found

    def inside(self, u, level):
        """Where a field is below a level."""
        out = []
        for index, xs, ys, part in self.charts:
            z = u[index]
            net = unary_union([part.boundary, *(line.intersection(part) for line in isolines(z, xs, ys, level))])
            for piece in polygonize(net):
                p = piece.representative_point()
                j, i = min(np.searchsorted(xs, p.x), len(xs) - 1), min(np.searchsorted(ys, p.y), len(ys) - 1)
                fx, fy = (p.x - xs[j - 1]) / CELL, (p.y - ys[i - 1]) / CELL
                v = (z[i - 1, j - 1] * (1 - fx) + z[i - 1, j] * fx) * (1 - fy) + (z[i, j - 1] * (1 - fx) + z[i, j] * fx) * fy
                if v < level:
                    out.append(piece.buffer(1e-4))
        return unary_union(out)


def lid_edge(u):
    """The cut edge of the lid along its walls."""
    return np.interp(u % ROUND_L, [0, WIDE, WIDE + DEEP, 2 * WIDE + DEEP, ROUND_L], [lid_low(0), lid_low(WIDE), lid_low(WIDE), lid_low(0), lid_low(0)])


def way(points, widths):
    """A road: a smooth line through the points, its width running smoothly from one to the next."""
    line = curve(points, 24)
    at = np.interp(np.arange(len(line)) / 24, range(len(points)), widths)
    road = unary_union([LineString(pair).buffer((at[n] + at[n + 1]) / 4, quad_segs=12) for n, pair in enumerate(zip(line, line[1:]))])
    return road.buffer(1.5, quad_segs=16).buffer(-1.5, quad_segs=16)          # no sharp corner on the inside of a bend


def tidy(rows, road, land):
    """Rows end round, a step before the road, and leave no crumbs."""
    if rows.is_empty:
        return rows
    verge = road.buffer(.8)
    shape = rows.intersection(land).difference(verge).buffer(-.3).buffer(.3)
    return unary_union([p for p in parts(shape) if p.area > 5])


# calm ground behind the mark: it holds the free space round the mark, a quarter of its height on every side
PLAIN = Polygon([(-1, HIGH - 32.8), (62, HIGH - 32.8), (74.6, HIGH - 32.4), (78, HIGH - 24), (80, HIGH - 14), (80, HIGH + 4), (60, HIGH + 9), (24, HIGH + 8), (-1, HIGH + 3)])
FACE = unary_union([PLAIN.buffer(1), rect(-1.2, 40, WIDE + 1.2, HIGH + 1.2)])      # no row comes round a corner to end as a stub on the front
#             the crest of a hill, how far it reaches, its ground, its rows, how many
LID_HILLS = [([PLAIN], 9, "pine", "leaf", 4),
             ([[(110, 117), (128, 115), (148, 116), (161, 118)], [(97, HIGH + 12), (95, HIGH + 30), (98, HIGH + 52)]], 11, "leaf", "bud", 4),
             ([[(24, HIGH + 38), (42, HIGH + 47), (62, HIGH + 50), (76, HIGH + 45)]], 13, "bud", "leaf", 4),
             ([[(334, 78), (318, 84), (300, 98), (284, 108)]], 12, "leaf", "bud", 4),
             ([[(330, 60), (306, 62), (276, 60)]], 7, "bud", "leaf", 2),
             ([[(262, 78), (246, 90), (228, 100), (210, 106)]], 11, "leaf", "bud", 4),
             ([[(238, 119), (258, 116), (268, 112)], [(6, HIGH + 66), (22, HIGH + 68)]], 8, "pine", "leaf", 3),
             ([[(178, 117), (196, 116)], [(80, HIGH + 68), (92, HIGH + 66)]], 8, "pine", "leaf", 3)]
# the road, drawn on the plane of the top with the left wall folded up beside it
LID_ROAD = [(-76, 11.5), (-66, 12.5), (-56, 20.5), (-47, 25), (-40, 18), (-31, 16), (-22, 26), (-13, 35), (-3, 35), (7, 26), (18, 24), (29, 33), (41, 39),
            (53, 33), (63, 25), (74, 28), (83, 36), (91, 38)]


def lid_picture():
    skin = Skin()
    reach = [skin.calm(skin.far(*(c if isinstance(c, Polygon) else LineString(curve(c)) for c in crest)), 45) - r for crest, r, *_ in LID_HILLS]
    folded = way(LID_ROAD, np.linspace(4.6, 1.5, len(LID_ROAD)))
    on_left = affinity.affine_transform(folded.intersection(rect(-90, -9, .001, DEEP + 9)), [0, -1, 1, 0, ROUND_L, HIGH])
    road = unary_union([on_left, affinity.translate(on_left, -ROUND_L), affinity.translate(folded.intersection(rect(-.001, 0, WIDE, DEEP)), 0, HIGH)])
    whole = unary_union([part for *_, part in skin.charts])
    drawn = [(whole, "pine")]
    for i, (crest, _, land, ink, count) in enumerate(LID_HILLS):
        others = softmin([r for j, r in enumerate(reach) if j != i], 2)
        hill = skin.calm((reach[i] - others) / 2, 500)
        field = skin.calm(skin.even(hill), 240)
        area = skin.inside(hill, .05)
        rows = [line for k in range(count) for line in skin.lines(field, -(k + .62) * ROWS)]
        if i == 0:
            rows = [p for line in rows for p in parts(line.difference(FACE))]
        rows = unary_union([line.buffer(ROW / 2, quad_segs=6) for line in rows if line.length > (70 if line.is_ring else 5)])     # no small rings
        if land != "pine":
            drawn.append((area, land))
        drawn.append((tidy(rows, road, area), ink))
    return [*drawn, (road.intersection(whole), "paper")]


# ---- the picture: hills at the foot of the body, seen from the side ---------------------------------------------------------

ROUND_B = 2 * (BODY_W + BODY_D)                               # u runs round the body from its own front left corner
#        the far hill, the middle one and the near one, as (u, height); high on the left, where the lid comes down lowest
FAR = [(0, 60), (17, 51), (35, 38), (54, 28), (75, 22), (96, 20.5), (115, 24.5), (135, 27), (151, 23), (166, 20), (185, 20.5), (205, 25), (225, 35), (244, 49),
       (261, 61), (280, 66), (300, 64), (316, 65)]
MIDDLE = [(0, 43), (15, 37), (30, 29), (45, 20), (61, 14.5), (80, 15.5), (97, 14), (111, 13), (126, 17), (145, 18.5), (164, 12.5), (180, 11), (200, 15), (220, 20),
          (241, 30), (261, 43), (276, 49), (295, 44), (313, 47)]
NEAR = [(0, 20), (16, 22), (33, 16), (50, 8), (70, 5), (85, 8), (97, 10), (111, 9), (131, 6), (150, 9), (165, 8), (181, 5), (201, 6), (221, 11), (241, 18),
        (261, 22), (280, 27), (300, 22), (317, 18)]
FOOT_ROAD = [(68, -7), (57, -1), (40, 5), (28, 11), (27, 17), (36, 23), (30, 30), (16, 33), (9, 39), (14, 43.5), (6, 47), (-3.5, 47), (-9, 51.5), (-9.4, 59), (-9.2, 67)]
FOOT_WIDE = [20, 16.5, 13, 10.5, 9, 7.6, 6.8, 6.2, 5.8, 5.5, 5.2, 5, 4.8, 4.7, 4.6]


def hillside(points):
    """The ground under a hill line that closes round the box."""
    around = [(u - ROUND_B, z) for u, z in points[-3:]] + points + [(u + ROUND_B, z) for u, z in points[:4]]
    line = curve(around, 12)
    return Polygon([(line[0][0], -40), *line, (line[-1][0], -40)])


def terraces(land, count, first=.95):
    """Rows beside the upper edge of a hill, all at one distance from the next."""
    rows = []
    for k in range(count):
        inner = land.buffer(-(k + first) * ROWS - 5).buffer(5, quad_segs=24)       # crests stay round
        rows.append(inner.boundary.buffer(ROW / 2, quad_segs=6))
    low, _, high, _ = land.bounds
    return unary_union(rows).intersection(rect(low + 30, -20, high - 30, 150))


def body_edge(u, add=0.0):
    """The upper edge of the body along its walls."""
    turn = [0, BODY_W, BODY_W + BODY_D, 2 * BODY_W + BODY_D, ROUND_B]
    return np.interp(u % ROUND_B, turn, [body_top(SIDE), body_top(WIDE - SIDE), body_top(WIDE - SIDE), body_top(SIDE), body_top(SIDE)]) + add


def body_picture():
    page = rect(-SPILL - 1, -SPILL, ROUND_B + SPILL + 1, HIGH + SPILL)
    turn = lambda shape: unary_union([affinity.translate(shape, k * ROUND_B) for k in (-1, 0, 1)])
    road = turn(way(FOOT_ROAD, FOOT_WIDE))
    us = np.arange(-6, ROUND_B + 6, 1.0)
    strip = Polygon([*((u, float(body_edge(u, SPILL))) for u in us), *((u, float(body_edge(u, -OVER + 1.4))) for u in us[::-1])])
    far, middle, near = (hillside(line) for line in (FAR, MIDDLE, NEAR))
    rim = Polygon([(-60, -60), *((u, float(body_edge(u))) for u in np.arange(-60, ROUND_B + 60, 1.0)), (ROUND_B + 60, -60)])
    above = rect(-60, 2, ROUND_B + 60, 200)                    # only the near hill and the road reach the fold of the base
    drawn = [(far.intersection(above), "bud"), (middle.intersection(above), "leaf"), (tidy(terraces(middle, 9), road, middle.difference(near)), "bud"), (near, "pine"),
             (tidy(terraces(near, 9), road, near), "leaf"), (road.intersection(far.buffer(.02)), "paper"),
             (strip, "leaf"), (terraces(rim, 8, 1.0).intersection(strip), "bud")]
    return [(shape.intersection(page), ink) for shape, ink in drawn]


# ---- from the skin to the flat sheet -----------------------------------------------------------------------------------------


def wall_maps(blank, who):
    """For each panel: how a place on the skin (u, z) goes to the sheet, and the piece of skin the panel shows."""
    lid = who == "lid"
    mid = blank.panels["top" if lid else "base"].bounds
    wide, deep, up = (WIDE, DEEP, HIGH) if lid else (BODY_W, BODY_D, 0.0)
    x0, y0, x1, y1 = mid
    maps = {}
    # (a, b, d, e, dx, dy): X = a u + b z + dx, Y = d u + e z + dy
    if lid:
        maps["lid-front"] = [1, 0, 0, -1, x0, y1 + up]
        maps["lid-right"] = [0, -1, -1, 0, x1 + up, y1 + wide]
        maps["lid-back"] = [-1, 0, 0, 1, x1 + wide + deep, y0 - up]
        maps["lid-left"] = [0, 1, 1, 0, x0 - up, y0 - 2 * wide - deep]
        maps["top"] = [1, 0, 0, -1, x0, y1 + up]
    else:
        maps["body-front"] = [1, 0, 0, -1, x0, y0]
        maps["body-right"] = [0, 1, 1, 0, x1, y0 - wide]
        maps["body-back"] = [-1, 0, 0, 1, x1 + wide + deep, y1]
        maps["body-left"] = [0, -1, -1, 0, x0, y1 + 2 * wide + deep]
    turns, start = [wide, deep, wide, deep], 0.0
    shows = {}
    for name, long in zip(("front", "right", "back", "left"), turns):
        a, b, far = start, start + long, 60.0 if lid else -SPILL
        edge = up if lid else HIGH + SPILL
        if lid:                                              # cut at 45 degrees beside the fold, so neighbours do not meet
            shows[f"lid-{name}"] = Polygon([(a, edge), (b, edge), (b + SPILL, edge - SPILL), (b + SPILL, 48), (a - SPILL, 48), (a - SPILL, edge - SPILL)])
        else:
            shows[f"body-{name}"] = Polygon([(a, -.4), (b, -.4), (b, 0), (b + SPILL, SPILL), (b + SPILL, edge), (a - SPILL, edge), (a - SPILL, SPILL), (a, 0)])
        start += long
    if lid:
        shows["top"] = rect(0, HIGH, WIDE, HIGH + DEEP)
    return maps, shows


def on_sheet(drawn, maps, shows):
    out = []
    for shape, ink in drawn:
        pieces = []
        for name, move in maps.items():
            seen = shape.intersection(shows[name])
            if not seen.is_empty:
                pieces.append(affinity.affine_transform(seen, move))
        out.append((unary_union(pieces), ink))
    return out


def spot(blank, maps, panel, u, z):
    """A place on the skin as x, y from the top left corner of a panel, as the layout wants it."""
    a, b, d, e, dx, dy = maps[panel]
    left, high = blank.panels[panel].bounds[:2]
    return {"panel": panel, "x": round(a * u + b * z + dx - left, 2), "y": round(d * u + e * z + dy - high, 2)}


INK = {"pine": "#235142", "leaf": "#54a44c", "bud": "#b6cf4b", "paper": "#ffffff"}


def write_drawing(path, drawn, box, panels):
    """Save a drawing and say where the layout must place it: a drawing is placed by its ink, from its first panel."""
    solid = [(shape.simplify(.006), ink) for shape, ink in drawn if not shape.is_empty]
    low = unary_union([shape for shape, _ in solid]).bounds
    path.write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {low[2] + 5:.2f} {low[3] + 5:.2f}">'
                    + "".join(f'<path d="{compose.path_of(shape)}" fill="{INK[ink]}"/>' for shape, ink in solid) + "</svg>\n", encoding="utf-8")
    left, high = box[panels[0]].bounds[:2]
    return {"panels": panels, "file": f"{path.parent.name}/{path.name}", "x": round(low[0] - left, 3), "y": round(low[1] - high, 3), "width": round(low[2] - low[0], 3)}


# ---- the picture on the strip ------------------------------------------------------------------------------------------------

FRONT_OF_SACHET = REAR + SACHET_D
WHOLE = STEPS * LONG + (STEPS - 1) * SPINE
BARE_FROM = BACK_EDGE - RIBBON_Y - RIBBON / 2 + 1.5           # from the back edge to the bare place under a ribbon, 1.5 mm inside it


def flat_part(u, a, b, soft=14):
    """1 between a and b, 0 far from them, smooth between."""
    t = np.clip(np.minimum(u - a, b - u) / soft + 1, 0, 1)
    return t * t * (3 - 2 * t)


def road_edges(u):
    """The white road: how far its two sides lie from the back edge. It winds, turns at every fold and narrows as it climbs.

    It is widest forward at the folds, where it must be seen, and slips a little behind the sachet between them. On step 8,
    halfway, it widens to a stopping place with the words.
    """
    band = np.vectorize(strip_depth)(u) - FRONT_OF_SACHET
    wide, verge = .4 * band + .2, np.maximum(.17 * band, 1.6)
    turn = 4 * pi * (u + SPINE / 2) / (LONG + SPINE)
    front, back = band - verge - wide / 2, .12 * wide
    swing = (.5 + .5 * np.cos(turn)) ** .9
    middle = back + (front - back) * np.where(np.abs((u + SPINE / 2) % (LONG + SPINE) - (LONG + SPINE) / 2) < (LONG + SPINE) / 4,
                                            swing * (.78 + .22 * np.sin(u / 71)), swing)
    lies = 7 * (LONG + SPINE)
    stop = flat_part(u, lies + 13, lies + 45, 12)              # it opens after the fold, so the road still narrows from fold to fold
    return (FRONT_OF_SACHET + (middle - wide / 2) * (1 - stop) - 1.5 * stop, FRONT_OF_SACHET + (middle + wide / 2) * (1 - stop) + (band - 2.1) * stop)


def sachet_glue(x0, y0, x1):
    """The bare place in the middle of a step where its sachet is stuck on."""
    x, y = (x0 + x1) / 2, y0 + REAR + SACHET_D / 2
    return rect(x - 20, y - 6, x + 20, y + 6)


def bare_places(blanks, back):
    """Where glue goes, so no ink: under the ribbons, the sachets and the joint. As they lie on the front of the sheet."""
    out = []
    for name, panel in {**blanks[0].panels, **blanks[1].panels}.items():
        x0, y0, x1, _ = panel.bounds
        low, high = y0 + BARE_FROM, y0 + BARE_FROM + RIBBON - 3
        number = int(name.split("-")[1]) if name[-1].isdigit() else 0
        if name == "hanger" and not back or name.startswith("bend") and number % 2 != back:
            out.append(rect(x0 + 1, low, x1 - 1, high))
        elif name.startswith("step") and number % 2 == back:
            out.append(sachet_glue(x0, y0, x1))
        if name == "step-1" and back:
            out.append(rect(x1 - FLAP + 1, low, x1 + SPILL, high))
        if name == "step-8" and back:                           # the flap of the upper piece covers this
            out.append(affinity.translate(blanks[0].panels["glue-join"], x0 - blanks[0].panels["glue-join"].bounds[0], y0 - blanks[0].panels["glue-join"].bounds[1])
                       .buffer(-1.5, join_style="mitre"))
    return unary_union(out)


def strip_picture(blanks, back=False):
    """Hills along the strip with the road through them, the same on both sides of the card but for the mark and the glue."""
    top, low = blanks[:2]
    us = np.arange(-HANGER - LONG - 5, WHOLE + 40, .5)
    start = (13 if back else 14) * (LONG + SPINE)              # the step with the mark: 1 on the front, 2 on the back
    end = start + LONG if back else WHOLE + 60
    lift = flat_part(us, start + 4, end - 4, 40)
    middle = 17 + 4 * np.sin(2 * pi * us / 141 + 1.2) * (1 - .7 * lift) + 2 * np.sin(2 * pi * us / 67) * (1 - lift) - 14.5 * lift
    near = 35 + (4 * np.sin(2 * pi * us / 109 + 3) + 2 * np.sin(2 * pi * us / 47 + .5)) * (1 - .7 * lift) - 30.5 * lift      # the mark keeps its free space
    under = lambda line: Polygon([(us[0], 90), *zip(us, line), (us[-1], 90)])
    inner, outer = road_edges(us)
    road = Polygon([*zip(us, inner), *zip(us[::-1], outer[::-1])]).buffer(0)
    behind_road = Polygon([(us[0], -20), *zip(us, inner - .9), (us[-1], -20)]).buffer(0)
    lean = [(3, -10), (-1, 20), (-4, 34), (-11, 44), (-24, 54), (-44, 66)]
    plain = Polygon([*curve([(start + a, y) for a, y in lean]), *curve([(end - a, y) for a, y in lean])[::-1]]).buffer(0)      # calm ground behind the mark; the rows end along a slope
    drawn = [(under(np.full(len(us), -4.0)), "bud")]
    for line, ground, ink, count in ((middle, "leaf", "bud", 12), (near, "pine", "leaf", 12)):
        area = under(line)
        rows = unary_union([under(line).buffer(-(k + .95) * ROWS - 5).buffer(5, quad_segs=16).boundary.buffer(ROW / 2, quad_segs=6) for k in range(count)])
        rows = rows.intersection(behind_road).difference(plain).intersection(rect(us[0] + 3, -9, us[-1] - 3, 80)).buffer(-.3).buffer(.3)
        drawn += [(area, ground), (unary_union([p for p in parts(rows.intersection(area)) if p.area > 5]), ink)]
    drawn.append((road, "paper"))
    bare, out = bare_places(blanks, back), []
    wide = low.panels["step-8"].bounds[0] + max(b.area.bounds[2] for b in blanks)
    for shape, ink in drawn:
        pieces = []
        for blank, first, last, u0 in ((top, "hanger", "glue-join" if back else "bend-8", -HANGER), (low, "step-8", "step-1", 7 * (LONG + SPINE))):
            a, b = blank.panels[first].bounds, blank.panels[last].bounds
            seen = shape.intersection(rect(u0 - SPILL, -SPILL, u0 + b[2] - a[0] + SPILL, 90))
            pieces.append(affinity.translate(seen, a[0] - u0, a[1]).intersection(blank.area.buffer(SPILL, join_style="mitre")))
        shape = unary_union(pieces)
        shape = shape if ink == "paper" else shape.difference(bare)
        out.append((affinity.affine_transform(shape, [-1, 0, 0, 1, wide, 0]) if back else shape, ink))
    return out


# ---- the sachets in the pictures of the open box ------------------------------------------------------------------------------


def shaded(role, normal, camera):
    n = np.array(normal) / np.linalg.norm(normal)
    dark = min(max(.42 * (.8 - float(n @ camera.light)), 0), .4)
    base = [int(INK[role][k:k + 2], 16) for k in (1, 3, 5)]
    return "#" + "".join(f"{round(v * (1 - dark)):02x}" for v in base)


def sachets(lift, last=1, turn=poses.TURN, tilt=poses.TILT, role="bud"):
    """Pillows on their steps: flat seals, ends that close to them, round sides, a level middle. Nothing is printed on them."""
    camera, out = poses.Camera(turn, tilt), []
    at, *_ = chain(lift, last)
    across = np.array([0, SEAL, SEAL + CLOSE * THICK, SACHET_L - SEAL - CLOSE * THICK, SACHET_L - SEAL, SACHET_L]) + (LONG - SACHET_L) / 2
    mid, r = BACK_EDGE - REAR - SACHET_D / 2, THICK / 2
    seal, full = (mid - FLAT_D / 2, mid + FLAT_D / 2), (mid - SACHET_D / 2, mid + SACHET_D / 2)
    for n, ends in at.items():
        (x0, z0), (x1, z1) = sorted(ends)
        ux, uz = (x1 - x0) / LONG, (z1 - z0) / LONG
        spot_ = lambda a, y, h: [round(v, 3) for v in (x0 + ux * a - uz * (h + .2), y, z0 + uz * a + ux * (h + .2))]
        faces = []
        for a, b in ((0, 1), (4, 5)):
            faces.append([(across[a], seal[0], .3), (across[b], seal[0], .3), (across[b], seal[1], .3), (across[a], seal[1], .3)])
        for s, f in ((1, 2), (4, 3)):
            s, f = across[s], across[f]
            faces.append([(s, seal[0], .3), (f, full[0] + r, THICK), (f, full[1] - r, THICK), (s, seal[1], .3)])
            for y, w, way_ in ((seal[0], full[0], 1), (seal[1], full[1], -1)):
                ring = [(f, w + way_ * r * (1 - cos(t)), r - r * sin(t)) for t in (-pi / 2, -pi / 4, 0, pi / 4, pi / 2)]
                faces += [[(s, y, .3), p, q] for p, q in zip(ring, ring[1:])]
        c, d = across[2], across[3]
        faces.append([(c, full[0] + r, THICK), (d, full[0] + r, THICK), (d, full[1] - r, THICK), (c, full[1] - r, THICK)])
        for w, way_ in ((full[0], 1), (full[1], -1)):
            ring = [(w + way_ * r * (1 - cos(t)), r - r * sin(t)) for t in (-pi / 2, -pi / 4, 0, pi / 4, pi / 2)]
            faces += [[(c, *p), (d, *p), (d, *q), (c, *q)] for p, q in zip(ring, ring[1:])]
        middle = np.array(spot_(LONG / 2, mid, r))
        for face in faces:
            points = np.array([spot_(*p) for p in face])
            normal = np.cross(points[1] - points[0], points[2] - points[0])
            if normal @ (points.mean(0) - middle) < 0 and face[0][2] == face[1][2] == face[2][2] == .3:
                normal = -normal if normal[2] < 0 else normal          # a flat seal looks up
            elif normal @ (points.mean(0) - middle) < 0:
                normal = -normal
            if normal @ np.array(camera.near) <= 1e-6:
                continue                                       # turned away from us
            tone = shaded(role, normal, camera)
            out.append({"points": points.tolist(), "fill": tone, "edge": tone})
    return out


# ---- words ------------------------------------------------------------------------------------------------------------------

LEGAL = [("ingredients", ["Thành phần: 100% búp trà xanh"]), ("storage", ["Bảo quản: nơi khô mát, đậy kín sau khi mở"]),
         ("warnings", ["Cảnh báo: không dùng khi trà ẩm,", "mốc hoặc có mùi lạ"]), ("made-on", ["Ngày sản xuất: xem ở đáy hộp"]),
         ("best-before", ["Hạn sử dụng: 18 tháng kể từ ngày sản xuất"]), ("origin", ["Sản xuất tại Việt Nam"]),
         ("responsible", ["Cơ sở trà Lưng Đèo (tên giả định)", "1 đường Ví Dụ, phường Mẫu, Việt Nam"])]
WHITE = {"leaf": "paper", "pine": "paper"}
MARK = 62


def words(place, size, font, ink, lines, **more):
    return {**place, "kind": "text", "size_mm": size, "font": font, "colour": ink, "lines": lines, **more}


def box_layout(lid, body, scenes):
    on_lid, on_body = wall_maps(lid, "lid")[0], wall_maps(body, "body")[0]
    front = lambda x, z: spot(body, on_body, "body-front", x - SIDE, z)
    right = lambda y, z: spot(body, on_body, "body-right", BODY_W + y, z)
    back = lambda x, z: spot(body, on_body, "body-back", BODY_W + BODY_D + x, z)
    items = [{**spot(lid, on_lid, "lid-front", 6, HIGH - 3.8), "kind": "mark", "width": MARK, "recolour": WHITE},
             words(front(90, 67), 17, "display", "pine", ["Trà", "xanh"], align="end", leading=.94, label="product-name"),
             words(front(90, 43.4), 4.4, "text", "black", ["một tôm hai lá"], align="end"),
             words(front(90, 30), 11, "display", "pine", [f"{NET_G} g"], align="end", label="net-quantity")]
    z = 86.5
    for big, small in (("3 g", "cho 150 ml nước"), ("80 °C", "nước sôi để nguội bớt"), ("2 phút", "ủ, rồi rót cạn")):
        items += [words(right(8, z), 11, "display", "pine", [big], turn=90), words(right(8, z - 5.7), 3, "label", "black", [small], turn=90)]
        z -= 17
    items += [words(right(8, 37.8), 3, "label", "black", ["Mỗi ấm xé một bậc, từ dưới lên."], turn=90),
              words(right(8, 32), 3.2, "label", "black", [f"{STEPS} gói × {STEP_G:g} g = {NET_G} g"], turn=90, label="net-quantity")]
    z = 72.5
    for label, lines in LEGAL:
        items.append(words(back(8, z), 2.4, "label", "black", lines, label=label, leading=1.5, turn=180))
        z = round(z - 3.6 * len(lines) - 1.5, 2)
    at = lambda x, y: {"panel": "base", "x": x, "y": y}
    items += [{**at(23, 24), "kind": "drawing", "width": 50, "file": "box/date-field.svg"},
              words(at(23, 21.5), 3, "label", "paper", ["Ngày sản xuất, số lô"]),
              words(at(23, 47), 3, "label", "paper", ["Mẫu thử của design-os-brand,", "không phải hàng bán"], leading=1.4)]
    return {"floods": [{"panels": ["top", *(f"lid-{w}" for w in WALLS), "base"], "colour": "pine"},
                       {"panels": [f"body-{w}" for w in WALLS], "colour": "paper"}], "scenes": scenes, "items": items}


WALLS = ("front", "right", "back", "left")


def strip_layout(blanks, scenes, back=False):
    y = strip_depth(7 * (LONG + SPINE) + 6) - 5.2
    ribbons = [n for b in blanks[2:] for n in b.panels if not n.startswith("glue")]
    if back:                                                    # the mark hangs under step 2, the lowest one after the first pot
        free_legs = [n for n in ribbons if "-hold-" not in n]
        return {"floods": [{"panels": free_legs, "colour": "pine"}], "scenes": scenes,
                "items": [{"panel": "step-2", "x": 14, "y": 13.5, "kind": "mark", "width": MARK, "recolour": WHITE}]}
    return {"floods": [{"panels": ribbons, "colour": "pine"}], "scenes": scenes, "items": [{"panel": "step-1", "x": 14, "y": 13.5, "kind": "mark", "width": MARK, "recolour": WHITE},
                                        words({"panel": "step-8", "x": 14, "y": round(y, 2)}, 5, "display", "pine", ["Lưng đèo rồi."])]}


# ---- write everything ------------------------------------------------------------------------------------------------------------


def write_surfaces(sizes):
    data = rec.load(HERE)
    model = next(s for s in data["surfaces"] if s["id"] == "tea-box")
    common = {k: model[k] for k in ("material", "process", "press")}
    mine = [{"id": BOX, "object": f"Hộp mười lăm tầng cho {NET_G} g trà: nắp và thân", **common, "mark_width_mm": MARK,
             "dieline": {"generator": "design-os-brand", "style": "drawn", "size_mm": sizes[BOX], "svg": "levels/dieline.svg"},
             "label": {**model["label"], "net_amount": NET_G, "units": {"count": STEPS, "each": NET_G // STEPS}}, "layout": "levels/layout.json", "artwork": "levels/artwork.svg", "poses": "levels/poses.json"},
            {"id": STRIP, "object": "Dải mười lăm bậc và hai dây giữ của hộp mười lăm tầng, bìa 230 g/m²", **common, "mark_width_mm": MARK,
             "dieline": {"generator": "design-os-brand", "style": "drawn", "size_mm": sizes[STRIP], "svg": "levels/strip-dieline.svg"},
             "layout": "levels/strip-layout.json", "artwork": "levels/strip-artwork.svg"},
            {"id": BACK, "object": "Mặt sau của dải mười lăm bậc, in cùng tờ bìa", **common, "mark_width_mm": MARK,
             "dieline": {"generator": "design-os-brand", "style": "drawn", "size_mm": sizes[BACK], "svg": "levels/strip-back-dieline.svg"},
             "layout": "levels/strip-back-layout.json", "artwork": "levels/strip-back-artwork.svg"}]
    data["surfaces"] = [s for s in data["surfaces"] if not s["id"].startswith("levels")] + mine
    rec.save(HERE, data)


def write_json(name, data):
    (OUT / name).write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def main():
    lid, body = box_blanks()
    strip = strip_blanks()
    turned = [b.mirrored(MARGIN + max(b.area.bounds[2] for b in strip)) for b in strip]
    sizes = {BOX: write_dieline(OUT / "dieline.svg", (lid, body)), STRIP: write_dieline(OUT / "strip-dieline.svg", strip),
             BACK: write_dieline(OUT / "strip-back-dieline.svg", turned)}
    scenes = []
    for who, blank, picture, panels in (("lid", lid, lid_picture(), ["top", *(f"lid-{w}" for w in WALLS)]),
                                        ("body", body, body_picture(), [*(f"body-{w}" for w in WALLS), "base"])):
        drawn = on_sheet(picture, *wall_maps(blank, who))
        scenes.append(write_drawing(OUT / f"{who}.svg", drawn, blank.panels, panels))
    panels = ["hanger", *(f"step-{n}" for n in range(STEPS, 0, -1)), *(f"bend-{n}" for n in range(STEPS - 1, 0, -1))]
    road = write_drawing(OUT / "strip.svg", strip_picture(strip), {**strip[0].panels, **strip[1].panels}, panels)
    road_back = write_drawing(OUT / "strip-back.svg", strip_picture(strip, back=True), {**turned[0].panels, **turned[1].panels}, [*panels, "join"])
    write_json("strip-back-layout.json", strip_layout(turned, [road_back], back=True))
    write_json("layout.json", box_layout(lid, body, scenes))
    write_json("strip-layout.json", strip_layout(strip, [road]))
    write_surfaces(sizes)
    for ident in (BOX, STRIP, BACK):
        compose.write(HERE, ident)
    full = lift_out(Built(HERE))
    write_json("poses.json", {"poses": [both_sides(p) for p in (
        pose(0, name="đóng"),
        pose(OPEN / 2, name="nhấc nửa chừng", shapes=sachets(OPEN / 2)),
        pose(full, name="nhấc hết", shapes=sachets(full)),
        pose(0, name="mặt sau", turn=212))]})
    said = try_out(HERE)
    write_json("numbers.json", numbers(sizes, said))
    report(said)


def numbers(sizes, said):
    """The sizes that decide, each with its unit."""
    n = lambda value, unit, note=None: {"value": round(float(value), 2), "unit": unit, **({"note": note} if note else {})}
    slope = degrees(asin(DROP / LONG))
    strip, lid = said["even"][STEPS], said["lid"]
    return {
        "outside": {"wide": n(WIDE, "mm"), "deep": n(DEEP, "mm"), "high": n(HIGH, "mm")},
        "tea": {"net": n(NET_G, "g"), "sachets": n(STEPS, "pieces"), "in_one_sachet": n(STEP_G, "g"),
                "room_for_tea": n(ML_PER_G, "ml/g", "design figure from the research (300 ml for 50 g); pour the real tea before fixing the size"),
                "loose_filling": n(LOOSE, "times"), "room_in_one_sachet": n(VOLUME / 1000, "ml"), "room_in_all": n(STEPS * VOLUME / 1000, "ml")},
        "sachet": {"length": n(SACHET_L, "mm"), "flat_width": n(FLAT_D, "mm"), "pressed_width": n(SACHET_D, "mm"), "end_seal": n(SEAL, "mm"),
                   "thickness_in_the_middle": n(THICK, "mm"), "average_thickness": n(VOLUME / (SACHET_L * SACHET_D), "mm"), "film_and_fin_seal": n(FILM, "mm")},
        "strip": {"pitch_of_a_closed_step": n(PITCH, "mm", "the height of the box follows from it"), "step_length": n(LONG, "mm"),
                  "depth_of_step_1": n(strip_depth(WHOLE), "mm"), "depth_of_step_15": n(strip_depth(0), "mm"), "length_unfolded": n(WHOLE + HANGER + LONG, "mm"),
                  "card": n(CARD, "mm", "230 g/m2"), "joint_flap_under_step_8": n(FLAP, "mm"), "weight_hanging_full": n(sum(Built(HERE).step_g.values()), "g")},
        "hanging": {"fall_of_each_step": n(DROP, "mm"), "slope_of_each_step": n(slope, "degrees"), "ribbon_between_two_glued_places": n(FREE, "mm"),
                    "ribbon_width": n(RIBBON, "mm"), "steepest_step": n(degrees(asin(max(strip.values()) / LONG)), "degrees", "folds from soft to stiff"),
                    "flattest_step": n(degrees(asin(min(strip.values()) / LONG)), "degrees"),
                    "fold_stiffness_tried_from": n(SOFT_TO_STIFF[0], "N mm/rad", "assumed: 0.02 N mm/rad for each mm of fold"),
                    "fold_stiffness_tried_to": n(SOFT_TO_STIFF[1], "N mm/rad", "assumed: 0.2 N mm/rad for each mm of fold"),
                    "length_without_ribbons_free_folds": n(said["free"][0.01][1], "mm"), "length_without_ribbons_soft_folds": n(said["free"][SOFT_TO_STIFF[0]][1], "mm"),
                    "length_without_ribbons_stiff_folds": n(said["free"][SOFT_TO_STIFF[1]][1], "mm")},
        "lifting": {"lid_goes_up": n(said["reach"] - HIGH, "mm"), "top_of_lid_above_the_table": n(said["reach"], "mm"), "limit": n(REACH, "mm")},
        "fit": {"play_lid_over_body": n(lid["play"], "mm", "every side"), "smallest_overlap_square_to_the_cut": n(lid["overlap"], "mm"),
                "overlap_upright": n(OVER, "mm"), "free_above_the_closed_stack": n(lid["head"], "mm"), "lid_may_lean": n(lid["lean"], "mm"),
                "strip_to_front_and_back_wall": n(said["depth"]["card"], "mm"), "sachet_ends_to_front_and_back_wall": n(said["depth"]["film"], "mm"),
                "corner_flaps_end_behind_the_cut_edge": n(lid["flaps"], "mm"), "steps_to_the_nearest_corner_flap": n(min(v[1] for v in said["movement"].values()), "mm"),
                "slope_of_the_cut": n(degrees(atan2(FALL, WIDE)), "degrees")},
        "glue": {"flap_width": n(FLAP, "mm"), "smallest_place_under_a_ribbon": n(said["glue"], "mm2")},
        "road": {"folds_it_crosses": n(said["road"]["folds"], "folds"), "largest_jump_at_a_fold": n(said["road"]["jump"], "mm"), "limit": n(MEETS, "mm"),
                 "width_at_the_lowest_bend": n(said["road"]["low"], "mm"), "width_at_the_highest_bend": n(said["road"]["high"], "mm"),
                 "green_between_road_and_front_edge": n(said["road"]["verge"], "mm")},
        "sheet": {"size": {"value": list(SHEET), "unit": "mm"}, "box_file": {"value": list(sizes[BOX].values()), "unit": "mm"},
                  "strip_file": {"value": list(sizes[STRIP].values()), "unit": "mm"}, "boxes_from_one_sheet": n(said["sheet"]["box"], "pieces"),
                  "strips_from_one_sheet": n(said["sheet"]["strip"], "pieces")}}


def report(said):
    lid, free = said["lid"], said["free"]
    print(f"outside {WIDE:g} x {DEEP:g} x {HIGH:g} mm; one closed step {PITCH:g} mm; sachet {SACHET_L:g} x {FLAT_D:.1f} mm flat, {THICK:.1f} mm thick when pressed")
    print("without ribbons the full strip hangs " + ", ".join(f"{h:.0f} mm (one fold {k:g} N mm/rad)" for k, (_, h) in free.items()))
    print("with ribbons every step falls " + f"{min(min(v.values()) for v in said['even'].values()):.2f} to {max(max(v.values()) for v in said['even'].values()):.2f} mm, for 1 to {STEPS} steps left")
    print(f"moving: {len(said['movement'])} strip lengths, no piece cuts another; nearest wall {min(v[1] for v in said['movement'].values()):.2f} mm; {said['tears']} rows of small cuts")
    print(f"lid: play {lid['play']:.2f} mm, overlap at least {lid['overlap']:.1f} mm, {lid['head']:.1f} mm free above the stack, may lean {lid['lean']:.1f} mm, corner flaps end {lid['flaps']:.1f} mm behind the edge")
    print(f"front and back: card {said['depth']['card']:.1f} mm, sachet ends {said['depth']['film']:.1f} mm from the walls")
    print(f"lifted: top of the lid {said['reach']:.0f} mm above the table (limit {REACH:g}); words on step 8 clear by {said['words']:.2f} mm; glue place {said['glue']:.0f} mm2")
    road = said["road"]
    print(f"road: crosses {road['folds']} folds, jumps {road['jump']:.2f} mm at most (limit {MEETS:g}), {road['low']:.1f} mm wide at the lowest bend, {road['high']:.1f} at the highest")
    print(f"one sheet 720 x 1020 gives {said['sheet']['box']} boxes or {said['sheet']['strip']} strips")
    print("each check fails when it should:", *said["faults"], sep="\n  ")


if __name__ == "__main__":
    main()
