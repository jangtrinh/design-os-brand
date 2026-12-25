"""Where a print may stand on a shirt, a bag, a mug, a cup or a bottle.

Plain numbers in mm, without Blender. The check `goods` and the picture studio read the same ones, so a print that passes here can be shown there.
They describe the usual cut of each thing, not one maker's: ask the maker for the real area and write it into `area_mm`.
"""
from math import pi

SIZES = {
    "shirt": {"chest": 580, "long": 720, "sleeve": "short"},
    "bag": {"wide": 380, "high": 420, "handle": 300, "strap": 28},
    "mug": {"wide": 82, "high": 96},
    "cup": {"wide": 84, "high": 90},
    "bottle": {"wide": 70, "high": 235},
    "cap": {"round": 580, "front": 105},
}
FACES = {"shirt": ("back", "front", "side"), "bag": ("front", "back", "side"), "mug": ("round",), "cup": ("round",), "bottle": ("round",), "cap": ("front", "back", "side")}
PROCESSES = {
    "shirt": ("screen-print", "dtf", "dtg", "embroidery", "woven"), "bag": ("screen-print", "dtf", "embroidery", "woven"), "cap": ("embroidery", "screen-print", "dtf", "woven"),
    "mug": ("sublimation", "uv-print", "screen-print"), "cup": ("sublimation", "uv-print", "screen-print"), "bottle": ("engraving", "uv-print", "screen-print"),
}
PLACED = ("shirt", "bag", "mug", "cup", "bottle")               # the panels of a cap are curved; its maker in the studio measures them
NECK, LONG = {"back": 24, "front": 84}, 720.0                   # how deep the neck of a shirt dips, on a shirt this long
HEM, EDGE, SEWN, STRAP_AT = 26.0, 9.0, 58.0, 0.2                # a bag: hem round the mouth, bare edge at a seam, sewn end of a handle, its place as a share of the width
WALL = {"mug": 4.0, "cup": 3.2, "bottle": 1.5}
LID, SHOULDER, FOOT = 32.0, 30.0, {"mug": 7.0, "cup": 7.0, "bottle": 8.0}   # a bottle: its lid and the curve below; how much of a wall curves in at the foot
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
    return size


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
        fits = process == "woven" and right - left <= 30 and down >= 0 and foot <= size["long"] - 320
        return None if fits else "the side seam takes a woven label up to 30 mm wide"
    half, lowest = size["chest"] / 2 - 10, size["long"] - 35 - collar(face, size["long"])
    if left < -half or right > half or down < 0 or foot > lowest:
        return f"it does not fit on the {face}: it covers {left:g} to {right:g} mm across and {down:g} to {foot:.4g} mm below the collar; free is from {-half:g} to {half:g} and from 0 to {lowest:.0f}"
    return None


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
