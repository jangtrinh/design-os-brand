"""Đi tiếp on the table: the refill bag after five turns, with 30 g inside. The roll shows the back of the same sheet, so the road runs on over it."""
import sys
from math import asin, cos, exp, pi, sin
from pathlib import Path

sys.path[:0] = [str(Path(studio.__file__).parent), str(Path(__file__).parent)]  # noqa: F821  the studio puts itself here before it runs this file
import objects  # noqa: E402
import ware  # noqa: E402

WIDE, DEEP, OPEN, SEALED, TURN = 74.0, 38.0, 176, 188, 16           # as in source/refill.py
GLUE, ROUND = 12, 2 * (WIDE + DEEP)
TAB, TAB_HIGH, FAT = 11.0, 8.0, 2.4                                 # the bendable strip, and how thick the roll is
FULL = 300000 / (WIDE * DEEP)                                       # 50 g is taken as 300 ml


def bag(high, knee):
    """Where a point of the sheet stands: x along the sheet from the left edge of the front, s up the sheet. Below the knee it is a box, above it a roof."""
    rise = (high - knee)
    lean = asin(DEEP / 2 / rise)

    def edge(s):
        up = max(0.0, s - knee)
        return up * sin(lean), min(s, knee) + up * cos(lean)

    def wall(x, s):
        x = x % ROUND
        y, z = edge(s)
        full = max(0.0, sin(pi * min(1.0, max(0.0, s) / (knee * 1.35)))) if s < knee * 1.35 else 0.0
        if x <= WIDE:
            return x, y - 2.6 * full * sin(pi * x / WIDE) ** 0.8, z
        if x >= WIDE + DEEP and x <= 2 * WIDE + DEEP:
            x = 2 * WIDE + DEEP - x
            return x, DEEP - y + 2.6 * full * sin(pi * x / WIDE) ** 0.8, z
        right = x < 2 * WIDE + DEEP
        t = (x - WIDE) / DEEP if right else (x - 2 * WIDE - DEEP) / DEEP
        t = t if right else 1 - t                                     # 0 at the front, 1 at the back
        half = DEEP / 2 - y                                           # half the depth that is left at this height
        fold = max(0.0, (DEEP / 2) ** 2 - half ** 2) ** 0.5             # so far the middle of the side goes in
        near = 1 - abs(2 * t - 1)                                     # 0 at both edges, 1 in the middle
        out = 1.4 * full * sin(pi * t) * exp(-fold)
        across = -fold * near + out
        return (WIDE + across if right else -across), y + (DEEP - 2 * y) * t, z

    def soft(x, s):
        """Paper bends round a corner, it has no sharp edge: the mean of a few places close by."""
        near = [wall(x + dx, s + ds) for dx in (-1.1, -0.4, 0.4, 1.1) for ds in (-1.6, 0, 1.6)] if s > 2 else [wall(x + dx, s) for dx in (-1.1, -0.4, 0.4, 1.1)]
        inside = 1 - 0.012 * max(0.0, 1.5 - s)
        px, py, pz = (sum(p[i] for p in near) / len(near) for i in range(3))
        wave = 0.16 * sin(x / 5.1 + s / 7) * sin(s / 4.7 + x / 11)
        return (px - WIDE / 2) * inside + WIDE / 2 + wave, (py - DEEP / 2) * inside + DEEP / 2 + wave, pz
    return soft, (0.0, -cos(lean), sin(lean)), (0.0, sin(lean), cos(lean)), edge


