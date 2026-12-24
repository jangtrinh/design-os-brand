"""The clear pressed glass of the bowl: its outlines, how high the salt stands in it, and its skin for the studio. The lid, the drawing and the
pictures all read these numbers. Millimetres, foot at 0, the middle of the outline at 0, 0."""
import math

from shapely import affinity
from shapely.geometry import Polygon
from shapely.ops import polylabel

H, WALL, FLOOR, FOOT = 60, 5.5, 7, 0.70         # height, wall, floor, size of the foot against the mouth
EDGE, LIP, HEEL, BEND = 5.0, 2.5, 2.0, 3.0      # radii: every upright edge at the lip, both sides of the lip, the foot, the bend from the wall into the floor
SALT_ML, LOOSE_ML = 120 / 0.9, 120 / 0.8        # one pouch at 0.9 g/ml, and the same salt poured loosely
CORNERS = [(-124, 50), (-56, 52), (-12, 48), (34, 51), (79, 49), (124, 51), (166, 48), (202, 50)]   # mouth: degrees, mm; the edges are rounded from here
STEPS = 720                                     # rays of a skin


def polar(r, degrees):
    return r * math.cos(math.radians(degrees)), r * math.sin(math.radians(degrees))


def scaled(g, k):
    return affinity.scale(g, k, k, origin=(0, 0))


def fine(g, r):
    return g.buffer(-r, join_style=2).buffer(r, quad_segs=24)


RIM = Polygon([polar(r, a) for a, r in CORNERS])
MOUTH = fine(RIM.buffer(-WALL, join_style=2), EDGE)
CENTRE = polylabel(MOUTH, 0.1)                  # the lid stands over this place


def size(z):
    return FOOT + (1 - FOOT) * z / H


def outside(z):
    """the same outline at every height, only smaller: the wall is one straight slope, so no light breaks in it"""
    return scaled(fine(RIM, EDGE), size(z))


def inside(z):
    bend = max(0.0, FLOOR + BEND - z)
    return scaled(MOUTH, size(z) * 1.025 - 0.025).buffer(-(BEND - math.sqrt(BEND ** 2 - min(BEND, bend) ** 2)), quad_segs=24)


def volume(top):
    n = 60
    return sum(inside(FLOOR + (top - FLOOR) * (i + 0.5) / n).area for i in range(n)) * (top - FLOOR) / n / 1000


def level(ml):
    lo, hi = FLOOR, H
    for _ in range(40):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if volume(m) < ml else (lo, m)
    return lo


def around(g):
    """how far an outline lies from the middle, along STEPS rays"""
    ring, out = list(g.exterior.coords), []
    for k in range(STEPS):
        dx, dy = math.cos(2 * math.pi * k / STEPS), math.sin(2 * math.pi * k / STEPS)
        far = 0.0
        for (ax, ay), (bx, by) in zip(ring, ring[1:]):
            vx, vy = bx - ax, by - ay
            under = dx * vy - dy * vx
            if abs(under) > 1e-12:
                r, t = (ax * vy - ay * vx) / under, (ax * dy - ay * dx) / under
                if r > 0 and -1e-9 <= t <= 1 + 1e-9:
                    far = max(far, r)
        out.append(far)
    return out


def skin():
    """the outside from the foot up to the lip, then the inside from the lip down to the floor: height and radii"""
    quarter = [math.pi / 2 * n / 8 for n in range(9)]
    less = lambda radii, by: [r - by for r in radii]
    rows = [[HEEL * (1 - math.cos(a)), less(around(outside(HEEL * (1 - math.cos(a)))), HEEL * (1 - math.sin(a)))] for a in quarter]
    rows += [[z, around(outside(z))] for z in (H / 2, H - LIP)]
    rows += [[H - LIP + LIP * math.sin(a), less(around(outside(H - LIP + LIP * math.sin(a))), LIP * (1 - math.cos(a)))] for a in quarter[1:]]
    rows += [[H - LIP + LIP * math.sin(a), less(around(inside(H - LIP + LIP * math.sin(a))), -LIP * (1 - math.cos(a)))] for a in quarter[::-1]]
    rows += [[z, around(inside(z))] for z in (H / 2, FLOOR + BEND)]
    return rows + [[z, around(inside(z))] for z in (FLOOR + BEND * (1 - math.sin(a)) for a in quarter[1:])]


def facet():
    """the flat of the front side between its two rounded edges, in the place of the name: x along the side, y up from the foot"""
    (ax, ay), (bx, by) = polar(*CORNERS[0][::-1]), polar(*CORNERS[1][::-1])
    long, out = math.dist((ax, ay), (bx, by)), []
    for (px, py), (qx, qy), (rx, ry) in ((polar(*CORNERS[-1][::-1]), (ax, ay), (bx, by)), ((ax, ay), (bx, by), polar(*CORNERS[2][::-1]))):
        turn = abs((math.atan2(ry - qy, rx - qx) - math.atan2(qy - py, qx - px) + math.pi) % (2 * math.pi) - math.pi)
        out.append(EDGE * math.tan(turn / 2))
    left, right = out
    return Polygon([((-long / 2 + left) * size(HEEL), HEEL), ((long / 2 - right) * size(HEEL), HEEL), (long / 2 - right, H - LIP), (-long / 2 + left, H - LIP)])
