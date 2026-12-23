"""Lái lên đèo: a tea box whose road is a real slot. Drive the button up the road and the tea rises; at the top the lid opens.

Run from any folder with the design_os_brand package importable: python source/climb.py
It writes climb/dieline.svg, its drawings, layout.json, artwork.svg, poses.json, numbers.json and its own surface in brand.json.
Before it draws anything it sweeps the button along the road on the folded dieline, and stops when the box does not work.

Points on the box are (across, away from the reader, up) in millimetres. The front of the sleeve is the plane `away` = 0.
Every panel stands for the middle of its board, so two boards that touch are half a millimetre apart.
"""
import json
import sys
import tempfile
import types
from dataclasses import dataclass, replace
from math import atan2, ceil, cos, degrees, exp, hypot, pi, radians, sin
from pathlib import Path

import numpy as np
from shapely import transform
from shapely.affinity import affine_transform, translate
from shapely.geometry import LineString, Point, Polygon, box as frame
from shapely.ops import unary_union

from design_os_brand import artwork, colour, compose, dieline, fold, mark, poses, record as rec, typeface

HERE = Path(__file__).resolve().parents[1]
OUT, ID = "climb", "climb-box"
T = 0.5                                                                # thickness of the board
MARGIN, APART = 10, 8


# ---- sizes -----------------------------------------------------------------------------------------------------------

@dataclass(frozen=True)
class Spec:
    """Every size that a card model may ask to change."""
    wide: float = 84
    deep: float = 50
    high: float = 128
    slot: float = 6.0                   # width of the road that is cut
    stem: float = 5.0                   # diameters of the discs
    flange: float = 17.0
    cap: float = 17.0
    stem_discs: int = 6
    cap_discs: int = 2
    start: tuple = (70.5, 11.0)         # where the button stands when the box is closed
    turns: tuple = (7.6, 7.35, 7.1)     # radius of each bend, smaller towards the top
    reach: tuple = (21.0, 60.0, 29.0, 51.0)   # where each leg ends, across the front
    slope: float = 2.6                  # degrees that a leg climbs
    slit: tuple = None                  # ends of the level slit across the tray; None works them out from the road
    side: float = 1.0                   # play on each side of the tray
    front: float = 1.5                  # room between sleeve and tray in front: the lid flap and 1 mm
    back: float = 1.5                   # the same behind: the tuck of the floor and 1 mm
    cavity: float = 3.0                 # from the front of the tray to the wall behind it, middle to middle
    sunk: float = 1.0                   # how far the closed lid lies below the edge of the sleeve
    clear: float = 5.5                  # how far the flap has left the sleeve at the top of the road
    glue: float = 14
    over: float = 0.6                   # how far the lid reaches past the front of the tray, so its flap hangs in the gap
    print_to: float = 52                # how far down from its upper edge the tray is printed; below it stays white
    dip: float = 0                      # only for the test that plants a fault: a leg that runs downhill

    @property
    def tray_wide(self):
        return self.wide - 2 * (self.side + T)

    @property
    def tray_front(self):
        return self.front + T

    @property
    def tray_back(self):
        return self.deep - self.back - T

    @property
    def floor(self):
        return 1.25                     # floor of the sleeve, its dust flaps, and a quarter of a millimetre

    @property
    def lid(self):
        return self.high - self.sunk - T / 2

    @property
    def flap(self):
        return self.lid + lift(self) - self.high - self.clear


def bend(points, heading, radius, sweep, step=0.2):
    """Go on from the last point along an arc. A positive sweep turns to the left."""
    x, z = points[-1]
    side = 1 if sweep > 0 else -1
    cx, cz = x - side * radius * sin(heading), z + side * radius * cos(heading)
    count = max(2, ceil(abs(sweep) * radius / step))
    for n in range(1, count + 1):
        a = heading + sweep * n / count
        points.append((cx + side * radius * sin(a), cz - side * radius * cos(a)))
    return heading + sweep


def leg(points, heading, to):
    """Go straight on to a place across the front."""
    x, z = points[-1]
    far = (to - x) / cos(heading)
    for n in range(1, max(2, ceil(far / 0.2)) + 1):
        t = far * n / max(2, ceil(far / 0.2))
        points.append((x + t * cos(heading), z + t * sin(heading)))


def way(spec):
    """The middle of the road: level where the button rests, a gentle leg, a half turn, and so on to the top."""
    a, points, heading = radians(spec.slope), [spec.start], pi
    leg(points, heading, spec.start[0] - 5)
    heading = bend(points, heading, 60, -a)
    leg(points, heading, spec.reach[0])
    heading = bend(points, heading, spec.turns[0], -(pi - 2 * a))
    if spec.dip:
        heading = bend(points, heading, 20, -radians(spec.dip))
        leg(points, heading, points[-1][0] + 8)
        heading = bend(points, heading, 20, radians(spec.dip))
    leg(points, heading, spec.reach[1])
    heading = bend(points, heading, spec.turns[1], pi - 2 * a)
    leg(points, heading, spec.reach[2])
    heading = bend(points, heading, spec.turns[2], -(pi - 2 * a))
    leg(points, heading, spec.reach[3] - 5)
    heading = bend(points, heading, 60, -a)
    leg(points, heading, spec.reach[3])
    return points


def lift(spec):
    points = way(spec)
    return points[-1][1] - points[0][1]


def halfway(spec):
    """The middle of the road. It lies on the second leg, where the slope is gentle enough for the button to rest."""
    line = LineString(way(spec))
    return line.interpolate(0.5, normalized=True).coords[0]


def slot_of(spec):
    return LineString(way(spec)).buffer(spec.slot / 2, quad_segs=10).simplify(0.01)


def slit_of(spec):
    """The level slit across the tray: as long as the road is wide, half a millimetre longer at both ends."""
    xs = [p[0] for p in way(spec)]
    left, right = spec.slit or (min(xs) - 0.5, max(xs) + 0.5)
    return LineString([(left, spec.start[1]), (right, spec.start[1])]).buffer(spec.slot / 2, quad_segs=10)


# ---- the blanks ------------------------------------------------------------------------------------------------------

@dataclass(frozen=True)
class Spot:
    """Where a blank lies on the sheet. `turned` is upside down."""
    x: float = 0
    y: float = 0
    turned: bool = False

    def __call__(self, x, y):
        return (self.x - x, self.y - y) if self.turned else (self.x + x, self.y + y)

    def area(self, shape):
        k = -1 if self.turned else 1
        return affine_transform(shape, [k, 0, 0, k, self.x, self.y])


class Blank:
    """Cut and fold lines of one piece, in its own upright drawing: x to the right, y down."""

    def __init__(self):
        self.cut, self.crease, self.glue, self.names = [], [], [], {}

    def cuts(self, *points):
        self.cut += list(zip(points, points[1:]))

    def folds(self, *points):
        self.crease += list(zip(points, points[1:]))

    def hole(self, name, ring):
        ring = ring.segmentize(0.5) if ring.length / len(ring.coords) > 0.5 else ring
        self.cuts(*ring.coords)
        spot = Polygon(ring).representative_point()
        self.names[name] = (spot.x, spot.y)

    @property
    def bounds(self):
        xs, ys = zip(*(p for line in self.cut for p in line))
        return min(xs), min(ys), max(xs), max(ys)

    @property
    def hull(self):
        """The outline of the piece, for laying pieces beside each other."""
        from shapely.ops import polygonize
        return unary_union(list(polygonize(unary_union([LineString(line) for line in self.cut + self.crease]))))


def rounded(corners, radius=4):
    """An open run of corners with its inner corners rounded. The first and the last point stay."""
    out = [corners[0]]
    for before, here, after in zip(corners, corners[1:], corners[2:]):
        ends = []
        for other in (before, after):
            long = hypot(other[0] - here[0], other[1] - here[1])
            k = min(radius, long / 2) / long
            ends.append((here[0] + (other[0] - here[0]) * k, here[1] + (other[1] - here[1]) * k))
        for n in range(9):
            t = n / 8
            out.append(tuple((1 - t) ** 2 * p + 2 * t * (1 - t) * h + t * t * q for p, h, q in zip(ends[0], here, ends[1])))
    return [*out, corners[-1]]