def make(item, plan):
    turns, grams = item.get("turns", 5), item.get("grams", 30)
    sheet = ware.Sheet(item, plan, studio, objects, rough=0.42, coat=0.2)  # noqa: F821
    zero, foot = sheet.left + GLUE + DEEP, sheet.top + SEALED                                # the left lower corner of the front on the page
    spot = lambda x, s: (zero + (x if x <= WIDE + DEEP + WIDE else x - ROUND), foot - s)
    high = OPEN - TURN * turns
    knee = max(FULL * grams / 50 + 2, 10)
    place, out, up, edge = bag(high, knee)
    seam = 2 * WIDE + DEEP
    ups = [0, 0.5, 1.5, 3] + ware.spread(5, knee - 3, 30) + ware.spread(knee - 2, knee + 3, 6) + ware.spread(knee + 4, high, 16)
    corners = sorted({*(round(v, 2) for v in ware.spread(-DEEP, seam, 224)), *(c + d for c in (0, WIDE, WIDE + DEEP) for d in (-1.5, -0.75, 0.75, 1.5))})
    sheet.grid("bag", corners, ups, place, spot)
    pine = studio.material("wire strip", colour=plan["colours"]["pine"], rough=0.45, coat=0.15)  # noqa: F821
    objects._object("foot", [(1, 1, 0.3), (WIDE - 1, 1, 0.3), (WIDE - 1, DEEP - 1, 0.3), (1, DEEP - 1, 0.3)], [(3, 2, 1, 0)], pine, smooth=False)
    ridge = edge(high)
    at = lambda along, off, x: (x, ridge[0] + up[1] * along + out[1] * off, ridge[1] + up[2] * along + out[2] * off)
    # one loop of the roll, seen from its end: over the top, down the front, in under it. `print_at` is the height on the back of the sheet.
    # The two folds of the sheet lie at its highest and its lowest point, so the picture between them is what a person sees from the front.
    r, line, quarter = FAT / 2, [], 1.6
    for n in range(-8, 9):
        a = pi / 2 * n / 8
        line.append((r * cos(a) - r, r + r * sin(a), high + quarter * n / 8 if n > 0 else high + 0.1 * n))
    flat = TURN - 2 * quarter
    line += [(-r - (TURN - 2 * r) * n / 12, FAT, high + quarter + flat * n / 12) for n in range(1, 13)]
    line += [(-TURN + r - r * sin(a), r + r * cos(a), high + TURN - quarter * (1 - n / 8) if n < 8 else high + TURN - 0.02) for n, a in ((n, pi / 2 * n / 8) for n in range(1, 9))]
    line += [(-TURN + r - r * cos(a), r - r * sin(a), high + TURN - 0.02) for a in (pi / 4, pi / 2)]
    turn_x = ware.spread(0, WIDE, 74)
    sheet.grid("roll", turn_x, list(range(len(line))), lambda x, n: at(line[n][0], line[n][1] + 0.15 + 0.12 * sin(x / 9), x),
               lambda x, n: (zero + 2 * WIDE + DEEP - x, foot - line[n][2]), back=True)
    paper = studio.material("paper edge", colour="#e9e8df", rough=0.8)  # noqa: F821
    for x, flip in ((0.05, 1), (WIDE - 0.05, -1)):
        ring = [at(a, o + 0.15, x) for a, o, _ in line]
        objects._object(f"end {x}", ring, [tuple(range(len(ring)))[::flip]], paper, smooth=False)
    low = -TURN + (TURN - TAB_HIGH) / 2
    for side in (0, 1):
        sign = 1 if side else -1
        rim = WIDE * side + sign * 0.7
        ends = [(rim - sign * TAB, FAT + 0.75), (rim - sign * 0.6, FAT + 0.75), (rim, FAT + 0.2), (rim, 0.4), (rim - sign * 0.6, -0.4)]
        thick = [(rim - sign * TAB, FAT + 0.2), (rim - sign * 0.9, FAT + 0.2), (rim - sign * 0.5, FAT), (rim - sign * 0.5, 0.4), (rim - sign * 0.9, 0.0)]
        ring = [*ends, *thick[::-1]]
        points = [at(low + h, o + 0.15, x) for h in (0, TAB_HIGH) for x, o in ring]
        count = len(ring)
        faces = [(n, (n + 1) % count, count + (n + 1) % count, count + n) for n in range(count)] + [tuple(range(count))[::-1], tuple(range(count, 2 * count))]
        thing = objects._object(f"end of the strip {side}", points, faces, pine, smooth=False)
        thing.data.validate()
        soft = thing.modifiers.new("edge", "BEVEL")
        soft.width, soft.segments, soft.limit_method = 0.18 * objects.MM, 2, "ANGLE"
