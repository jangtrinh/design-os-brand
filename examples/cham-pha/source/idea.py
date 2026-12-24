"""Bẻ Mảnh, an idea outside the range: a light tray of smooth pressed fibre that breaks into eight pieces of salt, with clear lids, two red ones, and a paper band.
This writes only what its one picture is built from: no drawing for a maker and no print file. Millimetres, heights from the table.

    python source/idea.py            writes y-tuong/geometry.json
    python source/idea.py --prove    plants one fault per check and shows that each is caught
"""
import json
import math
import sys

from shapely import affinity
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import polylabel, unary_union
from shapely.prepared import prep

from chip import CELLS, beyond, ring, rounded
from design_os_brand import svg as drawing
from sheet import BRAND, INK, MARK_BOX, RED, WHITE, letters, proven, save

LOOSE, REDS = 0, (7, 1)                       # the piece that has been snapped off; the pieces under a red lid
EDGE, TAB, TABW = 5.5, 15.0, 18.0             # from a break to its well; the corner that is lifted: its length and its width, both at least
VOL = 15 / 0.9 / 0.85                         # ml: 15 g at 0.9 g/ml is 85 % of the well
SKIRT, ROUND, GROOVE, SHEET = 2.6, 2.4, 1.7, 1.0          # how far the skirt stands out, the soft shoulder over it, half the width of a groove; the fibre itself
AXIS, WIDE, AT = 85.4, 54.0, (-16.0, -40.0)   # the band: its way in degrees, its width, a place on its middle
REST = [i for i in range(8) if i != LOOSE]
smooth = lambda t: max(0.0, min(1.0, t)) ** 2 * (3 - 2 * max(0.0, min(1.0, t)))
section = lambda deep: deep * math.tan(math.radians(10)) + 3.2          # a wall at 10 degrees with a soft lip and floor


def corners(c):
    """(tip, middle line, half angle, shorter side beside it) of every corner of a piece"""
    p = list(c.exterior.coords)[:-1]
    for i, q in enumerate(p):
        a, b = p[i - 1], p[(i + 1) % len(p)]
        la, lb = math.dist(q, a), math.dist(q, b)
        u, v = ((a[0] - q[0]) / la, (a[1] - q[1]) / la), ((b[0] - q[0]) / lb, (b[1] - q[1]) / lb)
        n = math.hypot(u[0] + v[0], u[1] + v[1])
        yield q, ((u[0] + v[0]) / n, (u[1] + v[1]) / n), math.acos(max(-1, min(1, u[0] * v[0] + u[1] * v[1]))) / 2, min(la, lb)


def fit(c):
    """the widest well a piece can hold when one of its corners is kept free to lift the lid"""
    best, soft = None, lambda g: g.buffer(-3, join_style=2).buffer(3, quad_segs=3)
    for tip, way, half, side in corners(c):
        long = max(TAB, TABW / 2 / math.tan(half))
        if math.degrees(half) > 62 or long / math.cos(half) > 0.72 * side:
            continue
        well = soft(c.buffer(-EDGE, join_style=2)).intersection(beyond(tip, way, long + EDGE))
        well = soft(well) if well.geom_type == "Polygon" else well
        if well.geom_type == "Polygon" and not well.is_empty and (best is None or well.area > best[0].area):
            best = well, tip, way
    return best


def volume(well, deep):
    return sum(well.buffer(-section(deep) * (k + 0.5) / 40).area * deep * (smooth((k + 1) / 40) - smooth(k / 40)) for k in range(40)) / 1000


def depth(well):
    low, high = 8, 26
    for _ in range(24):
        d = (low + high) / 2
        low, high = (d, high) if volume(well, d) < VOL else (low, d)
    return d


FITS = [fit(c) for c in CELLS]
WELLS = [(w, depth(w)) for w in (rounded(f[0].buffer(1.2), 6) for f in FITS)]
TOP = max(d for _, d in WELLS) + 2.6


def shared(a, b):
    """the side that two neighbours have in common"""
    got = a.buffer(0.05).intersection(b.boundary)
    return [g for g in getattr(got, "geoms", [got]) if g.length > 4]


def join(shapes):
    return unary_union([s.buffer(0.4, join_style=2) for s in shapes]).buffer(-0.4, join_style=2)


