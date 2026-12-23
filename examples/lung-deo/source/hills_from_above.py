"""The top of the Lung Deo tea box: the tea hills of its foot, seen from the air.

Every hill is a ridge that climbs to the right, like the name on the box. Its rows run beside its edge at one
spacing, as rows are planted along the contour. Where two rows drift apart a short row starts and stops.
All distances are measured along the folded skin of the box, so rows and road pass over the edges of the lid.

Run from the repository root: PYTHONPATH=src uv run python examples/lung-deo/source/hills_from_above.py"""

from math import pi
from pathlib import Path

import numpy as np
import shapely
from shapely import distance, points
from shapely.affinity import scale, translate
from shapely.geometry import LineString, Polygon, box
from shapely.ops import polygonize, unary_union

from design_os_brand import compose

PINE, LEAF, BUD, PAPER = "#235142", "#54a44c", "#b6cf4b", "#ffffff"   # the four colours of the foot, no new ink
PITCH, ROW = 2.7, 0.8                                                 # row spacing and width, as at the foot
ROUND, EASE = 900, 380                                                # how far the hills and the rows are rounded

D, W = 48.22, 78.22          # depth and width of the box
FULL = 252.9
PAGE = 130                    # how far down the drawing goes
TOP, BACK = 78.0, 78.0 - D   # the top edge of the sides; the back edge of the lid
ND, NW = 161, 261            # cells across the depth and the width
H = D / ND
NB = 150                     # rows of cells down the band (45 mm)
NX = 2 * (ND + NW)

band = np.arange(NB * NX).reshape(NB, NX)
lid = NB * NX + np.arange(ND * NW).reshape(ND, NW)      # row 0 is the back edge
N = NB * NX + ND * NW


def _links():
    n, s, e, w = (np.arange(N) for _ in range(4))
    w[band] = np.roll(band, 1, 1); e[band] = np.roll(band, -1, 1)
    n[band[1:]] = band[:-1]; s[band[:-1]] = band[1:]
    n[lid[1:]] = lid[:-1]; s[lid[:-1]] = lid[1:]
    w[lid[:, 1:]] = lid[:, :-1]; e[lid[:, :-1]] = lid[:, 1:]
    left, front, right, back = band[0, :ND], band[0, ND:ND + NW], band[0, ND + NW:2 * ND + NW], band[0, 2 * ND + NW:]
    n[front] = lid[-1]; s[lid[-1]] = front
    n[left] = lid[:, 0]; w[lid[:, 0]] = left                       # left side runs back to front
    n[right] = lid[::-1, -1]; e[lid[::-1, -1]] = right             # right side runs front to back
    n[back] = lid[0, ::-1]; n[lid[0, ::-1]] = back
    return n, s, e, w


NN, SS, EE, WW = _links()
_x = np.empty(N); _y = np.empty(N)
_x[band] = ((np.arange(NX) + .5) * FULL / NX)[None]; _y[band] = (TOP + (np.arange(NB) + .5) * H)[:, None]
_x[lid] = (D + (np.arange(NW) + .5) * W / NW)[None]; _y[lid] = (BACK + (np.arange(ND) + .5) * H)[:, None]
X, Y = _x, _y


def far(*shapes, reach=170):
    """Distance along the skin from shapes given in drawing millimetres (0 inside them)."""
    u = np.full(N, 1e6)
    for shape in shapes:
        for shift in (-FULL, 0, FULL):
            d = distance(points(X + shift, Y), shape)
            u = np.where((d < 1.2) & (d < u), d, u)
    fixed = u < 1e5
    for _ in range(int(reach / H * 1.15)):
        a, b = np.minimum(u[EE], u[WW]), np.minimum(u[NN], u[SS])
        lo, gap = np.minimum(a, b), np.abs(a - b)
        new = np.where(gap >= H, lo + H, (a + b + np.sqrt(np.maximum(2 * H * H - gap * gap, 0))) / 2)
        new = np.where(fixed, u, np.minimum(u, new))
        if np.abs(new - u).max() < 1e-4:
            break
        u = new
    return u


def calm(u, times):
    """Even out creases, on the skin itself."""
    for _ in range(times):
        u = u + (u[NN] + u[SS] + u[EE] + u[WW] - 4 * u) / 8
    return u


def softmin(fields, k):
    f = np.array(fields); m = f.min(0)
    return m - k * np.log(np.exp(-(f - m) / k).sum(0))


def slope(u):
    return np.hypot(u[EE] - u[WW], u[NN] - u[SS]) / (2 * H)


