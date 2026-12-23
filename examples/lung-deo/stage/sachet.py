"""Thả dây on the table: the closed envelope, and the card on the rim of a glass with one bend of its string let go."""
import random
import sys
from math import cos, hypot, pi, radians, sin
from pathlib import Path

sys.path[:0] = [str(Path(studio.__file__).parent), str(Path(__file__).parent)]  # noqa: F821  the studio puts itself here before it runs this file
import objects  # noqa: E402
import ware  # noqa: E402

WIDE, HIGH, RIM, FAT = 82, 108, 7, 4.6              # envelope; the flat rim; how far each side stands out in the middle
BOARD = 0.5
SLOT, DROP, IN = 10.0, 34.8, 35.75                  # as in source/sachet.py: slot of the card, top of the bag under the rim, and in from it
HELD = {"right low": (23.84, 17.5), "right high": (22.81, 24), "left low": (-22.18, 28), "left high": (-21.31, 33.5), "pass": (9, 40)}
CORD = 1.7


def envelope(item, plan):
    """Two printed sides, soft in the middle and flat at the rim. It leans on a plain block that stands behind it, out of sight."""
    sheet = ware.Sheet(item, plan, studio, objects, rough=0.42, coat=0.2)  # noqa: F821
    lean = radians(item.get("lean", 10))

    def out(u, v):
        a, b = (max(0.0, min(1.0, (w - RIM) / (size - 2 * RIM))) for w, size in ((u, WIDE), (v, HIGH)))
        wave = 0.22 * sin(u / 4.3 + v / 9) * sin(v / 6.1) * min(1, 6 * min(a, b, 1 - a, 1 - b) + 0.25)
        return FAT * (sin(pi * a) * sin(pi * b)) ** 0.62 + wave + 0.12

    def place(side):
        def spot(u, v):
            y = -side * out(u, v)
            return u, y * cos(lean) + v * sin(lean), v * cos(lean) - y * sin(lean)
        return spot
    us, vs = ware.spread(0, WIDE, 82), ware.spread(0, HIGH, 108)
    sheet.grid("front", us, vs, place(1), lambda u, v: (sheet.left + WIDE + u, sheet.top + HIGH - v))
    sheet.grid("back", us, vs, place(-1), lambda u, v: (sheet.left + WIDE - u, sheet.top + HIGH - v), back=True)
    block = studio.material("block", colour="#e6ebdf", rough=0.8)  # noqa: F821
    y = 66 * sin(lean) + 1.2
    objects._object("block", [(x, y + d, z) for z in (0, 62) for x, d in ((22, 0), (60, 0), (60, 26), (22, 26))],
                    [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], block, smooth=False)


def card(sheet, middle, foot):
    """The card from its own dieline, 0.5 mm thick. Its printed side looks towards -y."""
    ring = sheet.outline()
    xs, low = [x for x, _ in ring], max(y for _, y in ring)
    centre = (min(xs) + max(xs)) / 2
    around = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(ring, ring[1:] + ring[:1]))
    ring = ring if around < 0 else ring[::-1]
    points = lambda y: [(middle + x - centre, y, foot + low - z) for x, z in ring]
    count = len(ring)
    sheet.piece("card", points(-BOARD / 2), ring, [tuple(range(count))], smooth=False)
    plain = studio.material("card board", colour="#f3f1ec", rough=0.8, grain=0.25)  # noqa: F821
    objects._object("card back", points(-BOARD / 2 + 0.02) + points(BOARD / 2),
                    [tuple(range(count, 2 * count))[::-1], *((i, i + count, (i + 1) % count + count, (i + 1) % count) for i in range(count))], plain, smooth=False)


