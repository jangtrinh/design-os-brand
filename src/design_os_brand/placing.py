"""Where a print may stand on a shirt, a bag, a mug, a cup or a bottle.

Plain numbers in mm, without Blender. The check `goods` and the picture studio read the same ones, so a print that passes here can be shown there.
They are the studio's own drawing of each thing. No source gives them, and no maker does: write the real measures into `size`, and the largest print
that the maker takes into `area_mm`. A thing of another cut takes a `kind` of its own; then nobody measures where its print stands, and the check says so.
"""
from functools import lru_cache
from math import pi

SIZES = {
    "shirt": {"chest": 580, "long": 720, "sleeve": "short"},
    "bag": {"wide": 380, "high": 420, "handle": 300, "strap": 28},
    "mug": {"wide": 82, "high": 96},
    "cup": {"wide": 84, "high": 90},
    "bottle": {"wide": 70, "high": 235},
    "cap": {"round": 580, "front": 105},
}
DRAWN = {                                                       # the sizes that the studio can draw
    "shirt": {"chest": (380, 760), "long": (520, 900)}, "bag": {"wide": (150, 800), "high": (150, 800), "handle": (80, 1000), "strap": (10, 100)},
    "mug": {"wide": (40, 160), "high": (50, 220)}, "cup": {"wide": (40, 160), "high": (50, 220)}, "bottle": {"wide": (40, 160), "high": (150, 450)},
    "cap": {"round": (500, 660), "front": (85, 130)},
}
SLEEVES = ("short", "long")
FACES = {"shirt": ("back", "front", "side"), "bag": ("front", "back", "side"), "mug": ("round",), "cup": ("round",), "bottle": ("round",), "cap": ("front", "back", "side")}
PROCESSES = {
    "shirt": ("screen-print", "dtf", "dtg", "embroidery", "woven"), "bag": ("screen-print", "dtf", "embroidery", "woven"), "cap": ("embroidery", "screen-print", "dtf", "woven"),
    "mug": ("sublimation", "uv-print", "screen-print"), "cup": ("sublimation", "uv-print", "screen-print"), "bottle": ("engraving", "uv-print", "screen-print"),
}
PLACED = ("shirt", "bag", "mug", "cup", "bottle")               # the panels of a cap are curved; its maker in the studio measures them
NECK, CHEST, LONG = {"back": 24, "front": 84}, 580.0, 720.0     # how deep the neck of a shirt dips, on a shirt this wide and long
SHOULDER_SEAM = ((98, 0), (160, 18), (240, 34), (300, 58))      # its right half, each seam as the four points of a curve: from the neck to the sleeve
SLEEVE_SEAM = ((300, 58), (286, 130), (284, 200), (290, 268))   # and down round the arm to the side seam
SEAM, SHIRT_HEM = 10.0, 35.0                                    # how far a print stays away from a seam, and from the lower edge
HEM, EDGE, SEWN, STRAP_AT = 26.0, 9.0, 58.0, 0.2                # a bag: hem round the mouth, bare edge at a seam, sewn end of a handle, its place as a share of the width
WALL = {"mug": 4.0, "cup": 3.2, "bottle": 1.5}
LID, SHOULDER = 32.0, 30.0                                      # a bottle: its lid and the curve below
CURVE = {"mug": 5.0, "cup": 9.0, "bottle": 4.0}                 # how much of a wall curves in at the foot
FOOT = {"mug": 7.0, "cup": 11.0, "bottle": 8.0}                 # and where a print must end, a little above that
HANDLE_HALF = 11.0                                              # half the width of a mug's handle where it meets the wall


class PlaceError(Exception):
    """This thing cannot be made. The message says what to change."""


def size_of(goods):
    """The size of one thing: what the brand wrote, and the usual size for the rest."""
    kind = goods["kind"]
    if kind not in SIZES:
        raise PlaceError(f"{goods['id']}: no maker for a {kind}; there are {', '.join(SIZES)}")
    unknown = sorted(set(goods.get("size", {})) - set(SIZES[kind]))
    if unknown:
        raise PlaceError(f"{goods['id']}: a {kind} has no size called {', '.join(unknown)}; it has {', '.join(SIZES[kind])}")
    size = {**SIZES[kind], **goods.get("size", {})}
    wrong = [key for key, usual in SIZES[kind].items() if isinstance(usual, (int, float)) and not (isinstance(size[key], (int, float)) and size[key] > 0)]
    if wrong:
        raise PlaceError(f"{goods['id']}: {', '.join(wrong)} must be a number of mm")
    for key, (low, high) in DRAWN[kind].items():
        high = min(high, size["wide"] / 8) if key == "strap" else high
        if not low <= size[key] <= high:
            raise PlaceError(f"{goods['id']}: the studio draws a {kind} with `{key}` from {low} to {high:g} mm, not {size[key]:g}; correct it, or give the thing a `kind` of its own")
    if size.get("sleeve", "short") not in SLEEVES:
        raise PlaceError(f"{goods['id']}: a sleeve is {' or '.join(SLEEVES)}, not {size['sleeve']}")
    return size


def curve(points, steps=60):
    """A line of small steps along a curve of four points."""
    for n in range(steps):
        k = n / (steps - 1)
        weights = ((1 - k) ** 3, 3 * (1 - k) ** 2 * k, 3 * (1 - k) * k * k, k ** 3)
        yield tuple(sum(w * p[axis] for w, p in zip(weights, points)) for axis in (0, 1))


def neck_seam(face):
    dip = NECK[face] * 1.32
    return (-98, 0), (-62, dip), (62, dip), (98, 0)