# charts: a grid of samples with its drawing coordinates, and the part of the drawing it speaks for
PAD = 12


def _lid():
    # the lid, its tuck and their bleed; beside the lid the bleed is only as wide as the slit next to the flap
    a, b, c = D, D + W, TOP - 38.6
    return Polygon([(a, TOP), (a - 3, c), (a - 3, 10), (b + 3, 10), (b + 3, c), (b, TOP)])


LID = _lid()


def charts():
    cols = np.arange(-PAD, NX + PAD) % NX
    a = np.vstack([np.full((1, len(cols)), -1), band[:, cols]])
    row = np.empty(NX, int); row[:] = NN[band[0]]; a[0] = row[cols]
    ax = (np.arange(-PAD, NX + PAD) + .5) * FULL / NX; ay = TOP + (np.arange(-1, NB) + .5) * H
    up = 68                                                         # cells drawn past the back edge of the lid
    b = np.full((ND + up + 1, NW + 2 * PAD), -1)
    b[up:up + ND, PAD:PAD + NW] = lid
    left, right, back = band[:, :ND], band[:, ND + NW:2 * ND + NW], band[:, 2 * ND + NW:]
    b[up:up + ND, :PAD] = left[:PAD][::-1].T
    b[up:up + ND, PAD + NW:] = right[:PAD].T[::-1]
    b[:up, PAD:PAD + NW] = back[:up, ::-1][::-1]
    b[up + ND, PAD:PAD + NW] = band[0, ND:ND + NW]
    b[:up, :PAD] = b[up:up + 1, :PAD]; b[:up, PAD + NW:] = b[up:up + 1, PAD + NW:]
    b[up + ND, :PAD] = b[up + ND - 1, :PAD]; b[up + ND, PAD + NW:] = b[up + ND - 1, PAD + NW:]
    bx = D + (np.arange(-PAD, NW + PAD) + .5) * W / NW; by = BACK + (np.arange(-up, ND + 1) + .5) * H
    return (a, ax, ay, box(-3, TOP, FULL + 3, TOP + 44)), (b, bx, by, LID)


CHARTS = charts()


def isolines(z, xs, ys, level):
    """Marching squares, joined into long lines."""
    z = z - level
    z = np.where(np.abs(z) < 1e-9, 1e-9, z)
    p = z > 0
    code = p[:-1, :-1] * 1 + p[:-1, 1:] * 2 + p[1:, 1:] * 4 + p[1:, :-1] * 8
    segs = []
    pairs = {1: "WN", 2: "NE", 3: "WE", 4: "ES", 6: "NS", 7: "WS", 8: "SW", 9: "SN", 11: "SE", 12: "EW", 13: "EN", 14: "NW",
             5: "WNES", 10: "NESW"}
    for i, j in zip(*np.nonzero((code > 0) & (code < 15))):
        def at(side):
            if side == "N": a, b = z[i, j], z[i, j + 1]; return (("h", i, j), xs[j] + (xs[j + 1] - xs[j]) * a / (a - b), ys[i])
            if side == "S": a, b = z[i + 1, j], z[i + 1, j + 1]; return (("h", i + 1, j), xs[j] + (xs[j + 1] - xs[j]) * a / (a - b), ys[i + 1])
            if side == "W": a, b = z[i, j], z[i + 1, j]; return (("v", i, j), xs[j], ys[i] + (ys[i + 1] - ys[i]) * a / (a - b))
            a, b = z[i, j + 1], z[i + 1, j + 1]; return (("v", i, j + 1), xs[j + 1], ys[i] + (ys[i + 1] - ys[i]) * a / (a - b))
        c = pairs[int(code[i, j])]
        for k in range(0, len(c), 2):
            segs.append((at(c[k]), at(c[k + 1])))
    where, nexts = {}, {}
    for a, b in segs:
        where[a[0]], where[b[0]] = a[1:], b[1:]
        nexts.setdefault(a[0], []).append(b[0]); nexts.setdefault(b[0], []).append(a[0])
    out, seen = [], set()
    for start in sorted(nexts, key=lambda k: len(nexts[k])):
        if start in seen:
            continue
        chain, here = [start], start; seen.add(start)
        while True:
            step = [n for n in nexts[here] if n not in seen]
            if not step:
                break
            here = step[0]; seen.add(here); chain.append(here)
        if len(nexts[start]) == 2 and start in nexts[here] and len(chain) > 2:
            chain.append(start)
        if len(chain) > 1:
            out.append(LineString([where[k] for k in chain]))
    return out


