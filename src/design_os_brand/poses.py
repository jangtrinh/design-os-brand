"""Show a pack in space from its print artwork, in as many positions as it opens. Nothing is redrawn.

A poses file lists faces. Each face puts one panel of one surface in space: where its top left corner stands,
which way its width runs and which way its height runs, as (across, away, up) in millimetres.
The unprinted side shows by itself when a face is turned away.
"""
import json
from math import cos, radians, sin

from design_os_brand import compose, dieline, record as rec, svg

TURN, TILT, GAP = 32, 22, 24
BOARD = "#f3f1ec"
PANEL = {"surface", "panel", "at", "across", "down"}
SHAPE = {"points", "fill"}
MORE = {"layer", "inside", "shade"}
EVEN = 1e-3


class PoseError(Exception):
    """The poses file cannot be shown. The message says what to change."""


def _dot(a, b):
    return sum(p * q for p, q in zip(a, b))


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


class Camera:
    """Where the viewer stands. The light comes with the viewer, so the back of a pack is as clear as its front."""

    def __init__(self, turn=TURN, tilt=TILT):
        swing = radians(turn - TURN)
        self.light = (0.18 * cos(swing) + 0.86 * sin(swing), 0.18 * sin(swing) - 0.86 * cos(swing), 0.48)
        turn, tilt = radians(turn), radians(tilt)
        self.right = (cos(turn), sin(turn), 0)
        self.up = (-sin(turn) * sin(tilt), cos(turn) * sin(tilt), cos(tilt))
        self.near = (sin(turn) * cos(tilt), -cos(turn) * cos(tilt), sin(tilt))

    def seen(self, point):
        return _dot(point, self.right), -_dot(point, self.up)


def _along(name, face):
    """The two directions of a face must be square to each other and one millimetre long, or the print would stretch."""
    a, d = face["across"], face["down"]
    if abs(_dot(a, a) - 1) > EVEN or abs(_dot(d, d) - 1) > EVEN or abs(_dot(a, d)) > EVEN:
        raise PoseError(f"{name}: across and down must be square to each other and have length 1")
    return a, d


def _fields(name, face):
    needed = PANEL if "surface" in face else SHAPE
    wrong = sorted((set(face) - needed - MORE) | (needed - set(face)))
    if wrong:
        raise PoseError(f"{name}: a face needs {', '.join(sorted(needed))} and may have {', '.join(sorted(MORE))}; look at {', '.join(wrong)}")


def _path(area, place=lambda p: p):
    rings = [area.exterior, *area.interiors]
    return "".join("M" + "L".join(f"{x:.3f} {y:.3f}" for x, y in map(place, ring.coords[:-1])) + "Z" for ring in rings)