@lru_cache
def body(face, chest, long):
    """The outline of the body of a shirt, seam by seam. The shoulder point of the neck is at a height of 0."""
    half = [*curve(SHOULDER_SEAM), *curve(SLEEVE_SEAM), (CHEST / 2, LONG)]
    whole = [*curve(neck_seam(face)), *half, *((-x, y) for x, y in reversed(half))]
    return tuple((x * chest / CHEST, y * long / LONG) for x, y in whole)


def room(outline, x, y):
    """How far a point lies from the nearest edge of an outline, in mm; below zero when it lies outside."""
    near, within = float("inf"), False
    for (ax, ay), (bx, by) in zip(outline, (*outline[1:], outline[0])):
        dx, dy = bx - ax, by - ay
        along = min(1.0, max(0.0, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy or 1.0)))
        near = min(near, ((x - ax - along * dx) ** 2 + (y - ay - along * dy) ** 2) ** 0.5)
        within ^= (ay > y) != (by > y) and x < dx * (y - ay) / (dy or 1.0) + ax
    return near if within else -near


def collar(face, long):
    """How far the seam of the collar lies below the top of a shirt, in the middle of a face: a print is measured from there."""
    return 0.99 * NECK[face] * long / LONG


def wall(kind, size):
    """The straight part of a mug, a cup or a bottle: its top above the table, and how far below that a print may begin and must end."""
    top = size["high"] - (LID + SHOULDER if kind == "bottle" else 0)
    return top, 0.0 if kind == "bottle" else WALL[kind] / 2 + 0.5, top - FOOT[kind]


def misplaced(goods, one, tall):
    """Why this print cannot stand where the record puts it, or nothing. `tall` is its height in mm."""
    kind, face, wide = goods["kind"], one["face"], one["width_mm"]
    if face not in FACES[kind]:
        return f"a {kind} has no face called {face}; it has {', '.join(FACES[kind])}"
    if one["process"] not in PROCESSES[kind]:
        return f"nobody puts {one['process']} on a {kind} here; choose from {', '.join(PROCESSES[kind])}"
    size, (across, down) = size_of(goods), one["at"]
    left, right, foot = across - wide / 2, across + wide / 2, down + tall
    if kind == "shirt":
        return _on_shirt(size, face, one["process"], left, right, down, foot)
    if kind == "bag":
        return _on_bag(size, face, left, right, down, foot)
    return _on_wall(kind, size, across, wide, down, foot) if kind in WALL else None


def _on_shirt(size, face, process, left, right, down, foot):
    if face == "side":
        fits = process == "woven" and right - left <= 30 and -30 <= left and right <= 30 and down >= 0 and foot <= size["long"] - 320
        return None if fits else "the side seam takes a woven label up to 30 mm wide, and it stands within 30 mm of the seam"
    if down < 0:
        return f"it begins {-down:g} mm above the seam of the collar; a print is measured from there downwards"
    top, outline = collar(face, size["long"]), body(face, size["chest"], size["long"])
    across, below = _steps(left, right), _steps(down, foot)
    edge = [*((x, y) for x in across for y in (down, foot)), *((x, y) for y in below for x in (left, right))]
    x, y = min(edge, key=lambda spot: min(room(outline, spot[0], top + spot[1]) - SEAM, size["long"] - SHIRT_HEM - top - spot[1]))
    if foot > size["long"] - SHIRT_HEM - top or room(outline, x, top + y) < SEAM - 1e-6:
        return (f"it does not fit on the {face}: {x:.0f} mm across and {y:.0f} mm below the collar it is nearer than {SEAM:g} mm to a seam, in the neck, outside the cloth, "
                f"or less than {SHIRT_HEM:g} mm above the lower edge; make it smaller or move it with `at`")
    return None


def _steps(start, end):
    """Points along one side of a print, close enough that no seam slips between two of them."""
    count = max(1, min(400, round((end - start) / 4)))            # 400 steps reach 1.6 m; a wider print leaves every shirt at its corners
    return [start + (end - start) * n / count for n in range(count + 1)]


def _on_bag(size, face, left, right, down, foot):
    if face == "side":
        return "this bag has no side panel to print on; put the print on the front or the back"
    half, lowest = size["wide"] / 2 - EDGE, size["high"] - EDGE
    if left < -half or right > half or down < HEM or foot > lowest:
        return f"it does not fit between its seams: it covers {left:g} to {right:g} mm across and {down:g} to {foot:.4g} mm below the mouth; free is from {-half:g} to {half:g} and from {HEM:g} to {lowest:g}"
    for side in (-1, 1):
        middle = side * STRAP_AT * size["wide"]
        if down < SEWN and left < middle + size["strap"] / 2 and right > middle - size["strap"] / 2:
            return f"it lies under the sewn end of a handle, which reaches {SEWN:g} mm below the mouth; begin lower or move it to the side"
    return None


def _on_wall(kind, size, across, wide, down, foot):
    whole, (_, first, last) = pi * size["wide"], wall(kind, size)
    if wide > whole:
        return f"{wide:g} mm does not go round a wall of {whole:.0f} mm"
    if down < first - 1e-6 or foot > last + 1e-6:
        return f"it runs from {down:g} to {foot:.4g} mm below the top; the straight wall is from {first:g} to {last:g} mm"
    if kind == "mug":
        gap = (across - whole / 4 + whole / 2) % whole - whole / 2
        if abs(gap) < wide / 2 + HANDLE_HALF:
            return f"it runs under the handle, which sits {whole / 4:.0f} mm right of the front; move it left with `at` or make it smaller"
    return None