def sleeve_blank(s):
    """Glue, left, front, right, back. The floor hangs on the front, so its tuck goes up behind the back, far from the road."""
    b, left = Blank(), s.deep - T
    f, r = left, left + s.wide
    k, e = r + s.deep, r + s.deep + s.wide
    h, g = s.high, s.glue
    b.cuts((0, 0), (e, 0), (e, h), (k, h), (k, h - T))
    b.cuts((0, 0), (-g, 5), (-g, h - 6), (0, h - T))
    b.folds((0, 0), (0, h - T))
    b.glue += [((-g + 2, 8), (-g + 2, h - 9)), ((-3, 8), (-3, h - 9))]
    for x in (f, r):
        b.folds((x, 0), (x, h - T))
        b.cuts((x, h - T), (x, h))
    b.folds((k, 0), (k, h - T))
    for x0, x1, near in ((0, f, 1), (r, k, 0)):                          # dust flaps; the slanted side looks at the floor
        a, c = (x0 + 1, x1 - 1.5) if near else (x0 + 1.5, x1 - 1)
        b.cuts((x0, h - T), (a, h - T))
        b.folds((a, h - T), (c, h - T))
        b.cuts((c, h - T), (x1, h - T))
        low = h - T + 26
        b.cuts(*(rounded([(a, h - T), (a + 1, low), (c - 9, low), (c, h - T + 12), (c, h - T)]) if near else
                 rounded([(a, h - T), (a, h - T + 12), (a + 9, low), (c - 1, low), (c, h - T)])))
    x0, x1, y1 = f + T, r - T, h + s.deep - T                            # floor and tuck
    b.cuts((f, h), (x0, h))
    b.folds((x0, h), (x1, h))
    b.cuts((x1, h), (r, h))
    t0, t1 = f + s.glue + 2.5, r - 2.5                                   # the tuck stops short of the glued seam
    b.cuts((x0, h), (x0, y1), (t0, y1))
    b.cuts((x1, h), (x1, y1), (t1, y1))
    b.folds((t0, y1), (t1, y1))
    b.cuts(*rounded([(t0, y1), (t0 + 2.5, y1 + 14), (t1 - 2.5, y1 + 14), (t1, y1)], 6))
    b.hole("hole-road", transform(slot_of(s).exterior, lambda p: np.c_[f + p[:, 0], h - p[:, 1]]))
    b.names |= {"glue": (-g / 2, h / 2), "left": (left / 2, 20), "front": (f + s.wide / 2, 6), "right": (r + s.deep / 2, 20),
                "back": (k + s.wide / 2, h / 2), "floor": (f + s.wide / 2, h + 20), "floor-tuck": (f + s.wide / 2 + 6, y1 + 7),
                "dust-left": (left / 2 - 5, h + 15), "dust-right": (r + s.deep / 2 + 5, h + 15)}
    return b


def tray_blank(s):
    """Glue, left, front, right, back. The front rolls over a rim into a second wall behind the slit; the lid hangs on the back.

    y = 0 is the fold of the lid. The second wall turns its unprinted white side to the slit.
    """
    b, wide, deep = Blank(), s.tray_wide, s.tray_back - s.tray_front
    f, r = deep - T, deep - T + wide
    k, e = r + deep, r + deep + wide
    foot, top, up, g = s.lid - s.floor, 0.6, 0.35, s.glue
    side = foot - T
    b.cuts((0, up), (-g, 6), (-g, side - 6), (0, side))
    b.folds((0, up), (0, side))
    b.glue += [((-g + 2, 9), (-g + 2, side - 9)), ((-3, 9), (-3, side - 9))]
    b.cuts((0, up), (f, up), (f, top), (f + T, top))
    b.cuts((r - T, top), (r, top), (r, up), (k, up), (k, 0))
    b.folds((k, 0), (e, 0))
    b.cuts((e, 0), (e, foot), (k, foot), (k, side))
    for x in (f, r):
        b.folds((x, top), (x, side))
        b.cuts((x, side), (x, foot))
    b.folds((k, up), (k, side))
    for x0, x1, near in ((0, f, 1), (r, k, 0)):                          # dust flaps stay behind the second wall
        a, c = (x0 + 1, x1 - s.cavity - 1.5) if near else (x0 + s.cavity + 1.5, x1 - 1)
        b.cuts((x0, side), (a, side))
        b.folds((a, side), (c, side))
        b.cuts((c, side), (x1, side))
        low = side + 24
        b.cuts(*(rounded([(a, side), (a + 1, low), (c - 8, low), (c, side + 12), (c, side)]) if near else
                 rounded([(a, side), (a, side + 12), (a + 8, low), (c - 1, low), (c, side)])))
    x0, x1, y1 = f + T, r - T, foot + deep - T
    b.cuts((f, foot), (x0, foot))
    b.folds((x0, foot), (x1, foot))
    b.cuts((x1, foot), (r, foot))
    t0, t1 = f + g + 2.5, r - 2.5
    b.cuts((x0, foot), (x0, y1), (t0, y1))
    b.cuts((x1, foot), (x1, y1), (t1, y1))
    b.folds((t0, y1), (t1, y1))
    b.cuts(*rounded([(t0, y1), (t0 + 2.5, y1 + 14), (t1 - 2.5, y1 + 14), (t1, y1)], 6))
    rim = top - s.cavity                                                 # the rim and the second wall
    low = rim - (foot - top - 0.6)
    b.folds((x0, top), (x1, top))
    b.folds((x0, rim), (x1, rim))
    b.cuts((x0, top), (x0, rim), (x0, rim - 3))
    b.cuts((x1, top), (x1, rim), (x1, rim - 3))
    b.cuts((x0, low + 3), (x0, low), (x1, low), (x1, low + 3))
    for x, out in ((x0, -1), (x1, 1)):
        b.folds((x, rim - 3), (x, low + 3))
        b.cuts(*rounded([(x, rim - 3), (x + out * 13, rim - 8), (x + out * 13, low + 8), (x, low + 3)], 3))
        b.glue += [((x + out * 3, rim - 12), (x + out * 3, low + 12)), ((x + out * 11, rim - 12), (x + out * 11, low + 12))]
    lid = -(deep + s.over)                                                # the lid, and the flap that the sleeve holds
    b.cuts((k, 0), (k, lid), (k + T, lid))
    b.cuts((e, 0), (e, lid), (e - T, lid))
    b.folds((k + T, lid), (e - T, lid))
    b.cuts(*rounded([(k + T, lid), (k + T + 0.5, lid - s.flap), (e - T - 0.5, lid - s.flap), (e - T, lid)], 6))
    b.hole("hole-slit", transform(slit_of(s).exterior, lambda p: np.c_[f + p[:, 0] - s.side - T, s.lid - p[:, 1]]))
    b.names |= {"glue-tray": (-g / 2, foot / 2), "tray-left": (deep / 2, foot / 2), "tray-front": (f + wide / 2, 20),
                "tray-right": (r + deep / 2, foot / 2), "tray-back": (k + wide / 2, foot / 2), "tray-floor": (f + wide / 2, foot + 20),
                "tray-floor-tuck": (f + wide / 2 + 6, y1 + 7), "tray-dust-left": (deep / 2 - 5, side + 15),
                "tray-dust-right": (r + deep / 2 + 5, side + 15), "rim": (f + wide / 2, top - s.cavity / 2), "wall": (f + wide / 2, rim - 40),
                "glue-wall-left": (x0 - 6, (rim + low) / 2), "glue-wall-right": (x1 + 6, (rim + low) / 2),
                "lid": (k + wide / 2, lid / 2), "lid-flap": (k + wide / 2, lid - s.flap / 2)}
    return b