SIDES = {(i, j): shared(CELLS[i], CELLS[j]) for i in range(8) for j in range(i + 1, 8)}
OUTER = rounded(join(CELLS).buffer(SKIRT, join_style=2), 6)


def body(cells):
    """the outline of some pieces that hang together: a skirt outside, a straight snapped edge towards the rest"""
    own, others = join([CELLS[i] for i in cells]), unary_union([CELLS[i] for i in range(8) if i not in cells])
    shape = OUTER.intersection(own.buffer(SKIRT + 6, join_style=2)).difference(others.buffer(SKIRT * 3, join_style=2).difference(own))
    return rounded(max(getattr(shape, "geoms", [shape]), key=lambda g: g.area), 2.2)          # snapped fibre never keeps a needle point


def height(cells):
    grooves = unary_union([s for (i, j), parts in SIDES.items() for s in parts if i in cells or j in cells])

    def z(x, y):
        p, out, fall = Point(x, y), TOP, 0.0
        for well, deep in (WELLS[i] for i in cells):
            if well.contains(p):
                out -= deep * smooth(p.distance(well.exterior) / section(deep))
        edge, line = p.distance(OUTER.exterior), p.distance(grooves)
        if edge < SKIRT:
            fall = ROUND * 0.7 + (TOP - ROUND * 0.7 - 0.3) * (1 - edge / SKIRT) ** 1.15
        elif edge < SKIRT + ROUND:
            fall = ROUND * 0.7 * (1 - (edge - SKIRT) / ROUND) ** 2
        return max(0.3, out - max(fall, 0.95 * (1 - line / GROOVE) if line < GROOVE else 0))
    return z


def dense(points, step):
    out = []
    for a, b in zip(points, points[1:] + points[:1]):
        n = max(1, round(math.dist(a, b) / step))
        out += [(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n) for k in range(n)]
    return out


def sheet(shape, high, step, lines):
    """a flat shape as rings, lines that its faces keep to, and a grid of points between them, each with its height"""
    put = lambda p: [round(p[0], 2), round(p[1], 2), round(high(p[0], p[1]), 2)]
    rows = lambda rings: [dense(list(r.coords)[:-1], step) for r in rings]
    rings, marks = rows([shape.exterior, *shape.interiors]), rows([g.exterior for g in lines])
    free = prep(shape.buffer(-step * 0.45).difference(unary_union([g.exterior.buffer(step * 0.45) for g in lines])))
    x0, y0, x1, y1 = shape.bounds
    inner = [(x0 + (step / 2 if row % 2 else 0) + k * step, y0 + row * step * 0.87) for row in range(int((y1 - y0) / step / 0.87) + 1) for k in range(int((x1 - x0) / step) + 1)]
    return {"rings": [[put(p) for p in r] for r in rings], "lines": [[put(p) for p in r] for r in marks], "points": [put(p) for p in inner if free.contains(Point(p))]}


def tray(cells):
    """the mesh follows every edge, so the edges come out straight; no two lines meet"""
    shape, polygons = body(cells), lambda g: [q for q in getattr(g, "geoms", [g]) if q.geom_type == "Polygon" and q.area > 20]
    lines = [WELLS[i][0].buffer(-section(WELLS[i][1]) * k) for i in cells for k in (0, 0.12, 0.3, 0.5, 0.7, 0.88)]
    for n, v in enumerate((0.7, 1.7, SKIRT, SKIRT + ROUND * 0.5, SKIRT + ROUND)):
        lines += polygons(OUTER.buffer(-v).intersection(shape.buffer(-0.5 - 0.3 * n)))
    cuts = unary_union([s for (i, j), parts in SIDES.items() for s in parts if i in cells and j in cells])
    for wide in (GROOVE, 0.25) if len(cells) > 1 else ():
        for q in polygons(cuts.buffer(wide, cap_style="flat").intersection(OUTER.buffer(-SKIRT - ROUND - 0.5)).intersection(shape.buffer(-2.4))):
            lines += [q, *[Polygon(r) for r in q.interiors]]
    return sheet(shape, height(cells), 1.0, lines)


