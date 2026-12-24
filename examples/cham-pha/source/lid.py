"""The lid of the glass bowl, a small saucer of fired clay: a broad shallow well, a narrow lip that runs parallel to the glass, a ledge that rests on
the glass, a body that hangs in the mouth and a foot ring. Lifted off and set down the same way up it is the dish. Millimetres, its foot at 0."""
import math

from shapely import affinity
from shapely.geometry import Polygon

import glass
from chip import rounded
from glass import STEPS, around

TOP, LEDGE, FLOOR, HOLLOW = 19.4, 11.0, 5.8, 2.0          # lip, ledge that lies on the glass, floor of the well, hollow inside the foot ring
OVER, WALL, PLAY, FOOT, RING = 1.0, 3.2, 1.4, 31.0, 3.4   # lip past the glass, wall at the lip, play in the mouth, radius and width of the foot ring
SHUT = glass.H - LEDGE + TOP                              # height of the bowl with its lid on
CLAY, HELD = 2.3, 100                                     # fired stoneware, g/ml (assumed); grams the lip must carry at any point (own aim)
GRAMS = 15
soft = lambda t: (lambda k: k * k * (3 - 2 * k))(min(1.0, max(0.0, t)))
here = lambda g: affinity.translate(g, -glass.CENTRE.x, -glass.CENTRE.y)          # the glass, seen from the middle of its mouth


LIP = around(rounded(here(glass.RIM).buffer(OVER, join_style=2), 3))
BODY = around(rounded(here(glass.MOUTH).buffer(-PLAY, join_style=2), 5))
ROUND = sum(LIP) / STEPS - WALL


def well(s, k):
    """radius of the well at the share `s` of its width, along ray k: eight sides at the lip, round at the floor"""
    w = soft((s - 0.3) / 0.62)
    return s * ((1 - w) * ROUND + w * (LIP[k] - WALL))


def depth(s):
    """height of the well over its floor, as a share of its depth: a flat floor that bends up into the wall, as a thrown saucer does"""
    return max(0.0, (s - 0.38) / 0.62) ** 2.1


def inner(count=36):
    """the well from the lip to the middle"""
    high = TOP - 1.4
    return [[FLOOR + (high - FLOOR) * depth(s), [well(s, k) for k in range(STEPS)]] for s in (1 - n / count * 0.97 for n in range(count + 1))]


def outer(count=14):
    """the outside from the lip down to the ledge, in under it, down the body to the foot ring"""
    rows = [[TOP - 1.4 - (TOP - 1.4 - LEDGE - 0.8) * n / 6, [r - 0.5 * n / 6 for r in LIP]] for n in range(7)]
    rows += [[LEDGE + 0.23, [r - 0.73 for r in LIP]], [LEDGE, [r - 1.3 for r in LIP]], [LEDGE, [r + 1.0 for r in BODY]], [LEDGE - 0.35, [r + 0.25 for r in BODY]]]
    low = HOLLOW + 1.2
    for n in range(1, count + 1):
        t = n / count
        rows.append([low + (LEDGE - 0.8 - low) * (1 - soft(t) * 0.35 - t * 0.65) ** 1.35, [r + (FOOT - r) * t for r in BODY]])
    return rows


def area(radii):
    return sum(a * b for a, b in zip(radii, radii[1:] + radii[:1])) * math.sin(2 * math.pi / STEPS) / 2


def holds(top):
    """ml in the well up to a height"""
    rows = sorted((z, area(r)) for z, r in inner(120))
    return sum((min(b[0], top) - a[0]) * (a[1] + b[1]) / 2 for a, b in zip(rows, rows[1:]) if a[0] < top) / 1000


def grams():
    skin = sorted(((z, area(r)) for z, r in outer(40)), key=lambda v: v[0])
    full = sum((b[0] - a[0]) * (a[1] + b[1]) / 2 for a, b in zip(skin, skin[1:])) / 1000 + 0.7 * area(LIP) / 1000
    ring = math.pi * (FOOT ** 2 - (FOOT - RING) ** 2) * (HOLLOW + 1.2) / 1000
    return (full + ring - holds(TOP)) * CLAY


def wall(play=0.0):
    """the thinnest place between the well and the outside, in mm, over a dozen rays"""
    thin = 99
    for k in range(0, STEPS, 60):
        cut = lambda rows: [(r[k], z) for z, r in rows]
        a, b = cut(inner(120)), cut(outer(40))
        body = [p for p in b if p[1] < TOP - 3]
        thin = min(thin, min(math.dist(p, q) for p in a if p[1] < TOP - 3 for q in body))
    return thin - play


def tips(foot=FOOT):
    """grams on the lip at its worst point that just lift the far side of the empty dish"""
    return min(grams() * foot / (r - foot) for r in LIP)


def mound(grams_=GRAMS, wide=33.0):
    """a helping: radius and height of the heap that holds it at 0.9 g/ml, lying in the well"""
    want = grams_ / 0.9
    floor = lambda r: FLOOR + (TOP - 1.4 - FLOOR) * depth(r / ROUND)
    lo, hi = 0.0, 40.0
    for _ in range(40):
        h = (lo + hi) / 2
        ml = sum(max(0.0, FLOOR + heap(r, h, wide) - floor(r)) * 2 * math.pi * r * 0.25 for r in (0.25 * n for n in range(1, 190))) / 1000
        lo, hi = (h, hi) if ml < want else (lo, h)
    return h


def heap(r, h, wide):
    return h * max(0.0, 1 - (r / (wide * 1.12)) ** 2) ** 1.25 if r < wide * 1.12 else -1


def ring(radii):
    return Polygon([(r * math.cos(2 * math.pi * k / STEPS), r * math.sin(2 * math.pi * k / STEPS)) for k, r in enumerate(radii)])


def claims():
    """each: what must hold, whether it does, whether it still would with a planted fault"""
    hung = [(z, r) for z, r in outer(30) if z < LEDGE - 0.5]
    fits = lambda grow: all(here(glass.inside(glass.H - (LEDGE - z))).contains(ring([v + grow for v in r])) for z, r in hung)
    rests = lambda grow: here(glass.RIM).buffer(OVER + 0.6).contains(ring([v + grow for v in LIP])) and ring([v + grow for v in LIP]).contains(here(glass.RIM))
    dry = lambda more: glass.H - LEDGE - more - glass.level(glass.SALT_ML) >= 5 and glass.H - LEDGE - more - glass.level(glass.LOOSE_ML) >= 1
    broad = lambda lip: (2 * (min(LIP) - lip)) / (TOP - FLOOR) >= 6 and lip / min(LIP) < 0.1
    return [("the body hangs in the tapering glass with play all round", fits(0.5), fits(PLAY + 1)),
            ("the lip follows the glass and stands past it by the same small step everywhere", rests(0), rests(2)),
            ("the foot hangs clear of 120 g of salt, also when it is poured loosely", dry(0), dry(5)),
            ("the well is six times as wide as deep, and the lip is less than a tenth of the way in", broad(WALL), broad(16)),
            ("a helping of 15 g lies 3 mm or more below the lip", holds(TOP - 3) >= GRAMS / 0.9, holds(FLOOR + 3) >= GRAMS / 0.9),
            (f"the lip carries {HELD} g at its worst point before the dish tips", tips() >= HELD, tips(20) >= HELD),
            ("the wall is 2.4 mm or more everywhere", wall() >= 2.4, wall(1.5) >= 2.4)]
