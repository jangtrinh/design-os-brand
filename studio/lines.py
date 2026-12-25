#!/usr/bin/env python3
"""A model file as a drawing in lines of one width, with everything that is hidden left out.

    python studio/lines.py MODEL.stl OUT.svg --view 32,24 --pen 0.35 --wide 120 --ink "#1a3326"

MODEL is an STL in millimetres, z up. `--view` is front, back, left, right, top or under, or two numbers: the turn round the model and the tilt
from above, in degrees. A line is drawn where two faces meet at more than `--angle` degrees, and round the outline. Nothing is guessed: a rounded
edge without a corner has no line of its own, so model the corner that you want to see. The lines are written as shapes, not as strokes, so
`design-os-brand goods` and `design-os-brand mark` measure their real width. `--wide` sets the width of the drawing in mm after it is made; the
pen keeps its width.
"""
import argparse
import struct
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
from shapely.affinity import scale as scaled
from shapely.geometry import LineString
from shapely.ops import linemerge, unary_union

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from design_os_brand import own_files, record as rec  # noqa: E402

DOTS = 1400                                                     # dots of the depth picture along the longer side of the view
NEAR = 0.5                                                      # how far behind the nearest face, in dots, a point still counts as seen
SHORT = 9.0                                                     # what is visible and shorter than this many dots, with all that it joins, is dust
TICK = 3.0                                                      # a hidden edge shows this many dots where it goes behind a face
VIEWS = {"front": (0, 0), "right": (90, 0), "back": (180, 0), "left": (270, 0), "top": (0, 90), "under": (0, -90)}


class ModelError(Exception):
    """The model cannot be drawn. The message says what to change."""


def load(path):
    """The triangles of an STL, binary or text, as an array of corners."""
    raw = Path(path).read_bytes()
    count = struct.unpack("<I", raw[80:84])[0] if len(raw) >= 84 else -1
    if len(raw) == 84 + 50 * count:
        kind = np.dtype([("normal", "<f4", 3), ("corners", "<f4", (3, 3)), ("more", "<u2")])
        found = np.frombuffer(raw, dtype=kind, offset=84, count=count)["corners"].astype(float)
    else:
        rows = [line.split()[1:4] for line in raw.decode("utf-8", "replace").splitlines() if line.strip().startswith("vertex")]
        if not rows or len(rows) % 3:
            raise ModelError(f"{path} is no STL file; export the model again as STL, in millimetres")
        found = np.array(rows, float).reshape(-1, 3, 3)
    if not len(found):
        raise ModelError(f"{path} holds no triangle")
    first = {}                                                  # a face that is there twice would give each of its edges a line
    for number, flat in enumerate(np.round(found, 5).tolist()):
        first.setdefault(tuple(sorted(map(tuple, flat))), number)
    return found[list(first.values())]


def seen_from(view):
    """Three directions: right on the paper, down the paper, and towards the eye."""
    turn, tilt = np.radians(view)
    right = np.array([np.cos(turn), np.sin(turn), 0])
    eye = np.array([np.sin(turn) * np.cos(tilt), -np.cos(turn) * np.cos(tilt), np.sin(tilt)])
    return np.array([right, -np.cross(eye, right), eye])


def nearest(corners, low, dot, shape):
    """For each dot of the view, the face nearest to the eye, or -1; and each face as a plane, so that its depth is known beside the middle of a dot too."""
    out, owner = np.full(shape, -np.inf), np.full(shape, -1)
    planes = np.full((len(corners), 5), -np.inf)
    for number, flat in enumerate(corners):
        a = (flat[:, :2] - low) / dot
        (x0, y0), (x1, y1) = np.floor(a.min(0)).astype(int), np.ceil(a.max(0)).astype(int)
        (ax, ay), (bx, by), (cx, cy) = a
        area = (bx - ax) * (cy - ay) - (cx - ax) * (by - ay)
        if abs(area) < 1e-9:
            continue
        up, over = flat[1, 2] - flat[0, 2], flat[2, 2] - flat[0, 2]
        right, down = (up * (cy - ay) - over * (by - ay)) / area, (over * (bx - ax) - up * (cx - ax)) / area
        planes[number] = right, down, flat[0, 2] - right * ax - down * ay, flat[:, 2].min(), flat[:, 2].max()
        x, y = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1))
        u = ((x - ax) * (cy - ay) - (cx - ax) * (y - ay)) / area
        v = ((bx - ax) * (y - ay) - (x - ax) * (by - ay)) / area
        height = flat[0, 2] + u * up + v * over
        part = out[y0:y1 + 1, x0:x1 + 1]
        wins = (u >= -1e-6) & (v >= -1e-6) & (u + v <= 1 + 1e-6) & (height > part)
        part[wins] = height[wins]
        owner[y0:y1 + 1, x0:x1 + 1][wins] = number
    return owner, planes