def lid(i, free=GROOVE + 0.7):
    """a lid on the flat round the well, with a corner to lift; it stays `free` mm away from every break"""
    _, (x, y), (dx, dy) = FITS[i]
    return rounded(WELLS[i][0].buffer(3.6).union(Point(x + dx * 9, y + dy * 9).buffer(5)).convex_hull.intersection(CELLS[i].buffer(-free)), 3)


def band():
    """the band over the tray: its two ends on 41 lines across it, the way it runs, and the ground of its top"""
    way = math.cos(math.radians(AXIS)), math.sin(math.radians(AXIS))
    side, outer, rows = (way[1], -way[0]), OUTER.buffer(0.45), []
    for k in range(41):
        x, y = (AT[n] + side[n] * (k / 40 - 0.5) * WIDE for n in (0, 1))
        cut = sorted(outer.intersection(LineString([(x - way[0] * 300, y - way[1] * 300), (x + way[0] * 300, y + way[1] * 300)])).coords, key=lambda p: p[0] * way[0] + p[1] * way[1])
        rows.append([[round(v, 3) for v in cut[0]], [round(v, 3) for v in cut[-1]]])
    return rows, way, Polygon([*[r[0] for r in rows], *[r[1] for r in rows[::-1]]])


def outlines(g, colour):
    return [{"ring": ring(p), "holes": [ring(Polygon(h)) for h in p.interiors], "colour": colour} for p in getattr(g, "geoms", [g])]


def words(text, size, x, y, colour):
    """a line of type with its middle at x and its foot on y"""
    g = letters(text, size)
    return outlines(affinity.translate(affinity.scale(g, 1, -1, origin=(0, 0)), x - (g.bounds[0] + g.bounds[2]) / 2, y), colour)


def name(wide, x, y):
    """the mark of the brand with its middle at x, y"""
    k, out = wide / MARK_BOX[2], []
    for s in drawing.read_text((BRAND / "mark/master.svg").read_text(encoding="utf-8")).shapes:
        out += outlines(affinity.affine_transform(s.area, [k, 0, 0, -k, x - (MARK_BOX[0] + MARK_BOX[2] / 2) * k, y + (MARK_BOX[1] + MARK_BOX[3] / 2) * k]), s.fill)
    return out


def write(folder):
    rows, way, face = band()
    c, q = face.centroid, polylabel(CELLS[REDS[0]].buffer(-5), 0.5)
    printed = [*name(45, c.x + 1.2, c.y + 9.5), *words("Muối ớt giã", 8.0, c.x + 0.6, c.y - 12.0, INK), *words("8 mảnh × 15 g", 5.6, c.x + 0.6, c.y - 24.0, INK)]
    number = [*words("24%", 14.4, q.x, q.y - 0.2, WHITE), *words("ớt", 10.7, q.x, q.y - 10.1, WHITE)]
    save(folder / "geometry.json", json.dumps({
        "top": round(TOP, 3), "sheet": SHEET, "main": tray(REST), "piece": tray([LOOSE]), "loose": LOOSE, "reds": list(REDS), "lids": [ring(lid(i)) for i in range(8)],
        "wells": [ring(w.buffer(-section(d) * 0.2)) for w, d in WELLS], "deeps": [round(d, 3) for _, d in WELLS],
        "band": {"rows": rows, "way": way, "print": printed}, "number": number}) + "\n")
    print("depths", [round(d, 1) for _, d in WELLS], "top", round(TOP, 1), "size", [round(b - a) for a, b in zip(OUTER.bounds[:2], OUTER.bounds[2:])], "red", RED)


def prove():
    holds = lambda less: all(volume(w, d - less) * 0.9 * 0.85 >= 14.9 for w, d in WELLS)
    apart = lambda free: min(lid(i, free).distance(lid(j, free)) for i in range(8) for j in range(i)) >= 2 * GROOVE
    return proven([("every well holds 15 g when it is 85 % full", holds(0), holds(2)), ("no lid reaches a groove, so every break stays free", apart(GROOVE + 0.7), apart(GROOVE - 1.2)),
                   ("two red lids stand for 24 %: 12 % each", len(REDS) * 12 == 24, len(REDS[:1]) * 12 == 24)])


if __name__ == "__main__":
    if "--prove" in sys.argv:
        raise SystemExit(0 if prove() else 1)
    write(BRAND / "y-tuong")