def disc_names(s):
    return [*(f"cap-{n}" for n in range(1, s.cap_discs + 1)), *(f"stem-{n}" for n in range(1, s.stem_discs + 1)), "flange"]


def disc_blanks(s):
    """The button lies in the empty corner beside the second wall of the tray, so it costs no board. Name: (x, y, radius)."""
    out, x = {}, -s.glue + s.cap / 2
    y = -APART - s.cap / 2
    for name in [n for n in disc_names(s) if not n.startswith("stem")]:
        out[name] = (x, y, (s.flange if name == "flange" else s.cap) / 2)
        y -= s.cap + APART + 0.5
    y = -APART - s.stem / 2
    for name in [n for n in disc_names(s) if n.startswith("stem")]:
        out[name] = (x + s.cap / 2 + APART + s.stem / 2 + 0.5, y, s.stem / 2)
        y -= s.stem + APART + 0.5
    return out


def circle(x, y, r):
    count = max(24, round(2 * pi * r / 0.5))
    return Polygon([(x + r * cos(2 * pi * n / count), y + r * sin(2 * pi * n / count)) for n in range(count)])


class Sheet:
    """All blanks on one sheet. The tray lies upside down, so the two floors lie beside each other and save board."""

    def __init__(self, spec):
        s = self.spec = spec
        self.sleeve, self.tray, self.discs = sleeve_blank(s), tray_blank(s), disc_blanks(s)
        left, top = self.sleeve.bounds[:2]
        self.at_sleeve = Spot(MARGIN - left, MARGIN - top)
        self.at_tray = self._beside()
        self.rings = {name: self.at_tray.area(circle(*disc)) for name, disc in self.discs.items()}
        whole = unary_union([self.at_sleeve.area(self.sleeve.hull), self.at_tray.area(self.tray.hull), *self.rings.values()]).bounds
        self.size = round(whole[2] - whole[0], 1), round(whole[3] - whole[1], 1)

    def _beside(self):
        """The place for the tray that keeps the pieces apart and the sheet small."""
        one, x0, y0, x1, y1 = self.at_sleeve.area(self.sleeve.hull), *self.tray.bounds
        two, best = self.tray.hull, None
        for shift in range(0, 48):
            spot = Spot(MARGIN + shift + x1, 0, True)
            low, high = 100.0, 400.0
            while high - low > 0.05:
                middle = (low + high) / 2
                if Spot(spot.x, middle + y1, True).area(two).distance(one) >= APART + 0.4:
                    high = middle
                else:
                    low = middle
            here = Spot(spot.x, round(high + 0.05, 1) + y1, True)
            wide, tall = max(one.bounds[2], here.x - x0) - MARGIN, here.y - y0 - MARGIN
            if best is None or wide * tall < best[0]:
                best = (wide * tall, here)
        return best[1]

    def svg(self):
        rows = {"CUT": [], "CREASE": [], "GLUE": []}
        names = {}
        for blank, spot in ((self.sleeve, self.at_sleeve), (self.tray, self.at_tray)):
            for layer, lines in (("CUT", blank.cut), ("CREASE", blank.crease), ("GLUE", blank.glue)):
                rows[layer] += [(*spot(*p), *spot(*q)) for p, q in lines]
            names |= {name: spot(*p) for name, p in blank.names.items()}
        for name, disc in self.rings.items():
            edge = disc.exterior.coords
            rows["CUT"] += [(*p, *q) for p, q in zip(edge, edge[1:])]
            names[name] = disc.centroid.coords[0]
        body = "".join(f'<g id="{layer}" stroke="{ink}">' + "".join(f'<line x1="{a:.3f}" y1="{b:.3f}" x2="{c:.3f}" y2="{d:.3f}"/>' for a, b, c, d in lines) + "</g>"
                       for (layer, lines), ink in zip(rows.items(), ("#e6007e", "#009fe3", "#7f7f7f")))
        body += '<g id="NAMES">' + "".join(f'<circle id="{n}" cx="{x:.2f}" cy="{y:.2f}" r="0.4"/>' for n, (x, y) in names.items()) + "</g>"
        w, h = self.size[0] + 2 * MARGIN, self.size[1] + 2 * MARGIN
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w:g} {h:g}" width="{w:g}mm" height="{h:g}mm" fill="none" '
                f'stroke-width="0.2">{body}</svg>\n')


# ---- how it stands ---------------------------------------------------------------------------------------------------

SLEEVE = {"right": 90, "back": 90, "left": 90, "glue": 90, "floor": 90, "floor-tuck": 90, "dust-left": 90, "dust-right": 90}
TRAY = {"tray-right": 90, "tray-back": 90, "tray-left": 90, "glue-tray": 90, "tray-floor": 90, "tray-floor-tuck": 90, "tray-dust-left": 90,
        "tray-dust-right": 90, "rim": 90, "wall": 90, "glue-wall-left": -90, "glue-wall-right": -90, "lid": 90, "lid-flap": 90}


def away(s):
    """How far away from the reader each disc of the button lies. The flange touches the front of the tray from behind."""
    first = s.tray_front + T
    out = {"flange": first}
    for n in range(s.stem_discs, 0, -1):
        out[f"stem-{n}"] = first - T * (s.stem_discs - n + 1)
    for n in range(s.cap_discs, 0, -1):
        out[f"cap-{n}"] = first - T * (s.stem_discs + s.cap_discs - n + 1)
    return out


def packs(s, place, lid=90, flap=90):
    """Sleeve, tray and the discs of the button, with the button at one place on the road."""
    up = place[1] - s.start[1]
    out = [{"surface": ID, "id": "sleeve", "root": "front", "at": [0, 0, s.high], "across": [1, 0, 0], "down": [0, 0, -1], "folds": dict(SLEEVE)},
           {"surface": ID, "id": "tray", "root": "tray-front", "at": [round(s.wide - s.side - T, 4), s.tray_front, round(s.floor + up, 4)],
            "across": [-1, 0, 0], "down": [0, 0, 1], "folds": {**TRAY, "lid": lid, "lid-flap": flap}}]
    depth = away(s)
    for name in disc_names(s):
        r = (s.flange if name == "flange" else s.stem if name.startswith("stem") else s.cap) / 2
        out.append({"surface": ID, "id": name, "root": name, "at": [round(place[0] + r, 4), depth[name], round(place[1] - r, 4)],
                    "across": [-1, 0, 0], "down": [0, 0, 1]})
    return out


def joints(s):
    """Every glue joint: the two side seams, the two flaps of the second wall, and the pile of the button."""
    pile = [f"cap-{n}" for n in range(1, s.cap_discs + 1)] + [f"stem-{n}" for n in range(1, s.stem_discs + 1)] + ["flange"]
    pairs = [["sleeve:glue", "sleeve:back"], ["tray:glue-tray", "tray:tray-back"], ["tray:glue-wall-left", "tray:tray-left"],
             ["tray:glue-wall-right", "tray:tray-right"]]
    for one, two in zip(pile, pile[1:]):
        small, large = (two, one) if one.startswith("cap") else (one, two)
        pairs.append([f"{small}:{small}", f"{large}:{large}"])
    return pairs


# ---- does it move? ---------------------------------------------------------------------------------------------------

class Broken(Exception):
    """The box does not do what it claims. The message says which claim."""


class Stand:
    """The folded box, read back from the dieline that the die maker gets, not from the numbers above."""

    def __init__(self, spec):
        self.spec, sheet = spec, Sheet(spec)
        with tempfile.TemporaryDirectory() as folder:
            file = Path(folder) / "dieline.svg"
            file.write_text(sheet.svg(), encoding="utf-8")
            self.box = dieline.read(file, "drawn", {"width": sheet.size[0], "height": sheet.size[1]})
        self.start = {p.name: p for pack in packs(spec, spec.start) for p in fold.fold(self.box, pack).values()}
        self.steps = [LineString(way(spec)).interpolate(d) for d in np.linspace(0, LineString(way(spec)).length, ceil(LineString(way(spec)).length / 0.4) + 1)]

    def at(self, name, step):
        """A panel of the tray, lifted as far as the button has climbed."""
        p = self.start[name]
        x, y, z = p.zero
        return replace(p, zero=(x, y, z + step.y - self.spec.start[1]))

    def tray(self):
        return [n for n in self.start if n in TRAY or n == "tray-front"]


