"""Bẻ mảnh: the settled shapes of the slab that breaks into eight sealed dishes. Millimetres, x right, y up, seen from the front."""
import math

from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import polylabel, unary_union

OUT = [(-101, -34), (-90, 79), (58, 113), (104, 50), (90, -114), (-54, -97)]
CARD = [(-94.9, 29.0), (-90, 79), (58, 113), (104, 50), (101.5, 20.8)]
CUT = [[(96.1, -42.0), (90, -114), (12.6, -104.9)], [(27.9, 23.8), (101.5, 20.8), (96.1, -42.0), (84.6, -50.7)],
       [(48.6, -3.3), (84.6, -50.7), (12.6, -104.9), (-2.8, -103.0)], [(-13.6, 25.6), (27.9, 23.8), (48.6, -3.3), (16.1, -66.3)],
       [(5.6, -33.8), (16.1, -66.3), (-2.8, -103.0), (-54, -97), (-62.8, -85.2)], [(-101, -34), (-99.3, -16.8), (-9.2, -44.9), (-62.8, -85.2)],
       [(-47.4, 27.0), (-13.6, 25.6), (5.6, -33.8), (-9.2, -44.9), (-44.6, -33.9)], [(-99.3, -16.8), (-94.9, 29.0), (-47.4, 27.0), (-44.6, -33.9)]]
SEAL, TAB, TABW = 5.5, 15.0, 18.0      # flange from break to well; peel tab tip to seal and width at the seal, both at least
VOL = 15 / 0.9 / 0.85                  # ml: 15 g at 0.9 g/ml is 85 % of the well
DRAFT = math.tan(math.radians(8))
TIP, BARE, LIFT = 2.6, 2.4, 6.5        # radius of every corner; unprinted band beside a break; tray cut back under each tab tip
RIMD, BEND = 2.5, 1.5                  # turned edge of every piece, down and wide
GRAMS_EACH = 15


def rounded(g, r):
    return g.buffer(-r, join_style=2).buffer(r, quad_segs=4)


def corners(c):
    """(tip, bisector, half angle, shortest side beside it) of every corner of a convex outline"""
    p, out = list(c.exterior.coords)[:-1], []
    for i, q in enumerate(p):
        a, b = p[i - 1], p[(i + 1) % len(p)]
        la, lb = math.dist(q, a), math.dist(q, b)
        u, v = ((a[0] - q[0]) / la, (a[1] - q[1]) / la), ((b[0] - q[0]) / lb, (b[1] - q[1]) / lb)
        h = math.acos(max(-1, min(1, u[0] * v[0] + u[1] * v[1]))) / 2
        s = (u[0] + v[0], u[1] + v[1])
        n = math.hypot(*s) or 1
        out.append((q, (s[0] / n, s[1] / n), h, min(la, lb)))
    return out


def beyond(q, d, t):
    """half plane further than t from the tip q along d"""
    m, n, far = (q[0] + d[0] * t, q[1] + d[1] * t), (-d[1], d[0]), 500
    return Polygon([(m[0] - n[0] * far, m[1] - n[1] * far), (m[0] + n[0] * far, m[1] + n[1] * far),
                    (m[0] + n[0] * far + d[0] * far, m[1] + n[1] * far + d[1] * far), (m[0] - n[0] * far + d[0] * far, m[1] - n[1] * far + d[1] * far)])


def floor(w, depth):
    return w.buffer(-depth * DRAFT)


def volume(w, depth):
    a, b = w.area, floor(w, depth).area
    return depth / 3 * (a + b + math.sqrt(a * b)) / 1000


def depth_for(w, ml=VOL):
    lo, hi = 4, 40
    for _ in range(30):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if volume(w, m) < ml else (lo, m)
    return lo


def fit(c):
    """the best corner for the peel tab, the well left beside it and the depth that holds 15 g"""
    best = None
    for q, d, h, side in corners(c):
        if math.degrees(h) > 62:
            continue
        t = max(TAB, TABW / 2 / math.tan(h))
        if t / math.cos(h) > 0.72 * side:
            continue
        w = c.buffer(-SEAL - 3, join_style=2).buffer(3, quad_segs=3).intersection(beyond(q, d, t + SEAL))
        if w.is_empty or w.geom_type != "Polygon":
            continue
        w = w.buffer(-3, join_style=2).buffer(3, quad_segs=3)
        if w.is_empty or w.geom_type != "Polygon":
            continue
        if best is None or w.area > best["well"].area:
            best = {"well": w, "tablen": t, "tip": q, "dirn": d}
    best["depth"] = depth_for(best["well"])
    return best


CELLS = [Polygon(p) for p in CUT]
FIT = [fit(c) for c in CELLS]
CARDG = Polygon(CARD)
WHOLE = Polygon(OUT)


def blunt(g):
    return rounded(g, TIP)


def tab_length(i):
    """peel tab from its rounded tip to the seal"""
    f = FIT[i]
    q, n = f["tip"], f["dirn"]
    e = blunt(CELLS[i]).exterior.intersection(LineString([q, (q[0] + n[0] * f["tablen"], q[1] + n[1] * f["tablen"])]))
    return f["tablen"] - Point(q).distance(e)


def tray_outline(i):
    """the flange as the tray has it: blunt corners, tab corner cut back so the film sticks out alone"""
    f = FIT[i]
    return rounded(blunt(CELLS[i]).intersection(beyond(f["tip"], f["dirn"], f["tablen"] - tab_length(i) + LIFT)), 1.6)


def seal_line(i):
    """the two ends of the line across the tab where the seal starts"""
    f = FIT[i]
    q, n, t = f["tip"], f["dirn"], f["tablen"]
    across = LineString([(q[0] + n[0] * t - n[1] * 200, q[1] + n[1] * t + n[0] * 200), (q[0] + n[0] * t + n[1] * 200, q[1] + n[1] * t - n[0] * 200)])
    a, b = [(g.centroid.x, g.centroid.y) for g in CELLS[i].exterior.intersection(across.buffer(0.05)).geoms]
    return a, b


def number_place(i, red):
    """where the big number goes on the first red piece"""
    return polylabel(CELLS[i].buffer(-5), 0.5)


def hole():
    """the hang hole, over the middle of mass: 15 g in each dish, 0.6 mm rPET tray, 350 g/m2 card and its plastic strip"""
    masses = [(GRAMS_EACH, f["well"].centroid.x) for f in FIT] + [(c.area * 1.35 * 0.6 * 1.35 / 1000, c.centroid.x) for c in CELLS]
    strip = math.dist(CARD[0], CARD[-1]) * 12 * 0.6 * 1.35 / 1000
    masses += [(CARDG.area * 350 / 1e6, CARDG.centroid.x), (strip, CARDG.centroid.x)]
    return Point(sum(a * b for a, b in masses) / sum(a for a, _ in masses), 91).buffer(3.5)


def ring(g):
    return [[round(x, 3), round(y, 3)] for x, y in g.exterior.coords[:-1]]