def tea_bag(top, plan):
    """A pyramid of mesh. Its three lower corners bend up at the wall of the glass, because the bag is a little wider than the glass."""
    x, y, z = top
    mesh = studio.material("mesh", colour="#f4f6ea", rough=0.6, Alpha=0.2)  # noqa: F821
    corners = [(29.5 * cos(radians(a)), 29.5 * sin(radians(a))) for a in (-150, -28, 88)]
    points, faces, steps = [(x, y, z)], [], 14
    rim = [(p, q) for p, q in zip(corners, corners[1:] + corners[:1])]
    for n in range(1, steps + 1):
        t = n / steps
        for (ax, ay), (bx, by) in rim:
            for k in range(steps):
                w = k / steps
                belly = 1 + 0.10 * sin(pi * t) * sin(pi * w)
                points.append((x * (1 - 0.6 * t) + (ax + (bx - ax) * w) * t * belly, y + (ay + (by - ay) * w) * t * belly, z - 47 * t - 1.2 * sin(pi * w) * t ** 6))
    wide = 3 * steps
    faces += [(0, 1 + (k + 1) % wide, 1 + k) for k in range(wide)]
    faces += [(1 + n * wide + k, 1 + n * wide + (k + 1) % wide, 1 + (n + 1) * wide + (k + 1) % wide, 1 + (n + 1) * wide + k) for n in range(steps - 1) for k in range(wide)]
    faces.append(tuple(1 + (steps - 1) * wide + k for k in range(wide)))
    objects._object("tea bag", points, faces, mesh)
    seam = studio.material("seam", colour="#ffffff", rough=0.6)  # noqa: F821
    for n in range(3):
        objects.cord(f"seam {n}", [points[0], *(points[1 + r * wide + n * steps] for r in range(0, steps, 3)), points[1 + (steps - 1) * wide + n * steps]], 0.7, seam)
    rng, places = random.Random(7), []
    while len(places) < 56:
        t = 0.54 + 0.42 * rng.random() ** 0.7
        a, b = sorted((rng.random(), rng.random()))
        px, py = (sum(w * c[i] for w, c in zip((a, b - a, 1 - b), corners)) * t * 0.8 for i in (0, 1))
        places.append((x * (1 - 0.6 * t) + px, y + py, z - 47 * t + 3.0))
    for n, tint in enumerate((plan["colours"]["pine"], "#2f5f38", "#5d7a35")):
        rolled(f"leaves {n}", places[n::3], studio.material(f"leaf {n}", colour=tint, rough=0.7), rng)  # noqa: F821


def rolled(name, places, skin, rng):
    """Rolled tea leaves: short thin rods that bend and end in a point."""
    points, faces, sides, steps = [], [], 5, 6
    for place in places:
        long, thick, turn, dip, curl = rng.uniform(5, 8.5), rng.uniform(0.6, 0.95), rng.uniform(0, 2 * pi), rng.uniform(-0.7, 0.7), rng.uniform(-0.28, 0.28)
        start, (x, y, z) = len(points), (-long / 2 * cos(turn) * cos(dip), -long / 2 * sin(turn) * cos(dip), -long / 2 * sin(dip))
        for n in range(steps + 1):
            wide = thick * sin(pi * (0.08 + 0.84 * n / steps)) ** 0.7
            for k in range(sides):
                a = 2 * pi * k / sides + n * 0.5
                points.append((place[0] + x - sin(turn) * wide * cos(a), place[1] + y + cos(turn) * wide * cos(a), place[2] + z + wide * sin(a)))
            turn, dip = turn + curl, dip + curl / 2
            x, y, z = x + long / steps * cos(turn) * cos(dip), y + long / steps * sin(turn) * cos(dip), z + long / steps * sin(dip)
        faces += [(start + n * sides + k, start + n * sides + (k + 1) % sides, start + (n + 1) * sides + (k + 1) % sides, start + (n + 1) * sides + k) for n in range(steps) for k in range(sides)]
    objects._object(name, points, faces, skin)


def in_glass(item, plan):
    ware.glass(studio, objects)  # noqa: F821
    sheet = ware.Sheet(item, plan, studio, objects)  # noqa: F821
    middle, foot = ware.TOP - ware.WALL / 2, ware.HIGH - SLOT
    card(sheet, middle, foot)
    white = studio.material("string", colour="#ffffff", rough=0.75, grain=0.3)  # noqa: F821
    at = lambda name, y: (middle + HELD[name][0], y, foot + HELD[name][1])
    front, behind = -BOARD / 2 - CORD * 0.42, BOARD / 2 + CORD * 0.42
    lay = lambda name, *points: objects.cord(name, points, CORD, white)

    def span(name, a, b, y, past=0.6):
        """A stretch between two slits, that dips through the card at both ends."""
        p, q = at(a, y), at(b, y)
        d = [(v - u) / hypot(q[0] - p[0], q[2] - p[2]) for u, v in zip(p, q)]
        lay(name, tuple(u - past * v for u, v in zip(at(a, 0), d)), p, tuple(u + 1.2 * v for u, v in zip(p, d)), tuple(u - 1.2 * v for u, v in zip(q, d)), q,
            tuple(u + past * v for u, v in zip(at(b, 0), d)))
    span("string 1", "right high", "left low", front)
    span("string 2", "left high", "pass", front)
    span("string behind 1", "right low", "right high", behind)
    span("string behind 2", "left low", "left high", behind)
    top = (middle - IN, 0.0, ware.HIGH - DROP)
    knee = (middle - 2.4, front - 0.3, ware.HIGH + 1.1)
    start = at("right low", front)
    lay("string free", at("right low", 0), start, *(tuple(a + (b - a) * t for a, b in zip(start, knee)) for t in (0.3, 0.7, 0.95)), knee,
        *(tuple(a + (b - a) * t for a, b in zip(knee, top)) for t in (0.05, 0.4, 0.8)), top)
    tea_bag(top, plan)


def make(item, plan):
    (envelope if item["label"] == "sachet-bag" else in_glass)(item, plan)