def onto(panel, points):
    """Points in space, seen on the sheet of a panel."""
    return [panel.flat(p)[:2] for p in points]


def shadow(panel, other):
    """One panel seen straight on in front of another, on the sheet of the other."""
    return Polygon(onto(other, [panel.at(x, y) for x, y in panel.area.exterior.coords]))


def ring(step, away_, r, count=36):
    return [(step.x + r * cos(2 * pi * n / count), away_, step.y + r * sin(2 * pi * n / count)) for n in range(count)]


def reaches(panel, points):
    """The shortest way from points in space to a panel."""
    best = 1e9
    for p in points:
        x, y, off = panel.flat(p)
        best = min(best, hypot(panel.area.distance(Point(x, y)), off))
    return best


def narrowest_card(card, slot):
    """The width of the narrowest strip of card between two parts of the road: the largest round tool that still fits everywhere."""
    near = slot.convex_hull.buffer(-0.5)
    low, high = 1.0, 20.0
    while high - low > 0.02:
        middle = (low + high) / 2
        opened = card.buffer(-middle / 2, quad_segs=32).buffer(middle / 2 + 0.01, quad_segs=32)
        low, high = (low, middle) if card.difference(opened).intersection(near).area > 0.15 else (middle, high)
    return low


def movement(spec):
    """Drive the button up the whole road and measure. Each row: claim, measured, at least, unit."""
    s, stand = spec, Stand(spec)
    front, tray_front, wall, flap = (stand.start[n] for n in ("front", "tray-front", "wall", "lid-flap"))
    road, slit = Polygon(front.area.interiors[0]), Polygon(tray_front.area.interiors[0])
    depth = away(s)
    stem = Point(0, 0).buffer(s.stem / 2)

    def play(hole, panel_at):
        """The least room between the stem and the edge of a hole, over the whole road. Negative where the stem hits it."""
        rows = []
        for p in stand.steps:
            x, y, _ = panel_at(p).flat((p.x, 0, p.y))
            inside = hole.contains(Point(x, y))
            rows.append((hole.exterior.distance(Point(x, y)) if inside else -hole.exterior.distance(Point(x, y))) - s.stem / 2)
        return min(rows)

    rows = [("stem has room in the road", play(road, lambda p: front), 0.45, "mm"),
            ("stem has room in the slit of the tray", play(slit, lambda p: stand.at("tray-front", p)), 0.45, "mm")]

    covers, cavity, behind = [], [], []
    others = [n for n in stand.tray() if n not in ("tray-front", "wall")]
    for number, p in enumerate(stand.steps):
        x, y, off = stand.at("tray-front", p).flat((p.x, depth["flange"], p.y))
        across = LineString([(x, y - 60), (x, y + 60)]).intersection(slit)
        covers.append(min(s.flange / 2 - abs(y - v) for v in (across.bounds[1], across.bounds[3])) if across.length else -1)
        behind.append(abs(stand.at("wall", p).flat((p.x, depth["flange"], p.y))[2]) - T)
        if number % 5 == 0 or number == len(stand.steps) - 1:
            edge = ring(p, depth["flange"], s.flange / 2)
            cavity.append(min(reaches(stand.at(n, p), edge) for n in others) - T / 2)
    rows += [("flange covers the slit above and below", min(covers), 3, "mm"),
             ("flange stays clear of every other wall of its cavity", min(cavity), 0.5, "mm"),
             ("room behind the flange", min(behind), 0.5, "mm"),
             ("wall behind the slit is wider than the slit all round", wall.area.exterior.distance(shadow_of(slit, tray_front, wall))
              if wall.area.contains(shadow_of(slit, tray_front, wall)) else -1, 3, "mm")]

    line, over = LineString([front.flat((p.x, 0, p.y))[:2] for p in stand.steps]), []
    for d in np.arange(0, line.length, 0.4):
        a, b = line.interpolate(d), line.interpolate(min(d + 0.05, line.length))
        nx, ny = -(b.y - a.y), b.x - a.x
        long = hypot(nx, ny) or 1
        cross = LineString([(a.x - nx / long * 12, a.y - ny / long * 12), (a.x + nx / long * 12, a.y + ny / long * 12)]).intersection(road)
        part = min(getattr(cross, "geoms", [cross]), key=lambda g: g.distance(a))
        over.append(s.cap / 2 - max(a.distance(Point(q)) for q in part.coords))
    rows += [("cap lies over the card on both sides of the road", min(over), 3, "mm")]

    heights = [p.y for p in stand.steps]
    rows += [("lift never goes down on the way up: gentlest slope", min(degrees(atan2(q.y - p.y, p.distance(q))) for p, q in zip(stand.steps, stand.steps[1:])), 0, "degrees"),
             ("lift at the top", heights[-1] - heights[0], 40, "mm")]

    held, reach = [], []
    for p in stand.steps:
        here = stand.at("lid-flap", p)
        low = min(here.at(*q)[2] for q in here.area.exterior.coords)
        held.append(s.high - low)
        reach.append(shadow(here, front).distance(road) if low < s.high else 99)
    last = next(n for n, p in enumerate(stand.steps) if p.y > s.start[1] + 2 * sum(s.turns[:2]) + 2 and p.x <= s.reach[2])
    rows += [("flap is held at the foot", held[0], 20, "mm"), ("flap is still held when the last bend begins", held[last], 5, "mm"),
             ("flap has left the sleeve at the top", -held[-1], 5, "mm"), ("flap stays away from the road", min(reach), 5, "mm")]

    gaps = {"left": (stand.start["tray-left"], stand.start["left"], 0), "right": (stand.start["tray-right"], stand.start["right"], 0),
            "front": (tray_front, front, T), "back": (stand.start["tray-back"], stand.start["back"], T)}
    for name, (inner, outer, between) in gaps.items():
        off = min(abs(outer.flat(inner.at(*q))[2]) for q in inner.area.exterior.coords)
        rows.append((f"tray play, {name}", off - T - between, 1, "mm"))
    rows.append(("flap has room to slip back behind the front", min(abs(front.flat(flap.at(*q))[2]) for q in flap.area.exterior.coords) - T, 0.5, "mm"))
    room = abs(front.flat(tray_front.at(*tray_front.area.exterior.coords[0]))[2]) - T
    rows += [("stem is longer than the two walls and the room between them", s.stem_discs * T - (2 * T + room), 0.5, "mm"),
             ("narrowest card between two bends", narrowest_card(front.area, road), 8, "mm")]

    angle = lambda p, q: abs(degrees(atan2(q[1] - p[1], abs(q[0] - p[0]))))
    points, half = way(s), halfway(s)
    n = min(range(1, len(points) - 1), key=lambda i: hypot(points[i][0] - half[0], points[i][1] - half[1]))
    rows.append(("button rests at the foot, halfway and at the top: 8 degrees less the slope there",
                 8 - max(angle(points[0], points[1]), angle(points[n - 1], points[n + 1]), angle(points[-2], points[-1])), 0, "degrees"))
    return rows


def shadow_of(shape, panel, other):
    return Polygon(onto(other, [panel.at(x, y) for x, y in shape.exterior.coords]))


def failing(rows):
    """The dieline is read on a grid of a hundredth of a millimetre, so a size may come back that much smaller."""
    return [claim for claim, value, least, _ in rows if value < least - dieline.GRID]