def edges(corners, angle):
    """The edges worth a line: a corner between two faces, an open edge, and the outline where the model turns away. The third value marks the outline.
    The order of the corners of a face says nothing here, because many files get it wrong: only the place of its third corner counts."""
    normals = np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0])
    corners = corners[np.linalg.norm(normals, axis=1) > 1e-9]
    meets = defaultdict(list)
    for flat in np.round(corners, 3):
        for one, two, third in ((0, 1, 2), (1, 2, 0), (2, 0, 1)):
            meets[tuple(sorted((tuple(flat[one]), tuple(flat[two]))))].append(flat[third])
    least = np.cos(np.radians(angle))
    for (one, two), thirds in meets.items():
        smooth = False
        one, two = np.array(one), np.array(two)
        along = two - one
        if not along.any():
            continue
        if len(thirds) == 2:
            away = [third - one - along * ((third - one) @ along / (along @ along)) for third in thirds]        # from the edge into each face
            flat = -(away[0] @ away[1]) / (np.linalg.norm(away[0]) * np.linalg.norm(away[1]) or 1)
            sides = [along[0] * (third - one)[1] - along[1] * (third - one)[0] for third in thirds]
            one_side = sides[0] * sides[1] >= 0 and any(abs(side) > 1e-9 for side in sides)                      # both faces lie on one side on the paper
            smooth = flat >= least
            if smooth and not one_side:
                continue
        yield one, two, smooth


def lines(triangles, view, angle=24.0):
    """Every line that the eye sees, joined, in mm on the paper."""
    corners = triangles @ seen_from(view).T
    low, high = corners.reshape(-1, 3).min(0)[:2], corners.reshape(-1, 3).max(0)[:2]
    dot = max(high - low) / DOTS
    if dot <= 0:
        raise ModelError("the model has no size in this view")
    low = low - 3 * dot
    wide, tall = (np.ceil((high - low) / dot) + 4).astype(int)
    (owner, planes), out, turned, legs = nearest(corners, low, dot, (tall, wide)), [], set(), []
    for one, two, smooth in edges(corners, angle):
        long = np.linalg.norm((two - one)[:2]) / dot
        if long < 1e-6:                                             # it points at the eye
            continue
        steps = max(1, int(long * 1.2))
        spots = one + (two - one) * ((np.arange(steps) + 0.5) / steps)[:, None]
        x, y = ((spots[:, :2] - low) / dot).T
        seen = np.zeros(steps, bool)
        for right in (-1, 0, 1):
            for down in (-1, 0, 1):
                face = owner[np.clip(np.round(y).astype(int) + down, 0, tall - 1), np.clip(np.round(x).astype(int) + right, 0, wide - 1)]
                plane = planes[face]
                front = np.clip(plane[:, 0] * x + plane[:, 1] * y + plane[:, 2], plane[:, 3], plane[:, 4])
                seen |= (face < 0) | (spots[:, 2] >= front - NEAR * dot)
        turns = np.flatnonzero(np.diff(np.r_[False, seen, False].astype(int)))
        for start, stop in zip(turns[::2], turns[1::2]):
            whole, joins, size = stop - start == steps, start == 0 or stop == steps, (stop - start) * long / steps
            if not whole and size <= (TICK if joins else SHORT):
                continue
            piece = LineString([(one + (two - one) * share / steps)[:2] for share in (start, stop)])
            if smooth and not whole and size <= SHORT:
                legs.append(piece)
                continue
            out.append(piece)
            if smooth:
                turned.update(_ends(piece))
    out += [leg for leg in legs if turned & set(_ends(leg))]       # alone at the rim of a small hole it is the wall that goes down, not an outline
    out = _without_dust(out, SHORT * dot)
    if not out:
        raise ModelError("no line can be seen; try a smaller --angle or another --view")
    found = unary_union(out)
    return found if found.geom_type == "LineString" else linemerge(found)


