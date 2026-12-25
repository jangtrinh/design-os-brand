#!/usr/bin/env python3
"""A model file as a drawing in lines of one width, with everything that is hidden left out.

    python studio/lines.py MODEL.stl OUT.svg --view 32,24 --pen 0.35 --wide 120 --ink "#1a3326"

MODEL is an STL in millimetres, z up. `--view` is front, back, left, right, top or under, or two numbers: the turn round the model and the tilt
from above, in degrees. A line is drawn where two faces meet at more than `--angle` degrees, and round the outline. Nothing is guessed: a rounded
edge without a corner has no line of its own, so model the corner that you want to see. The lines are written as shapes, not as strokes, so
`design-os-brand goods` and `design-os-brand mark` measure their real width. `--wide` sets the width of the drawing in mm after it is made; the
pen keeps its width. It needs numpy.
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

DOTS = 1400                                                     # dots of the depth picture along the longer side of the view
NEAR = 1.5                                                      # how far behind the nearest face, in dots, a point still counts as seen
SHORT = 9.0                                                     # a visible piece shorter than this many dots is dust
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
    return found


def seen_from(view):
    """Three directions: right on the paper, down the paper, and towards the eye."""
    turn, tilt = np.radians(view)
    right = np.array([np.cos(turn), np.sin(turn), 0])
    eye = np.array([np.sin(turn) * np.cos(tilt), -np.cos(turn) * np.cos(tilt), np.sin(tilt)])
    return np.array([right, -np.cross(eye, right), eye])


def depth(corners, low, dot, shape):
    """For each dot of the view, how near the nearest face comes to the eye."""
    out = np.full(shape, -np.inf)
    for flat in corners:
        a = (flat[:, :2] - low) / dot
        (x0, y0), (x1, y1) = np.floor(a.min(0)).astype(int), np.ceil(a.max(0)).astype(int)
        (ax, ay), (bx, by), (cx, cy) = a
        area = (bx - ax) * (cy - ay) - (cx - ax) * (by - ay)
        if abs(area) < 1e-9:
            continue
        x, y = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1))
        u = ((x - ax) * (cy - ay) - (cx - ax) * (y - ay)) / area
        v = ((bx - ax) * (y - ay) - (x - ax) * (by - ay)) / area
        inside = (u >= -1e-6) & (v >= -1e-6) & (u + v <= 1 + 1e-6)
        height = flat[0, 2] + u * (flat[1, 2] - flat[0, 2]) + v * (flat[2, 2] - flat[0, 2])
        part = out[y0:y1 + 1, x0:x1 + 1]
        np.maximum(part, np.where(inside, height, -np.inf), out=part)
    return out


def edges(corners, angle):
    """The edges worth a line: a corner between two faces, an open edge, and the outline where the model turns away."""
    normals = np.cross(corners[:, 2] - corners[:, 0], corners[:, 1] - corners[:, 0])      # the paper runs downwards, so the order is turned
    long = np.linalg.norm(normals, axis=1)
    corners, normals = corners[long > 1e-9], normals[long > 1e-9] / long[long > 1e-9][:, None]
    meets = defaultdict(list)
    for number, flat in enumerate(np.round(corners, 3)):
        for one, two in ((0, 1), (1, 2), (2, 0)):
            meets[tuple(sorted((tuple(flat[one]), tuple(flat[two]))))].append(number)
    least = np.cos(np.radians(angle))
    for (one, two), faces in meets.items():
        near = normals[faces]
        corner = len(faces) != 2 or near[0] @ near[1] < least
        outline = len(faces) == 2 and (near[0, 2] > 1e-6) != (near[1, 2] > 1e-6)
        if (corner or outline) and near[:, 2].max() > -1e-6:
            yield np.array(one), np.array(two)


def lines(triangles, view, angle=24.0):
    """Every line that the eye sees, joined, in mm on the paper."""
    corners = triangles @ seen_from(view).T
    low, high = corners.reshape(-1, 3).min(0)[:2], corners.reshape(-1, 3).max(0)[:2]
    dot = max(high - low) / DOTS
    if dot <= 0:
        raise ModelError("the model has no size in this view")
    low = low - 3 * dot
    wide, tall = (np.ceil((high - low) / dot) + 4).astype(int)
    front, out = depth(corners, low, dot, (tall, wide)), []
    for one, two in edges(corners, angle):
        long = np.linalg.norm((two - one)[:2])
        if long < dot / 2:
            continue
        steps = max(2, int(long / dot * 1.2))
        spots = one + (two - one) * ((np.arange(steps) + 0.5) / steps)[:, None]
        at, seen = np.round((spots[:, :2] - low) / dot).astype(int), np.zeros(steps, bool)
        for right in (-1, 0, 1):
            for down in (-1, 0, 1):
                seen |= spots[:, 2] >= front[np.clip(at[:, 1] + down, 0, tall - 1), np.clip(at[:, 0] + right, 0, wide - 1)] - NEAR * dot
        turns = np.flatnonzero(np.diff(np.r_[False, seen, False].astype(int)))
        for start, stop in zip(turns[::2], turns[1::2]):
            if (stop - start) * long / steps > min(SHORT * dot, long * 0.9):
                out.append(LineString([(one + (two - one) * share / steps)[:2] for share in (start, stop)]))
    if not out:
        raise ModelError("no line can be seen; try a smaller --angle or another --view")
    found = unary_union(out)
    return found if found.geom_type == "LineString" else linemerge(found)


def drawing(found, pen, ink, wide=None):
    """The lines as shapes of one width, in an SVG whose unit is a millimetre."""
    left, top, right, bottom = found.bounds
    if wide:
        if wide <= pen:
            raise ModelError(f"--wide {wide} leaves no room for a pen of {pen} mm")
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


def main():
    ask = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ask.add_argument("model")
    ask.add_argument("out")
    ask.add_argument("--view", type=looking, default=(32.0, 24.0))
    ask.add_argument("--pen", type=float, default=0.35, help="width of the line in mm")
    ask.add_argument("--wide", type=float, help="width of the finished drawing in mm")
    ask.add_argument("--angle", type=float, default=24.0, help="the smallest corner that gets a line, in degrees")
    ask.add_argument("--ink", default="#111111")
    say = ask.parse_args()
    try:
        found = lines(load(say.model), say.view, say.angle)
        Path(say.out).write_text(drawing(found, say.pen, say.ink, say.wide), encoding="utf-8")
    except (ModelError, OSError) as error:
        sys.exit(str(error))
    print(f"wrote {say.out}, {found.length:.0f} mm of line before scaling")


if __name__ == "__main__":
    main()