# one planted fault for each claim: what is changed, and the claim that must fail
FAULTS = [("stem has room in the road", {"stem": 5.6}),
          ("stem has room in the slit of the tray", {"slit": (24, 60)}),
          ("flange covers the slit above and below", {"flange": 10}),
          ("flange stays clear of every other wall of its cavity", {"flange": 22}),
          ("room behind the flange", {"cavity": 1.4}),
          ("wall behind the slit is wider than the slit all round", {"slit": (7.4, 76.6)}),
          ("cap lies over the card on both sides of the road", {"cap": 11}),
          ("lift never goes down on the way up: gentlest slope", {"dip": 9}),
          ("lift at the top", {"turns": (5, 5, 5)}),
          ("flap is held at the foot", {"clear": 33}),
          ("flap is still held when the last bend begins", {"clear": 14}),
          ("flap has left the sleeve at the top", {"clear": 2}),
          ("flap stays away from the road", {"clear": -20}),
          ("tray play, left", {"side": 0.6}), ("tray play, right", {"side": 0.6}),
          ("tray play, front", {"front": 1.0}), ("tray play, back", {"back": 0.9}),
          ("flap has room to slip back behind the front", {"over": 1.2}),
          ("stem is longer than the two walls and the room between them", {"stem_discs": 5}),
          ("narrowest card between two bends", {"turns": (7.5, 7.25, 6.2)}),
          ("button rests at the foot, halfway and at the top: 8 degrees less the slope there", {"slope": 9})]


def prove(spec):
    """Every check must be able to fail: plant its fault and see that it does."""
    for claim, change in FAULTS:
        if claim not in failing(movement(replace(spec, **change))):
            raise Broken(f"the check '{claim}' did not notice its planted fault {change}")
        yield claim, change


# ---- the picture ----------------------------------------------------------------------------------------------------

PINE, LEAF, BUD, PAPER = "#235142", "#54a44c", "#b6cf4b", "#ffffff"
PITCH, ROW = 2.9, 0.8                # rows of tea, as on the first box
BLEED = 3.6
VERGE = (2.3, 0.7)                   # the printed white beside the slot, at the foot and at the top


def through(points, steps=14):
    """A smooth line through points."""
    pts = [np.array(p, float) for p in points]
    around, out = [2 * pts[0] - pts[1], *pts, 2 * pts[-1] - pts[-2]], []
    for p, q, r, s in zip(around, around[1:], around[2:], around[3:]):
        for t in np.arange(steps) / steps:
            out.append(tuple(.5 * (2 * q + (r - p) * t + (2 * p - 5 * q + 4 * r - s) * t * t + (3 * q - p - 3 * r + s) * t ** 3)))
    return [*out, tuple(pts[-1])]


def ribbon(points, widths):
    """A line that changes its width, as one area."""
    return unary_union([LineString(pair).buffer(w / 2, quad_segs=10) for pair, w in zip(zip(points, points[1:]), widths) if pair[0] != pair[1]])


def parts(shape):
    return [p for p in getattr(shape, "geoms", [shape]) if p.geom_type == "Polygon" and not p.is_empty]


def white_road(s):
    """The road on the sleeve: it comes from the back over the right side, the cut slot runs in its middle, and it goes out over the hill.

    Points are (across the front, up). It only ever gets narrower.
    """
    cut = way(s)
    (x0, z0), (x1, z1) = cut[0], cut[-1]
    before = through([(s.wide + 88, -16), (s.wide + 89, -6), (s.wide + 84, 4), (s.wide + 72, 9.5), (s.wide + 58, 9), (s.wide + 46, 10.5), (s.wide + 36, 14.5), (s.wide + 26, 15.5), (s.wide + 16, 13),
                      (s.wide + 5, 11.5), (x0 + 5, z0), (x0, z0)])
    after = through([(x1, z1), (x1 + 4, z1 + .1), (x1 + 8.6, z1 + .7), (x1 + 11.6, z1 + 2.8), (x1 + 10.4, z1 + 5.2), (x1 + 6.4, z1 + 6.3), (x1 + 3.4, z1 + 7.6), (x1 + 2.6, z1 + 11)])
    wide, narrow = s.slot + 2 * VERGE[0], s.slot + 2 * VERGE[1]
    lengths = lambda pts: np.cumsum([0, *(hypot(q[0] - p[0], q[1] - p[1]) for p, q in zip(pts, pts[1:]))])
    a, b, c = (lengths(p) / lengths(p)[-1] for p in (before, cut, after))
    return unary_union([ribbon(before, 12.5 - (12.5 - wide) * a), ribbon(cut, wide - (wide - narrow) * b), ribbon(after, .9 + (narrow - .9) * (1 - c) ** 1.7)])


# the hills on the sleeve, from far to near: points of the crest (along the four sides, up), the ground, the rows
HILLS = [([(0, 52), (26, 55), (50, 62), (70, 67.2), (90, 67.6), (110, 70), (134, 62.5), (160, 51), (190, 48), (222, 54), (248, 53)], BUD, LEAF),
         ([(0, 42), (24, 48), (48, 54), (70, 53), (96, 45), (124, 38), (150, 40), (178, 43), (206, 37), (238, 33)], LEAF, BUD),
         ([(0, 25), (26, 18), (54, 14), (80, 19), (108, 27), (134, 32), (158, 29), (188, 19), (218, 23), (246, 29)], PINE, LEAF)]


def crest(points, full):
    """A line of hills that meets itself where the box is glued."""
    around = [(x - full, z) for x, z in points[-4:]] + points + [(x + full, z) for x, z in points[:4]]
    return through(around, 24)


def side_hills(s):
    """The tea hills around the sleeve, seen from the side. Every row keeps its distance from the crest and stops only for the road.

    In the sleeve's own drawing: from the edge of the left side, and down from the upper edge.
    """
    full, f = 2 * (s.wide + s.deep) - T, s.deep - T
    page = frame(0, 0, full, s.high + BLEED)
    down = lambda shape: transform(shape, lambda p: np.c_[p[:, 0], s.high - p[:, 1]])
    road = translate(white_road(s), f, 0)
    out = []
    for points, ground, ink in HILLS:
        top = crest(points, full)
        hill = Polygon([*top, (top[-1][0], -60), (top[0][0], -60)])
        rows = []
        for k in range(1, 26):
            line = hill.buffer(-k * PITCH, quad_segs=24)
            line = line.buffer(-8, quad_segs=24).buffer(8 + ROW / 2, quad_segs=24)
            rows.append(line.difference(line.buffer(-ROW)))
        rows = unary_union(rows).intersection(frame(-20, -30, full + 20, 90)).difference(road.buffer(.8)).buffer(-.3).buffer(.3)
        out += [(down(hill).intersection(page), ground), (unary_union([p for p in parts(down(rows).intersection(page)) if p.area > 4.4]), ink)]
    out.append((down(road).intersection(page), PAPER))
    return [(shape.simplify(.008), ink) for shape, ink in out]


# ---- the tray: the same hills seen from above, over the lid and down all four sides

def hills_from_above(s):
    """The program that drew the top of the first box, run at the size of this tray with other hills."""
    wide, deep = s.tray_wide, s.tray_back - s.tray_front
    text = (HERE / "source/hills_from_above.py").read_text(encoding="utf-8")
    for old, new in (("D, W = 48.22, 78.22", f"D, W = {deep}, {wide}"), ("FULL = 252.9", f"FULL = {2 * (deep + wide)}"),
                     ("ND, NW = 161, 261", f"ND, NW = {round(deep / .3)}, {round(wide / .3)}"), ("NB = 150 ", "NB = 200 "),
                     ("TOP + 44", "TOP + 58"), ("PAGE = 130", "PAGE = 145"), ("over=3)", f"over={BLEED})"),
                     ("return Polygon([(a, TOP), (a - 3, c), (a - 3, 10), (b + 3, 10), (b + 3, c), (b, TOP)])",
                      f"return box(a - {BLEED}, 10, b + {BLEED}, TOP)")):
        if text.count(old) != 1:
            raise SystemExit(f"hills_from_above.py has changed: '{old}' is there {text.count(old)} times, not once")
        text = text.replace(old, new)
    m = types.ModuleType("hills_from_above")
    m.__file__ = str(HERE / "source/hills_from_above.py")
    exec(compile(text, "hills_from_above.py", "exec"), m.__dict__)
    return m


