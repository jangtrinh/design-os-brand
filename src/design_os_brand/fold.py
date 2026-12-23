"""Fold a dieline on its own creases and check that the pack really closes.

A pack names one panel to start from, where that panel stands, and one angle for each other panel that is folded.
0 leaves a panel flat with the one it hangs on. 90 is the corner of a box with the print outside. 180 folds it back flat.
A negative angle folds the other way. Every other position follows from the cut and fold lines, so a wrong blank cannot look right.
"""
from dataclasses import dataclass
from math import cos, radians, sin

from shapely.geometry import LineString, Polygon

LINE = 0.05
BOARD_MM = 0.5
LANDS = 0.97


class FoldError(Exception):
    """The pack cannot be folded as the file asks. The message says what to change."""


def dot(a, b):
    return sum(p * q for p, q in zip(a, b))


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


@dataclass
class Placed:
    """One panel in space. `zero` is where the corner 0, 0 of the sheet would lie if the whole sheet were this panel."""
    pack: str
    name: str
    area: object
    zero: tuple
    across: tuple
    down: tuple

    def at(self, x, y):
        return tuple(z + x * a + y * d for z, a, d in zip(self.zero, self.across, self.down))

    @property
    def printed(self):
        """The direction the printed side looks."""
        return cross(self.down, self.across)

    def flat(self, point):
        """Where a point in space lies on this panel's sheet, and how far it stands off the panel."""
        off = [p - z for p, z in zip(point, self.zero)]
        return dot(off, self.across), dot(off, self.down), dot(off, self.printed)


def _turned(vector, axis, angle):
    """Rodrigues' rotation about an axis of length 1."""
    c, s, side, along = cos(angle), sin(angle), cross(axis, vector), dot(axis, vector)
    return tuple(v * c + w * s + a * along * (1 - c) for v, w, a in zip(vector, side, axis))


def _creases(box):
    """Which panels share a fold, and one straight piece of it."""
    found, names = {name: [] for name in box.panels}, list(box.panels)
    folds = box.creases.buffer(LINE)
    for number, one in enumerate(names):
        for two in names[number + 1:]:
            shared = box.panels[one].intersection(box.panels[two])
            if shared.length > 1 and shared.intersection(folds).length > 0.9 * shared.length:
                x0, y0, x1, y1 = shared.bounds
                points = [p for part in getattr(shared, "geoms", [shared]) if part.geom_type == "LineString" for p in part.coords]
                first = min(points)
                last = max(points, key=lambda p: (p[0] - first[0]) ** 2 + (p[1] - first[1]) ** 2)
                if LineString([first, last]).hausdorff_distance(shared) > LINE and shared.distance(LineString([first, last])) > LINE:
                    raise FoldError(f"{one} and {two} meet on a line that is not straight, so it cannot be folded")
                found[one].append((two, first, last))
                found[two].append((one, first, last))
    return found


def _next(parent, name, area, first, last, angle):
    """The panel `name`, turned about the fold it shares with its parent."""
    long = LineString([first, last]).length
    along = tuple((q - p) / long for p, q in zip(first, last))
    middle = area.representative_point()
    side = -1 if (middle.x - first[0]) * along[1] - (middle.y - first[1]) * along[0] > 0 else 1
    axis = tuple(side * (along[0] * a + along[1] * d) for a, d in zip(parent.across, parent.down))
    across, down = (_turned(v, axis, radians(angle)) for v in (parent.across, parent.down))
    pivot = parent.at(*first)
    return Placed(parent.pack, name, area, tuple(p - first[0] * a - first[1] * d for p, a, d in zip(pivot, across, down)), across, down)