class _Stage:
    """Everything the faces share: the camera, the dielines and the artwork, each put in the file once."""

    def __init__(self, folder, data, camera):
        self.folder, self.data, self.camera, self.boxes, self.defs = folder, data, camera, {}, []

    def box(self, ident):
        if ident not in self.boxes:
            surface = compose.find_surface(self.data, ident)
            cut = surface["dieline"]
            self.boxes[ident] = dieline.read(rec.inside(self.folder, cut["svg"]), cut["style"], cut["size_mm"])
            text = rec.inside(self.folder, surface["artwork"]).read_text(encoding="utf-8")
            svg.read_text(text)
            body = text[text.index(">", text.index("<svg")) + 1:text.rindex("</svg>")].replace(' id="', ' data-id="')
            self.defs.append(f'<g id="art-{ident}">{body}</g>')
        return self.boxes[ident]

    def colour(self, role):
        for colour in self.data["colours"]:
            if colour["role"] == role:
                return compose.hex_of(colour["srgb"])
        if role.startswith("#"):
            return role
        raise PoseError(f"no colour has the role {role}")

    def shade(self, normal, face):
        """Light falls from the front and above. A face that turns away from it gets darker."""
        if "shade" in face:
            return face["shade"]
        return round(max(0.0, min(0.24, 0.17 * (0.86 - _dot(normal, self.camera.light)))), 3)

    def panel(self, name, face):
        box = self.box(face["surface"])
        if face["panel"] not in box.panels:
            raise PoseError(f"{name}: {face['surface']} has no panel {face['panel']}; it has {', '.join(box.panels)}")
        area, (a, d) = box.panels[face["panel"]], _along(name, face)
        left, top = area.bounds[:2]

        def place(p):
            x, y = p[0] - left, p[1] - top
            return self.camera.seen([at + x * i + y * j for at, i, j in zip(face["at"], a, d)])
        printed = _cross(d, a)
        front = _dot(printed, self.camera.near) > 0
        normal = printed if front else tuple(-v for v in printed)
        edge, ident = _path(area, place), f"clip-{face['surface']}-{face['panel']}"
        out = f'<path d="{edge}" fill="{self.colour(face["inside"]) if "inside" in face and not front else BOARD if not front else "#ffffff"}" fill-rule="evenodd"/>'
        if front:
            if not any(f'id="{ident}"' in part for part in self.defs):
                self.defs.append(f'<clipPath id="{ident}"><path d="{_path(area)}" clip-rule="evenodd"/></clipPath>')
            (x0, y0), (x1, y1), (x2, y2) = (place(p) for p in ((left, top), (left + 1, top), (left, top + 1)))
            m = (x1 - x0, y1 - y0, x2 - x0, y2 - y0)
            m += (x0 - m[0] * left - m[2] * top, y0 - m[1] * left - m[3] * top)
            out += (f'<g transform="matrix({" ".join(f"{v:.6f}" for v in m)})"><g clip-path="url(#{ident})">'
                    f'<use href="#art-{face["surface"]}"/></g></g>')
        out += (f'<path d="{edge}" fill="#000000" fill-opacity="{self.shade(normal, face)}" fill-rule="evenodd" stroke="#000000" '
                'stroke-opacity="0.2" stroke-width="0.25" stroke-linejoin="round"/>')
        middle = area.representative_point() if area.interiors else area.centroid
        spot = [at + (middle.x - left) * i + (middle.y - top) * j for at, i, j in zip(face["at"], a, d)]
        return out, [place(p) for p in area.exterior.coords], _dot(spot, self.camera.near)

    def shape(self, name, face):
        """A plain flat shape, for what is not printed here: a pouch, a rib, a cord."""
        points = face["points"]
        if len(points) < 3:
            raise PoseError(f"{name}: a shape needs three points or more")
        seen = [self.camera.seen(p) for p in points]
        flat = " ".join(f"{x:.3f},{y:.3f}" for x, y in seen)
        out = (f'<polygon points="{flat}" fill="{self.colour(face["fill"])}" stroke="#000000" stroke-opacity="0.25" stroke-width="0.25" stroke-linejoin="round"/>'
               f'<polygon points="{flat}" fill="#000000" fill-opacity="{face.get("shade", 0)}"/>')
        return out, seen, _dot([sum(v) / len(points) for v in zip(*points)], self.camera.near)


def view(folder, pose, data=None, prefix=""):
    """One position. Returns (definitions, drawing, bounds)."""
    data = data or rec.load(folder)
    name = pose.get("name", "pose")
    stage, drawn, seen = _Stage(folder, data, Camera(pose.get("turn", TURN), pose.get("tilt", TILT))), [], []
    for number, face in enumerate(pose["faces"], 1):
        here = f"{name}, face {number}"
        _fields(here, face)
        text, points, near = (stage.panel if "surface" in face else stage.shape)(here, face)
        drawn.append((face.get("layer", 0), near, number, text))
        seen += points
    if not drawn:
        raise PoseError(f"{name}: a pose needs at least one face")
    xs, ys = [p[0] for p in seen], [p[1] for p in seen]
    body = "".join(text for *_, text in sorted(drawn, key=lambda row: row[:3]))
    defs = "".join(stage.defs)
    for word in ("art-", "clip-"):
        defs, body = defs.replace(f'id="{word}', f'id="{prefix}{word}'), body.replace(f"#{word}", f"#{prefix}{word}")
    return defs, body, (min(xs), min(ys), max(xs), max(ys))


def load(folder, file):
    path = rec.inside(folder, file)
    try:
        plan = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise PoseError(f"{file} is not valid JSON at line {error.lineno}: {error.msg}") from None
    if not isinstance(plan, dict) or not plan.get("poses"):
        raise PoseError(f"{file} needs a list called poses with at least one pose")
    return plan["poses"]


def sheet(folder, file):
    """Every position side by side, all at one scale and standing on one line."""
    data, parts, x = rec.load(folder), [], 0.0
    views = [view(folder, pose, data, f"p{n}-") for n, pose in enumerate(load(folder, file), 1)]
    high = max(b[3] - b[1] for *_, b in views)
    for defs, body, (left, _, right, bottom) in views:
        parts.append(f'<defs>{defs}</defs><g transform="translate({x - left:.3f} {high - bottom:.3f})">{body}</g>')
        x += right - left + GAP
    wide = x - GAP
    page = f"{-GAP / 2:g} {-GAP / 2:g} {wide + GAP:.3f} {high + GAP:.3f}"
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{page}">{"".join(parts)}</svg>\n'