def top_hills(s):
    """Shapes in the drawing of hills_from_above: the lid from y = 78 up, the four sides from y = 78 down, left side first."""
    m = hills_from_above(s)
    d, w, top, back, full, ridge = m.D, m.W, m.TOP, m.BACK, m.FULL, m.ridge
    r, e = d + w, 2 * d + w                                              # the corners front/right and right/back
    near, tall = MARK * MARK_SHAPE * MARK_FREE, MARK * MARK_SHAPE     # the free space around the name on the lid, and the line under it: rows stop where it begins
    x, y = d + LID_MARK[0], back - s.over + LID_MARK[1]
    bare = frame(x - near, y - near, x + MARK + near, y + tall + near + 5.5).buffer(.6, join_style="mitre")
    m.BARE = bare
    m.HILLS = [(bare, 7, PINE, LEAF, 3),
               (ridge((d - 14, top + 66), (d + 8, top + 52), (d + 30, top + 36), (d + 52, top + 18), (d + 66, top + 6)), 10, LEAF, BUD, 5),
               (ridge((d + 48, top + 70), (r - 14, top + 50), (r + 4, top + 34), (r + 20, top + 18), (r + 34, top + 6)), 10, BUD, LEAF, 5),
               (ridge((r + 28, top + 62), (e - 4, top + 44), (e + 14, top + 28), (e + 30, top + 12)), 10, LEAF, BUD, 5),
               (ridge((e + 22, top + 64), (e + 42, top + 48), (e + 60, top + 30), (e + 74, top + 12)), 10, BUD, LEAF, 5),
               (ridge((-24, top + 34), (-8, top + 26), (10, top + 14), (22, top + 4)), 9, LEAF, BUD, 4),
               (ridge((-6, top + 62), (12, top + 52), (28, top + 38), (40, top + 26)), 8, PINE, LEAF, 3)]
    m.foot = lambda x: top + s.print_to - 1.2 + 1.2 * np.sin(2 * pi * 3 * np.asarray(x) / full + .6)
    # the road comes out of the white, climbs the front, passes the name on the lid and goes over the far edge
    line = m.curve([(d + 20, top + 60), (d + 23, top + 50), (d + 33, top + 43), (d + 44, top + 37), (d + 41, top + 29), (d + 33, top + 23),
                    (d + 37, top + 15.5), (d + 51, top + 11.5), (d + 64, top + 5), (r - 6, top - 4), (r - 4.8, top - 16), (r - 7, top - 27),
                    (r - 8.6, back + 9), (r - 7, back + 1), (r - 10, back - 8), (r - 17, back - 18), (r - 27, back - 25), (r - 27, back - 36),
                    (r - 20, back - 46), (r - 20, back - 58)], 24)

    def road():
        n = len(line) - 1
        width = [1.9 + 7 * max(0, 1 - 2.6 * t) ** 1.5 + 5 * max(0, (t - .7) / .3) ** 1.6 for t in (np.arange(n) + .5) / n]
        area = ribbon(line, width)
        behind = transform(area.intersection(frame(d, back - 60, r, back + .001)), lambda p: np.c_[e + r - p[:, 0], top + back - p[:, 1]])
        return unary_union([area.intersection(m.LID), area.intersection(frame(d - 5, top - .01, r + 5, top + 70)), behind])

    m.road = road
    return m, m.draw()


def on_tray(s, spot):
    """The hills from above, laid on the panels of the tray where they lie on the sheet. The lid hangs on the back, so its picture is turned."""
    m, drawn = top_hills(s)
    d, w, top, back, full = m.D, m.W, m.TOP, m.BACK, m.FULL
    r, e, deep = d + w, 2 * d + w, s.tray_back - s.tray_front
    end = deep - T + 2 * w + deep                                        # right edge of the back in the tray's own drawing
    sides = unary_union([frame(-20, top - BLEED, d, top + 60), frame(d, top - s.cavity - .6, r, top + 60), frame(r, top - BLEED, e, top + 60),
                         frame(e, top, full + 20, top + 60)])
    lid = frame(d - BLEED, back - s.over, r + BLEED, top + s.flap + BLEED)
    out = []
    for shape, ink in drawn:
        whole = unary_union([translate(shape, k * full) for k in (-1, 0, 1)]) if ink != PINE or len(parts(shape)) else shape
        a = translate(whole.intersection(sides), -T, -top)
        b = affine_transform(whole.intersection(lid), [-1, 0, 0, -1, end + d, top - deep - s.over])
        for piece in (a, b):
            piece = unary_union(parts(piece))
            if not piece.is_empty:
                out.append((spot.area(piece), ink))
    return out


def drawing(file, shapes, size):
    body = "".join(f'<path d="{compose.path_of(shape)}" fill="{ink}"/>' for shape, ink in shapes if not shape.is_empty)
    (HERE / OUT / file).write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {size[0]:g} {size[1]:g}">{body}</svg>\n', encoding="utf-8")


def wheel():
    """The button is a steering wheel: it may turn while it is driven and still looks right."""
    ring_ = Point(0, 0).buffer(5.3, quad_segs=32).difference(Point(0, 0).buffer(3.9, quad_segs=32))
    spokes = unary_union([LineString([(-4.5, -.3), (4.5, -.3)]).buffer(.75, cap_style="flat"), LineString([(0, 0), (0, 4.5)]).buffer(.75, cap_style="flat")])
    hub = Point(0, 0).buffer(1.75, quad_segs=24)
    return translate(unary_union([ring_, spokes, hub]), 6, 6)


# ---- the words -------------------------------------------------------------------------------------------------------

def text(panel, x, y, size, font, ink, lines, **more):
    return {"panel": panel, "kind": "text", "x": round(x, 3), "y": round(y, 3), "size_mm": size, "font": font, "colour": ink, "lines": lines, **more}


FRONT = 13                           # left edge of mark and words
MARK = 58
MARK_SHAPE = 65.444 / 178.38         # height to width of mark/master.svg
MARK_FREE = json.loads((HERE / "brand.json").read_text(encoding="utf-8"))["mark"]["clear_space"]["share_of_height"]
LID_MARK = (5.6, 10)                 # the name on the lid, from its upper left corner on the sheet