def fold(box, pack):
    """Every panel that hangs on the first one, in space. `pack` is one entry of the poses file."""
    name, start, angles = pack.get("id", pack["surface"]), pack["root"], dict(pack.get("folds", {}))
    strange = sorted({start, *angles} - set(box.panels))
    if strange:
        raise FoldError(f"{name}: {pack['surface']} has no panel {', '.join(strange)}; it has {', '.join(box.panels)}")
    left, top = box.panels[start].bounds[:2]
    across, down = tuple(pack["across"]), tuple(pack["down"])
    zero = tuple(p - left * a - top * d for p, a, d in zip(pack["at"], across, down))
    creases, placed, waiting = _creases(box), {start: Placed(name, start, box.panels[start], zero, across, down)}, [start]
    while waiting:
        here = placed[waiting.pop(0)]
        for other, first, last in creases[here.name]:
            if other not in placed:
                placed[other] = _next(here, other, box.panels[other], first, last, angles.pop(other, 0))
                waiting.append(other)
            else:
                apart = max(_apart(here.at(*p), placed[other].at(*p)) for p in (first, last))
                if apart > LINE:
                    raise FoldError(f"{name}: {here.name} and {other} come apart by {apart:.1f} mm at their shared fold")
    left_over = sorted(set(angles) - {start})
    if left_over:
        raise FoldError(f"{name}: {', '.join(left_over)} does not hang on {start}; give that piece its own entry")
    return placed


def _apart(a, b):
    return sum((p - q) ** 2 for p, q in zip(a, b)) ** 0.5


def _spans(panel, base, along, inset):
    """The stretches of one straight line in space that run through a panel, away from its edge."""
    core = panel.area.buffer(-inset)
    if core.is_empty:
        return []
    ends = [panel.flat([b + t * a for b, a in zip(base, along)])[:2] for t in (-2000, 2000)]
    cut = LineString(ends).intersection(core)
    spans = []
    for part in getattr(cut, "geoms", [cut]):
        if part.geom_type == "LineString" and not part.is_empty:
            t = sorted(-2000 + 4000 * LineString(ends).project(type(core.centroid)(p)) / LineString(ends).length for p in part.coords)
            spans.append((t[0], t[-1]))
    return spans


def crossing(one, two, board=BOARD_MM):
    """Length in mm over which one panel cuts through another. Touching, or a cut no deeper than the board, is 0."""
    along = cross(one.printed, two.printed)
    size = dot(along, along) ** 0.5
    if size < 0.02:
        return 0.0
    along = tuple(v / size for v in along)
    a, b = dot(one.printed, one.zero), dot(two.printed, two.zero)
    m, n = cross(two.printed, along), cross(along, one.printed)
    base = tuple((a * p + b * q) / size for p, q in zip(m, n))
    return max([min(p[1], q[1]) - max(p[0], q[0]) for p in _spans(one, base, along, board) for q in _spans(two, base, along, board)] + [0.0])


def lands(flap, wall):
    """How much of a flap lies on the wall it is glued to, 0 to 1, and how far it stands off."""
    points = [wall.flat(flap.at(x, y)) for x, y in flap.area.exterior.coords]
    shadow = Polygon([p[:2] for p in points])
    if not shadow.is_valid or shadow.area < 0.5 * flap.area.area:
        return 0.0, max(abs(p[2]) for p in points)
    return shadow.intersection(wall.area).area / shadow.area, max(abs(p[2]) for p in points)


def check(name, placed, glued=(), board=BOARD_MM, through=()):
    """Findings for one position: panels that cut through each other, and flaps that miss the wall they are glued to."""
    rows, allowed = list(placed), {frozenset(pair) for pair in through}
    by_name = {f"{p.pack}:{p.name}": p for p in rows}
    for number, one in enumerate(rows):
        for two in rows[number + 1:]:
            pair = f"{one.pack}:{one.name}", f"{two.pack}:{two.name}"
            length = 0 if frozenset(pair) in allowed else crossing(one, two, board)
            if length > board:
                yield {"kind": "fold-crossing", "panel": pair[0], "other": pair[1], "pose": name, "measured_mm": round(length, 1), "limit_mm": 0,
                       "advice": "one panel cuts through the other; change the blank or the angle"}
    for flap, wall in glued:
        missing = [n for n in (flap, wall) if n not in by_name]
        if missing:
            raise FoldError(f"{name}: glued names {', '.join(missing)}, which is not in this position")
        share, off = lands(by_name[flap], by_name[wall])
        if share < LANDS or off > 2 * board:
            yield {"kind": "glue-misses", "panel": flap, "other": wall, "pose": name, "measured_mm": round(off, 1), "limit_mm": 2 * board,
                   "advice": f"{share:.0%} of the flap lies on the wall and it stands off by up to {off:.1f} mm; it must lie flat on it"}