def lines(u, level):
    """All lines of one height, cut to the part of the drawing each chart speaks for."""
    found = []
    for index, xs, ys, part in CHARTS:
        for line in isolines(u[index], xs, ys, level):
            cut = line.intersection(part)
            found += [g for g in getattr(cut, "geoms", [cut]) if g.geom_type == "LineString" and g.length > 0]
    return found


def pick(u, x, y):
    """The value of a field at drawing points."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    tuck = y < BACK                                                 # the tuck carries on what the back begins
    x, y = np.where(tuck, FULL + D - x, x) % FULL, np.where(tuck, TOP + BACK - y, y)
    on_band = y >= TOP
    i = np.clip(((y - TOP) / H).astype(int), 0, NB - 1); j = np.clip((x / FULL * NX).astype(int), 0, NX - 1)
    k = np.clip(((y - BACK) / H).astype(int), 0, ND - 1); m = np.clip(((x - D) / W * NW).astype(int), 0, NW - 1)
    return np.where(on_band, u[band[i, j]], u[lid[k, m]])


def inside(u, level):
    """The area where a field is below a level."""
    parts = []
    for index, xs, ys, part in CHARTS:
        z = u[index]
        cut = [line.intersection(part) for line in isolines(z, xs, ys, level)]
        net = unary_union([part.boundary, *cut])
        for piece in polygonize(net):
            q = piece.representative_point()
            j = np.clip(np.searchsorted(xs, q.x), 1, len(xs) - 1); i = np.clip(np.searchsorted(ys, q.y), 1, len(ys) - 1)
            fx = (q.x - xs[j - 1]) / (xs[j] - xs[j - 1]); fy = (q.y - ys[i - 1]) / (ys[i] - ys[i - 1])
            v = (z[i - 1, j - 1] * (1 - fx) + z[i - 1, j] * fx) * (1 - fy) + (z[i, j - 1] * (1 - fx) + z[i, j] * fx) * fy
            if v < level:
                parts.append(piece.buffer(1e-4))
    return unary_union(parts)


def even(m, reach=22):
    """The same outline, with true distances inside it, so rows keep one spacing. Negative inside."""
    near = m / np.maximum(slope(m), .15)
    fixed = np.abs(near) < 1.0
    u = np.where(fixed, -near, np.where(m > 0, -1.0, 1e6))
    hold = fixed | (m > 0)
    for _ in range(int(reach / H * 1.3)):
        a, b = np.minimum(u[EE], u[WW]), np.minimum(u[NN], u[SS])
        lo, gap = np.minimum(a, b), np.abs(a - b)
        new = np.where(gap >= H, lo + H, (a + b + np.sqrt(np.maximum(2 * H * H - gap * gap, 0))) / 2)
        u = np.where(hold, u, np.minimum(u, new))
    return -u


# ---- the design ------------------------------------------------------------------------------------------------

RIGHT, REAR = D + W, 2 * D + W                                        # the corners front/right and right/back


def curve(pts, steps=16):
    pts = [np.array(p, float) for p in pts]
    around, out = [2 * pts[0] - pts[1], *pts, 2 * pts[-1] - pts[-2]], []
    for p, q, r, s in zip(around, around[1:], around[2:], around[3:]):
        for t in np.arange(steps) / steps:
            out.append(.5 * (2 * q + (r - p) * t + (2 * p - 5 * q + 4 * r - s) * t * t + (3 * q - p - 3 * r + s) * t ** 3))
    return [tuple(v) for v in [*out, pts[-1]]]


# the free space around the two logos, a quarter of their height on every side, and the flat ground behind them: rows stop where it begins
FREE = [box(50.6, 76.9, 124.1, 111.2), box(50.6, 38.0, 124.1, 72.3)]
BARE = unary_union([Polygon([(60, 91), (80, 87), (101, 82), (119.5, 81), (119.5, 113), (56, 114)]),
                    Polygon([(56, 55), (80, 50), (101, 43), (119, 42), (120, 80), (62, 86)])]).buffer(2.5).union(unary_union(FREE).buffer(.6, join_style="mitre"))

FACE = box(D - 1.2, TOP, D + W + 1.2, 114)                            # no row comes round the corner to end as a stub on the front


def ridge(*pts):
    return LineString(curve(pts))


#        the crest of the hill, how far it reaches, its ground, its rows, rows on each side
HILLS = [(BARE, 8, PINE, LEAF, 3),
         (ridge((205, 112), (217, 105), (229, 96), (238, 86)), 8.5, PINE, LEAF, 3),
         (ridge((182, 108), (196, 100), (209, 91), (222, 82)), 9, BUD, LEAF, 4),
         (ridge((127, 112), (142, 105), (158, 94), (172, 83)), 9, LEAF, BUD, 4),
         (ridge((-26, 110), (-10, 102), (6, 97), (24, 90), (35, 84), (42, 78.5)), 9.5, LEAF, BUD, 4),
         (ridge((2, 122), (14, 115), (26, 107)), 8, BUD, LEAF, 4)]

# the road leaves the white on the right side, goes over the corner of the lid and comes down the back
ROAD = {"right": [(146, 124), (149, 114), (155.5, 107), (154, 101), (147, 96), (147, 90), (153.6, 84.4)],
        "lid": [(RIGHT + 1.5, 41), (121.5, 34), (114, 31)],
        "back": [(189, 82), (194, 87.5), (201.5, 91), (204, 96.5), (199.5, 102), (199, 107), (205, 112.5), (207, 124)]}


def foot(x):
    """The lower edge of the top: a hill line like those at the foot of the box, lowest under the logo."""
    return (112 + 1.4 * np.cos(2 * pi * (x - 80) / FULL) - .9 * np.sin(2 * pi * 3 * x / FULL + .6)
            + .5 * np.sin(2 * pi * 5 * x / FULL + 1))


def road_width(t):
    return 1.9 + 5 * max(0, 1 - t / .13) ** 1.6 + 5 * max(0, (t - .87) / .13) ** 1.6


def road():
    """Drawn once on the plane of the lid with the sides folded up into it, then folded back down."""
    plane = ([(RIGHT + (y - TOP), TOP - (x - RIGHT)) for x, y in ROAD["right"]] + ROAD["lid"]
             + [(RIGHT - (x - REAR), BACK - (y - TOP)) for x, y in ROAD["back"]])
    way = curve(plane, 24)
    n = len(way) - 1
    area = unary_union([LineString(pair).buffer(road_width((i + .5) / n) / 2, quad_segs=12)
                        for i, pair in enumerate(zip(way, way[1:]))])
    right = shapely.transform(area.intersection(box(RIGHT - .001, BACK, RIGHT + 60, TOP)),
                              lambda p: np.c_[RIGHT + TOP - p[:, 1], TOP + p[:, 0] - RIGHT])
    back = shapely.transform(area.intersection(box(D, BACK - 60, RIGHT, BACK + .001)),
                             lambda p: np.c_[REAR + RIGHT - p[:, 0], TOP + BACK - p[:, 1]])
    return unary_union([area.intersection(LID), right, back])


def level_at_glue(u, width=7.0, keep=.12):
    """Rows cross the glued corner nearly level, so a small slip in gluing leaves no step."""
    u = u.copy()
    n = int(width / H) + 2
    cols = np.arange(-n, n)
    xs = (cols + .5) * H
    t = np.minimum(np.abs(xs) / width, 1)
    to = np.where(t < 1, np.sign(xs) * width * (keep * (t ** 3 - 2 * t ** 2 + t) + 2 * t ** 2 - t ** 3), xs)
    u[band[:, cols]] = np.array([np.interp(to, xs, row) for row in u[band][:, cols]])
    return u


def turning(pts):
    step = np.diff(np.array(LineString(pts).simplify(.05).coords), axis=0)
    angle = np.unwrap(np.arctan2(step[:, 1], step[:, 0]))
    return np.degrees(angle.max() - angle.min())


def short_rows(u, level, wide=.68, least=9, bend=55):
    """A row between two rows, only where they stand far apart."""
    apart, found = calm(slope(u), 6), []
    for line in lines(u, level):
        pts = np.array(line.segmentize(.3).coords)
        here = (pick(apart, pts[:, 0], pts[:, 1]) < wide) & (np.abs((pts[:, 0] + FULL / 2) % FULL - FULL / 2) > 8)
        for run in np.split(np.arange(len(pts)), np.nonzero(np.diff(here))[0] + 1):
            if here[run[0]] and len(run) * .3 > least and turning(pts[run]) < bend:
                found.append(LineString(pts[run]))
    return found


def parts(shape):
    return list(getattr(shape, "geoms", [shape]))


def on_page(area):
    page = box(0, 0, FULL, PAGE)
    return unary_union([translate(area, k * FULL).intersection(page) for k in (-1, 0, 1)])


def thin(area, limit=.5):
    """What is narrower than the limit, without the tips of corners."""
    core = area.buffer(-limit / 2).buffer(limit / 2 + .35)
    return [p for p in parts(area.difference(core)) if p.area > .02]


def draw():
    reach = [calm(far(crest), 80) - r for crest, r, *_ in HILLS]
    edge = [(x, foot(x)) for x in np.linspace(0, FULL, 400)]
    ground = Polygon([(0, 0), (FULL, 0), *edge[::-1]])
    way = road()
    verge = way.buffer(.7)
    areas, strokes = [], []
    for i, (_, _, _, _, count) in enumerate(HILLS):
        others = softmin([r for j, r in enumerate(reach) if j != i], 2)
        hill = calm((reach[i] - others) / 2, ROUND)                   # 0 where it meets its neighbours
        rows_at = level_at_glue(calm(even(hill), EASE))
        rows = []
        for k in range(count):
            rows += lines(rows_at, -(k + .62) * PITCH)
            if k < count - 1:
                rows += short_rows(rows_at, -(k + 1.12) * PITCH)
        if i == 0:
            rows = [piece for line in rows for piece in parts(line.difference(BARE.union(FACE)))]
        row = unary_union([line.buffer(ROW / 2, quad_segs=6) for line in rows if line.length > 4])
        row = row.difference(verge).buffer(-.3).buffer(.3)            # rows end round, a step before the road
        row = [p for p in parts(row) if p.area > 2.5 or p.distance(verge) > .1]
        areas.append(on_page(inside(level_at_glue(hill), .05 if i else 3)).intersection(ground))
        strokes.append(on_page(unary_union(row)))
    # a crack between two hills closes: the lower hill runs under the upper one, and the valley ends round
    valley = ground.difference(unary_union(areas[1:]))
    for crack in parts(valley.difference(valley.buffer(-.45).buffer(.451))):
        beside = [i for i in range(1, len(areas)) if areas[i].distance(crack) < .02]
        if len(beside) > 1:
            areas[beside[0]] = areas[beside[0]].union(crack.buffer(.02))
    # a wedge of valley pinched between a hill and the road is too thin to print: the hill takes it
    for wedge in thin(ground.difference(unary_union([*areas[1:], way]))):
        if wedge.distance(way) < .02:
            near = min(range(1, len(areas)), key=lambda i: areas[i].distance(wedge))
            areas[near] = areas[near].union(wedge.buffer(.03))
    out = [(ground, PINE)]
    for area, stroke, (_, _, land, ink, _) in zip(areas, strokes, HILLS):
        hairs = [p for p in thin(area.difference(way)) if p.distance(way) < .02]
        area = area.difference(unary_union(hairs).buffer(.02))        # no hair of a hill beside the road
        out += [(area, land), (stroke.intersection(area), ink)]
    out.append((way.intersection(ground), PAPER))
    return [(bleed_up(shape.intersection(box(0, 0, FULL, PAGE))).simplify(.008), ink) for shape, ink in out]


def bleed_up(shape, over=3):
    """The sides carry on 3 mm past their top edge, mirrored, so a cut or fold a little off shows no dark line."""
    sides = box(0, TOP, D, TOP + over).union(box(RIGHT, TOP, FULL, TOP + over))
    return unary_union([shape, scale(shape.intersection(sides), 1, -1, origin=(0, TOP))])


def check(drawn):
    """The layout scales and places the drawing by its ink, so the ink must fill the page width from y = 0."""
    left, high, right, low = unary_union([shape for shape, _ in drawn]).bounds
    assert abs(left) < 1e-6 and abs(high) < 1e-6 and abs(right - FULL) < 1e-6 and low <= 115, (left, high, right, low)
    seen, over = {}, None
    for shape, ink in reversed(drawn):
        shown = shape if over is None else shape.difference(over)
        over = shape if over is None else over.union(shape)
        seen.setdefault(ink, []).append(shown)
    for ink, shown in seen.items():
        spots = [p.centroid for p in thin(unary_union(shown).buffer(1e-4))]
        spots = [(round(p.x, 1), round(p.y, 1)) for p in spots if TOP + .3 < p.y < foot(p.x) - .8 or (D < p.x < RIGHT and BACK < p.y <= TOP)]
        print(ink, "narrower than 0.5 mm at", spots or "no place")


if __name__ == "__main__":
    folder = Path(__file__).parents[1] / "box"
    drawn = draw()
    check(drawn)
    body = "".join(f'<path d="{compose.path_of(shape)}" fill="{ink}"/>' for shape, ink in drawn)
    (folder / "top.svg").write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 252.9 130">{body}</svg>\n', encoding="utf-8")
    print(len(drawn), "paths,", sum(len(parts(shape)) for shape, _ in drawn), "shapes,", len(body) // 1024, "KB")