def words(s):
    """What stands on each panel, measured from the upper left corner of the panel on the sheet."""
    white, right = {"leaf": "paper", "pine": "paper"}, s.wide - FRONT
    lid_wide, lid_deep = s.tray_wide, s.tray_back - s.tray_front + .6
    items = [{"panel": "front", "kind": "mark", "x": FRONT, "y": 8, "width": MARK},
             text("front", FRONT - .2, 44, 11.6, "display", "pine", ["Trà xanh"], label="product-name"),
             text("front", FRONT, 52.4, 4.4, "text", "black", ["một tôm hai lá"]),
             text("front", right + .5, 52.4, 7.4, "display", "pine", ["50 g"], align="end", label="net-quantity"),
             {"panel": "lid", "kind": "mark", "x": LID_MARK[0], "y": LID_MARK[1], "width": MARK, "recolour": white},
             text("lid", LID_MARK[0] + MARK / 2, LID_MARK[1] + MARK * MARK_SHAPE * (1 + MARK_FREE) + 3.1, 3, "label", "paper", ["Lái nút theo đường để mở"], align="middle"),
             {"panel": "cap-1", "kind": "drawing", "x": (s.cap - 10.6) / 2, "y": (s.cap - 10.6) / 2, "width": 10.6, "file": f"{OUT}/wheel.svg", "turn": 180}]
    y = 18
    for number, line in (("3 g", "cho 150 ml nước"), ("80 °C", "nước sôi để nguội bớt"), ("2 phút", "ủ, rồi rót cạn")):
        items += [text("left", 7, y, 9, "display", "pine", [number]), text("left", 7, y + 4.6, 2.7, "label", "black", [line])]
        y += 15.5
    items += [text("right", 7, 17, 7, "display", "pine", ["Chậm lớn,", "đậm vị."], leading=1.15),
              text("right", 7, 33, 2.7, "label", "black", ["Ở lưng chừng đèo, đêm lạnh", "làm búp trà lớn chậm.", "Búp nhỏ, dày và đậm."], leading=1.5)]
    y = 13
    for label, lines in (("ingredients", ["Thành phần: 100% búp trà xanh"]), ("storage", ["Bảo quản: nơi khô mát, đậy kín sau khi mở"]),
                         ("warnings", ["Cảnh báo: không dùng khi trà ẩm, mốc hoặc có mùi lạ"]), ("made-on", ["Ngày sản xuất: xem ở đáy hộp"]),
                         ("best-before", ["Hạn sử dụng: 18 tháng kể từ ngày sản xuất"]), ("origin", ["Sản xuất tại Việt Nam"]),
                         ("responsible", ["Cơ sở trà Lưng Đèo (tên giả định)", "1 đường Ví Dụ, phường Mẫu, Việt Nam"])):
        items.append(text("back", 9, y, 2.4, "label", "black", lines, label=label, leading=1.5))
        y += 2.4 * 1.5 * len(lines) + 1.7
    items += [text("floor", 9, 11, 3, "label", "paper", ["Ngày sản xuất, số lô"]),
              {"panel": "floor", "kind": "drawing", "x": 9, "y": 13.5, "width": 50, "file": f"{OUT}/date-field.svg"},
              text("floor", 9, 36, 3, "label", "paper", ["Mẫu thử của design-os-brand,", "không phải hàng bán"], leading=1.4)]
    return items


def scene(box, file, shapes, panels, wraps):
    """A picture that already knows its place on the sheet, told in the terms of the layout file."""
    left, top, right, _ = unary_union([shape for shape, _ in shapes]).bounds
    x, y = box.panels[panels[0]].bounds[:2]
    return {"panels": panels, "file": f"{OUT}/{file}", "x": round(left - x, 4), "y": round(top - y, 4), "width": round(right - left, 4),
            **({"wraps": True} if wraps else {})}


# ---- everything into the brand folder --------------------------------------------------------------------------------

def record(spec, sheet):
    """Put this box into brand.json and leave everything else there as it is."""
    data = rec.load(HERE)
    first = compose.find_surface(data, "tea-box")
    surface = {"id": ID, "object": "Hộp Lái lên đèo cho 50 g trà", "material": first["material"], "process": first["process"], "mark_width_mm": MARK,
               "press": first["press"], "dieline": {"generator": "design-os-brand", "style": "drawn",
                                                    "size_mm": {"width": sheet.size[0], "height": sheet.size[1]}, "svg": f"{OUT}/dieline.svg"},
               "label": first["label"], "layout": f"{OUT}/layout.json", "artwork": f"{OUT}/artwork.svg", "poses": f"{OUT}/poses.json"}
    known = [x["id"] for x in data["surfaces"]]
    data["surfaces"] = [surface if x["id"] == ID else x for x in data["surfaces"]] + ([] if ID in known else [surface])
    found = rec.problems(data)
    if found:
        raise SystemExit("; ".join(found))
    rec.save(HERE, data)
    return surface


GREY, EDGES = "#c4c7c1", "#dcd9cf"     # the shadow of the road's edge on the white tray, and cut board


def inside(s, up):
    """How dark the empty foot of the sleeve looks through the road, as a share of black, once the tray has risen above it.

    An estimate: white walls that send back 80% of the light, and the open road as the only window.
    """
    window = slot_of(s).intersection(frame(0, 0, s.wide, s.floor + up)).area
    walls = 2 * s.wide * s.deep + 2 * (s.wide + s.deep) * (s.floor + up)
    share = window / walls
    return round(1 - (share / (1 - 0.8 * (1 - share))) ** (1 / 2.2), 2)


def flats(area, depth, fill, **more):
    """An area on a plane that is parallel to the front, as plain shapes."""
    return [{"points": [[round(x, 3), depth, round(z, 3)] for x, z in p.exterior.coords[:-1]], "fill": fill, "edge": fill, **more}
            for p in parts(area) if p.area > .02]


def road_edges(s, up):
    """What gives the slot its depth: the shadow of its edge on the tray, and the thickness of the board seen from the right and above."""
    slot = slot_of(s)
    tray = frame(0, s.floor + up, s.wide, s.high)
    slit = translate(slit_of(s), 0, up)
    fall = slot.difference(translate(slot, -.37, -.98)).intersection(tray).difference(slit)
    return flats(fall.buffer(-.02), s.tray_front - T / 2 - .1, GREY) + flats(translate(slot, -.31, -.24).difference(slot).buffer(-.02), T / 2, EDGES)


def cap_edge(s, place):
    """The edge of the button, which the discs alone do not show."""
    depth, r, out = away(s), s.cap / 2, []
    near, far, count = depth["cap-1"], depth[f"cap-{s.cap_discs}"] + T / 2, 48
    for n in range(count):
        a, b = 2 * pi * n / count, 2 * pi * (n + 1) / count
        if cos(a + pi / count) * .49 + sin(a + pi / count) * .375 > .02:
            p, q = ((place[0] + r * cos(t), place[1] + r * sin(t)) for t in (a, b))
            out.append({"points": [[p[0], near, p[1]], [q[0], near, q[1]], [q[0], far, q[1]], [p[0], far, p[1]]], "fill": EDGES, "edge": EDGES,
                        "shade": round(.3 * (1 - sin(a)) / 2, 3)})
    return out


def pouch(s, up):
    """A plain pouch with the tea: its sealed top stands up when the lid is gone."""
    x0, x1, y0, y1 = s.side + T + 5, s.wide - s.side - T - 5, s.tray_front + s.cavity + 2, s.tray_back - 3
    z, ridge = s.lid + up, (y0 + y1) / 2
    low, high = z - 14, z + 9
    white, side = {"fill": "paper", "edge": "leaf"}, {"fill": "paper", "edge": "leaf", "shade": .12}
    return [{"points": [[x0, y0, low], [x1, y0, low], [x1 - 2, ridge, high], [x0 + 2, ridge, high]], **white},
            {"points": [[x1, y0, low], [x1, y1, low], [x1 - 2, ridge, high]], **side},
            {"points": [[x0 + 2, ridge, high], [x1 - 2, ridge, high], [x1 - 2, ridge, high + 13], [x0 + 2, ridge, high + 13]], **white},
            {"points": [[x0 + 2, ridge - .1, high + 3], [x1 - 2, ridge - .1, high + 3], [x1 - 2, ridge - .1, high + 3.7], [x0 + 2, ridge - .1, high + 3.7]],
             "fill": "leaf", "edge": "leaf"}]


def positions(s):
    """Closed, halfway, open at the top, and closed from behind. `shades` says how dark it is where the light only comes through the road."""
    half, top, rows = halfway(s), way(s)[-1], []
    for name, place, more, turn in (("Đóng", s.start, {}, None), ("Lưng đèo", half, {}, None), ("Lên tới đỉnh", top, {"lid": -24, "flap": 38}, None),
                                    ("Mặt sau", s.start, {}, 212)):
        up, both = place[1] - s.start[1], packs(s, place, **more)
        if up:
            dark = inside(s, up)
            both[0]["shades"] = {n: dark for n in ("back", "left", "glue", "floor", "floor-tuck", "dust-left", "dust-right")}
        if turn is None:
            both[1]["shades"] = {"tray-front": .04, "wall": .1} if more else {"tray-front": .04, "wall": .1, "tray-left": .6, "tray-back": .6, "glue-tray": .6}
        shapes = [] if turn else road_edges(s, up) + cap_edge(s, place)
        rows.append({"name": name, "packs": both, "glued": joints(s), "shapes": shapes + (pouch(s, up) if more else []), **({"turn": turn} if turn else {})})
    return rows