def _ends(piece):
    return [tuple(np.round(at, 3)) for at in piece.coords]


def _without_dust(pieces, least):
    """The pieces that belong to something as long as `least`. A round hole is many short pieces, so a piece alone says nothing."""
    home = {}

    def root(key):
        while home.setdefault(key, key) != key:
            key = home[key]
        return key
    ends = [_ends(piece) for piece in pieces]
    for one, two in ends:
        home[root(one)] = root(two)
    total = defaultdict(float)
    for piece, (one, _) in zip(pieces, ends):
        total[root(one)] += piece.length
    return [piece for piece, (one, _) in zip(pieces, ends) if total[root(one)] >= least]


def drawing(found, pen, ink, wide=None):
    """The lines as shapes of one width, in an SVG whose unit is a millimetre."""
    left, top, right, bottom = found.bounds
    if not pen > 0:
        raise ModelError(f"--pen {pen} draws nothing; write a width in mm")
    if wide is not None and not right > left:
        raise ModelError("the model is only one line high in this view, so --wide cannot size it; turn the view")
    if wide is not None:
        if wide <= pen:
            raise ModelError(f"--wide {wide:g} leaves no room for a pen of {pen} mm")
        k = (wide - pen) / (right - left)
        found = scaled(found, k, k, origin=(left, top))
        left, top, right, bottom = found.bounds
    shape = found.buffer(pen / 2, quad_segs=8)
    rings = [ring for area in getattr(shape, "geoms", [shape]) for ring in (area.exterior, *area.interiors)]
    path = "".join("M" + "L".join(f"{x - left + pen / 2:.3f} {y - top + pen / 2:.3f}" for x, y in list(ring.coords)[:-1]) + "Z" for ring in rings)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {right - left + pen:.3f} {bottom - top + pen:.3f}">'
            f'<path fill="{ink}" fill-rule="evenodd" d="{path}"/></svg>\n')


def looking(text):
    try:
        turn, tilt = VIEWS[text] if text in VIEWS else (float(v) for v in text.split(","))
    except ValueError:
        raise argparse.ArgumentTypeError(f"{text!r}: write one of {', '.join(VIEWS)}, or TURN,TILT in degrees") from None
    return turn, tilt


def length(text):
    try:
        found = float(text)
    except ValueError:
        found = np.nan
    if not 0 < found < 10000:
        raise argparse.ArgumentTypeError(f"{text!r}: write a width in mm, such as 0.35")
    return found


def main():
    ask = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ask.add_argument("model")
    ask.add_argument("out")
    ask.add_argument("--view", type=looking, default=(32.0, 24.0))
    ask.add_argument("--pen", type=length, default=0.35, help="width of the line in mm")
    ask.add_argument("--wide", type=length, help="width of the finished drawing in mm")
    ask.add_argument("--angle", type=float, default=24.0, help="the smallest corner that gets a line, in degrees")
    ask.add_argument("--ink", default="#111111")
    say = ask.parse_args()
    try:
        own_files.guard("lines.py", say.out)
        found = lines(load(say.model), say.view, say.angle)
        Path(say.out).write_text(drawing(found, say.pen, say.ink, say.wide), encoding="utf-8")
        own_files.written("lines.py", say.out)
    except (ModelError, rec.RecordError, OSError) as error:
        sys.exit(str(error))
    print(f"wrote {say.out}, {found.length:.0f} mm of line before scaling")


if __name__ == "__main__":
    main()