def save(name, value):
    (HERE / OUT / name).write_text(json.dumps(value, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def draw(spec):
    sheet = Sheet(spec)
    (HERE / OUT).mkdir(exist_ok=True)
    (HERE / OUT / "dieline.svg").write_text(sheet.svg(), encoding="utf-8")
    surface = record(spec, sheet)
    box = dieline.read(HERE / OUT / "dieline.svg", "drawn", surface["dieline"]["size_mm"])
    page = box.view_box[2:]
    around = side_hills(spec)
    top = on_tray(spec, sheet.at_tray)
    drawing("hills-around.svg", around, (2 * (spec.wide + spec.deep), spec.high + BLEED))
    drawing("hills-above.svg", top, page)
    drawing("wheel.svg", [(wheel(), PAPER)], (12, 12))
    drawing("date-field.svg", [(frame(1.5, 1.5, 48.5, 11.5).buffer(1.5), PAPER)], (50, 13))
    body, tray = ["left", "front", "right", "back"], ["tray-left", "tray-front", "tray-right", "tray-back", "lid", "lid-flap", "rim"]
    x, y = sheet.at_sleeve(0, 0)
    placed = [(translate(shape, x, y), ink) for shape, ink in around]
    save("layout.json", {"floods": [{"panels": body, "colour": "paper"}, {"panels": ["floor", "floor-tuck", "dust-left", "dust-right", "cap-1"], "colour": "pine"}],
                         "scenes": [scene(box, "hills-around.svg", placed, body, True), scene(box, "hills-above.svg", top, tray, False)], "items": words(spec)})
    save("poses.json", {"poses": positions(spec)})
    compose.write(HERE, ID)
    return box


def road_sees(spec, box, slip=0.0):
    """How near the finished print on the front of the tray comes to anything the road uncovers, at any height of the tray.

    `slip` moves the print down, to prove that the check can fail.
    """
    front, tray = (next(p for p in fold.fold(box, pack).values() if p.name == name) for pack, name in zip(packs(spec, spec.start), ("front", "tray-front")))
    ink = Polygon()
    surface = compose.find_surface(rec.load(HERE), ID)
    for shape in artwork.load(HERE, surface).grounds:
        ink = ink.difference(shape.area) if shape.fill == PAPER else ink.union(shape.area)
    ink = translate(ink.intersection(tray.area), 0, -slip)                # the tray lies upside down on the sheet
    road, least = Polygon(front.area.interiors[0]), 99.0
    for up in np.arange(0, lift(spec) + .4, .4):
        x, y, z = tray.zero
        least = min(least, shadow_of(road, front, replace(tray, zero=(x, y, z + up))).distance(ink))
    return least


def measures(s, sheet, box, rows, near):
    """The sizes that matter, each with its unit."""
    grams = {name: sum(box.panels[n].area for n in names) * 375 / 1e6 for name, names in
             (("sleeve", ["front", *SLEEVE]), ("tray", ["tray-front", *TRAY]), ("button", disc_names(s)))}
    wide = s.tray_wide - 3 * T
    deep = s.tray_back - s.tray_front - s.cavity - 2 * T
    high = s.lid - s.floor - 1.25
    load = (50 + 6 + grams["tray"] + grams["button"]) / 1000 * 9.81
    engaged, lever, road = s.high - s.floor - lift(s), (s.tray_back - s.tray_front) / 2, LineString(way(s))
    half = halfway(s)
    value = lambda number, unit, note=None: {"value": round(number, 2), "unit": unit, **({"note": note} if note else {})}
    fits = lambda w, h: int((700 - 10 + APART) // (w + APART)) * int((500 - 12 + APART) // (h + APART))
    w, h = sheet.size[0] + 7, sheet.size[1] + 7
    return {
        "sleeve": {"width": value(s.wide, "mm"), "depth": value(s.deep, "mm"), "height": value(s.high, "mm")},
        "inside_the_tray": {"width": value(wide, "mm"), "depth": value(deep, "mm"), "height": value(high, "mm"),
                            "volume": value(wide * deep * high / 1000, "ml"),
                            "filled_by_50_g": value(300 / (wide * deep * high / 1000) * 100, "%", "300 ml for 50 g is a design figure, not a measurement of this tea")},
        "road": {"length": value(road.length, "mm"), "cut_width": value(s.slot, "mm"), "bends": value(len(s.turns), "bends"),
                 "white_at_the_foot": value(s.slot + 2 * VERGE[0], "mm"), "white_at_the_top": value(s.slot + 2 * VERGE[1], "mm")},
        "tray_rises": {"halfway": value(half[1] - s.start[1], "mm"), "top": value(lift(s), "mm"), "halfway_on_the_road": value(100 * road.project(Point(half)) / road.length, "%")},
        "lid_flap": {"length": value(s.flap, "mm"), "held_closed": value(s.flap - s.lid + s.high, "mm"), "held_halfway": value(s.flap - s.lid + s.high - half[1] + s.start[1], "mm"),
                     "clear_of_the_sleeve_at_the_top": value(s.clear, "mm")},
        "button": {"cap": value(s.cap, "mm"), "stem": value(s.stem, "mm"), "stem_length": value(s.stem_discs * T, "mm"), "flange": value(s.flange, "mm"),
                   "discs": value(len(disc_names(s)), "pieces")},
        "pieces_in_the_pack": value(2 + len(disc_names(s)) + 1, "pieces", "sleeve, tray, the discs of the button, and the pouch; glued up, the hand feels one box and one pouch"),
        "movement": [{"claim": claim, "at_least": least, **value(number, unit)} for claim, number, least, unit in rows],
        "print_on_the_tray_to_what_the_road_uncovers": value(near, "mm"),
        "weight": {**{name: value(g, "g") for name, g in grams.items()}, "lifted_by_the_finger": value(load, "N", "tea, 6 g for the pouch, tray and button; straight up, before friction")},
        "binding": value(2 * .4 * lever / engaged, "share", "2 x friction 0.4 x lever / engaged length at the top; a drawer jams at 1"),
        "light_in_the_empty_foot": {"halfway": value(100 * (1 - inside(s, half[1] - s.start[1])) ** 2.2, "% of white outside", "an estimate"),
                                    "top": value(100 * (1 - inside(s, lift(s))) ** 2.2, "% of white outside", "an estimate")},
        "sheet": {"width": value(sheet.size[0], "mm"), "height": value(sheet.size[1], "mm"),
                  "boxes_on_500_x_700": value(fits(w, h), "boxes", "with 3.5 mm bleed all round and 12 mm for the grippers"),
                  "board_used": value(100 * sum(p.area for p in box.panels.values()) / (sheet.size[0] * sheet.size[1]), "% of the bounding size")}}


def main():
    spec = Spec()
    rows = movement(spec)
    for claim, value, least, unit in rows:
        print(f"{'FAIL' if claim in failing(rows) else 'ok  '} {claim}: {value:.2f} {unit}, at least {least:g}")
    if failing(rows):
        raise Broken("; ".join(failing(rows)))
    for claim, change in prove(spec):
        print("planted", change, "->", claim, "fails as it should")
    box = draw(spec)
    near = road_sees(spec, box)
    print(f"{'ok  ' if near >= 3 else 'FAIL'} the road uncovers only the white part of the tray: print stays {near:.2f} mm away, at least 3")
    if near < 3:
        raise Broken("the road shows the print of the tray")
    if road_sees(spec, box, 12) >= 3:
        raise Broken("the check of what the road uncovers did not notice a print that lies 12 mm lower")
    print("planted a print 12 mm lower -> the road shows it, as it should")
    save("numbers.json", measures(spec, Sheet(spec), box, rows, near))


if __name__ == "__main__":
    main()
