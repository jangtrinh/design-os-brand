"""Show a pack in space from its print artwork, in as many positions as it opens. Nothing is redrawn.

A poses file lists positions. Each one lists packs, folded from their dielines by `fold`, and plain shapes for what
is not printed here, such as a pouch or a cord. The unprinted side shows by itself when a panel is turned away.
Points in space are (across, away, up) in millimetres.
"""
import json
from dataclasses import dataclass
from math import cos, radians, sin

from shapely import make_valid
from shapely.geometry import Polygon

from design_os_brand import compose, dieline, fold, record as rec, svg
from design_os_brand.fold import FoldError, cross, dot

TURN, TILT, GAP = 32, 22, 24
BOARD = "#f3f1ec"
PACK = {"surface", "root", "at", "across", "down"}
PACK_MORE = {"id", "folds", "layer", "layers", "hide", "shades", "inside"}
SHAPE = {"points", "fill"}
SHAPE_MORE = {"layer", "shade", "edge"}
POSE = {"name", "turn", "tilt", "packs", "shapes", "glued", "through"}
EVEN, LEVEL = 1e-3, 0.02


class PoseError(Exception):
    """The poses file cannot be shown. The message says what to change."""


@dataclass
class Face:
    """One flat piece of the picture: what it looks like, where it is on the page, and how near each point of it is."""
    title: str
    text: str
    page: object
    normal: tuple
    zero: tuple
    layer: float
    turned_to_us: bool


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
        return dot(point, self.right), -dot(point, self.up)

    def depth(self, face, x, y):
        """How near the point of a face is that the page shows at x, y."""
        start = [x * r - y * u for r, u in zip(self.right, self.up)]
        return dot([z - s for z, s in zip(face.zero, start)], face.normal) / dot(self.near, face.normal)


def _fields(name, entry, needed, more):
    wrong = sorted((set(entry) - needed - more) | (needed - set(entry)))
    if wrong:
        raise PoseError(f"{name} needs {', '.join(sorted(needed))} and may have {', '.join(sorted(more))}; look at {', '.join(wrong)}")


def _square(name, pack):
    a, d = pack["across"], pack["down"]
    if abs(dot(a, a) - 1) > EVEN or abs(dot(d, d) - 1) > EVEN or abs(dot(a, d)) > EVEN:
        raise PoseError(f"{name}: across and down must be square to each other and have length 1")


def _path(area, place=lambda p: p):
    rings = [area.exterior, *area.interiors]
    return "".join("M" + "L".join(f"{x:.3f} {y:.3f}" for x, y in map(place, ring.coords[:-1])) + "Z" for ring in rings)


class Stage:
    """Everything the positions of one file share: the record, the dielines and the artwork, each read once."""

    def __init__(self, folder, data=None, drawn=None):
        """`drawn` names the artwork the page already holds: {surface: id}. A page holds each artwork once, however many positions show it."""
        self.folder, self.data, self.boxes, self.art, self.clips = folder, data or rec.load(folder), {}, [], {}
        self.drawn = dict(drawn or {})

    def box(self, ident):
        if ident not in self.boxes:
            cut = compose.find_surface(self.data, ident)["dieline"]
            self.boxes[ident] = dieline.read(rec.inside(self.folder, cut["svg"]), cut["style"], cut["size_mm"])
        return self.boxes[ident]

    def fold(self, pose):
        """Every pack of one position, folded: [(entry, {panel: Placed})]."""
        name, done = pose.get("name", "pose"), []
        _fields(name, pose, {"packs"}, POSE)
        for pack in pose["packs"]:
            here = f"{name}, {pack.get('id', pack.get('surface', 'pack'))}"
            _fields(here, pack, PACK, PACK_MORE)
            _square(here, pack)
            done.append((pack, fold.fold(self.box(pack["surface"]), pack)))
        return done

    def findings(self, pose):
        placed = [p for pack, panels in self.fold(pose) for n, p in panels.items() if n not in pack.get("hide", [])]
        return list(fold.check(pose.get("name", "pose"), placed, pose.get("glued", ()), through=pose.get("through", ())))

    def colour(self, role):
        for colour in self.data["colours"]:
            if colour["role"] == role:
                return compose.hex_of(colour["srgb"])
        if role.startswith("#"):
            return role
        raise PoseError(f"no colour has the role {role}")

    def _artwork(self, ident):
        """The id of this artwork on the page."""
        if ident not in self.drawn:
            text = rec.inside(self.folder, compose.find_surface(self.data, ident)["artwork"]).read_text(encoding="utf-8")
            svg.read_text(text)
            body = text[text.index(">", text.index("<svg")) + 1:text.rindex("</svg>")].replace(' id="', ' data-id="')
            self.drawn[ident] = f"art-{ident}"
            self.art.append(f'<g id="{self.drawn[ident]}">{body}</g>')
        return self.drawn[ident]

    def panel(self, camera, pack, spot):
        """One panel of a pack: its print when it looks at us, bare board when it does not."""
        ident, clip = pack["surface"], f"clip-{pack['surface']}-{spot.name}"
        place, front = (lambda p: camera.seen(spot.at(*p))), dot(spot.printed, camera.near) > 0
        normal = spot.printed if front else tuple(-v for v in spot.printed)
        edge = _path(spot.area, place)
        ground = "#ffffff" if front else self.colour(pack["inside"]) if "inside" in pack else BOARD
        text = f'<path d="{edge}" fill="{ground}" fill-rule="evenodd"/>'
        if front:
            shown = self._artwork(ident)
            self.clips[clip] = f'<clipPath id="{clip}"><path d="{_path(spot.area)}" clip-rule="evenodd"/></clipPath>'
            (x0, y0), (x1, y1), (x2, y2) = (place(p) for p in ((0, 0), (1, 0), (0, 1)))
            matrix = " ".join(f"{v:.6f}" for v in (x1 - x0, y1 - y0, x2 - x0, y2 - y0, x0, y0))
            text += f'<g transform="matrix({matrix})"><g clip-path="url(#{clip})"><use href="#{shown}"/></g></g>'
        light = round(max(0.0, min(0.24, 0.17 * (0.86 - dot(normal, camera.light)))), 3)
        text += (f'<path d="{edge}" fill="#000000" fill-opacity="{pack.get("shades", {}).get(spot.name, light)}" fill-rule="evenodd" '
                 'stroke="#000000" stroke-opacity="0.2" stroke-width="0.25" stroke-linejoin="round"/>')
        page = Polygon([place(p) for p in spot.area.exterior.coords], [[place(p) for p in ring.coords] for ring in spot.area.interiors])
        layer = pack.get("layers", {}).get(spot.name, pack.get("layer", 0))
        return Face(f"{spot.pack}:{spot.name}", text, page, spot.printed, spot.zero, layer, front)

    def shape(self, name, camera, entry):
        """A plain flat shape, for what is not printed here."""
        _fields(name, entry, SHAPE, SHAPE_MORE)
        points = entry["points"]
        normal = max((cross([q - p for p, q in zip(points[0], points[i])], [q - p for p, q in zip(points[0], points[i + 1])])
                      for i in range(1, len(points) - 1)), key=lambda n: dot(n, n), default=(0, 0, 0))
        if dot(normal, normal) < EVEN:
            raise PoseError(f"{name}: a shape needs three points that are not on one line")
        seen = [camera.seen(p) for p in points]
        flat = " ".join(f"{x:.3f},{y:.3f}" for x, y in seen)
        text = (f'<polygon points="{flat}" fill="{self.colour(entry["fill"])}"/><polygon points="{flat}" fill="#000000" fill-opacity="{entry.get("shade", 0)}" '
                f'stroke="{self.colour(entry["edge"]) if "edge" in entry else "#000000"}" stroke-opacity="{1 if "edge" in entry else 0.25}" '
                'stroke-width="0.3" stroke-linejoin="round"/>')
        return Face(name, text, Polygon(seen), normal, tuple(points[0]), entry.get("layer", 0), True)


def _behind(camera, one, two, glued):
    """True when face `one` must be drawn before face `two`, False for the other way, None when it does not matter."""
    if one.layer != two.layer:
        return one.layer < two.layer
    if min(abs(dot(camera.near, f.normal)) / dot(f.normal, f.normal) ** 0.5 for f in (one, two)) < EVEN:
        return None
    over = make_valid(one.page).intersection(make_valid(two.page))
    if over.area < 0.05:
        return None
    spots = [over.representative_point(), *[p.representative_point() for p in getattr(over, "geoms", []) if p.area > 0.05]]
    apart = max((camera.depth(two, p.x, p.y) - camera.depth(one, p.x, p.y) for p in spots), key=abs)
    if abs(apart) > LEVEL:
        return apart > 0
    # a glued flap lies behind the printed side of its wall
    if (one.title, two.title) in glued:
        return two.turned_to_us
    return not one.turned_to_us if (two.title, one.title) in glued else None


def _order(camera, faces, glued):
    """Far faces first. Where the faces overlap in a ring, the one whose middle is farthest goes first."""
    before = {n: set() for n in range(len(faces))}
    for i, one in enumerate(faces):
        for j in range(i + 1, len(faces)):
            told = _behind(camera, one, faces[j], glued)
            if told is not None:
                before[j if told else i].add(i if told else j)
    far = [camera.depth(f, *f.page.centroid.coords[0]) if abs(dot(camera.near, f.normal)) > EVEN else 0 for f in faces]
    rows = []
    while before:
        free = [n for n, needs in before.items() if not needs] or list(before)
        pick = min(free, key=lambda n: (far[n], n))
        rows.append(pick)
        del before[pick]
        for needs in before.values():
            needs.discard(pick)
    return [faces[n] for n in rows]


def view(stage, pose, prefix=""):
    """One position. Returns (definitions, drawing, bounds)."""
    camera, name = Camera(pose.get("turn", TURN), pose.get("tilt", TILT)), pose.get("name", "pose")
    stage.art, stage.clips = [], {}
    faces = [stage.panel(camera, pack, spot) for pack, panels in stage.fold(pose) for n, spot in panels.items() if n not in pack.get("hide", [])]
    faces += [stage.shape(f"{name}, shape {n}", camera, entry) for n, entry in enumerate(pose.get("shapes", []), 1)]
    if not faces:
        raise PoseError(f"{name}: a position needs at least one panel or shape")
    body = "".join(f.text for f in _order(camera, faces, {tuple(pair) for pair in pose.get("glued", ())}))
    clips = "".join(stage.clips.values()).replace('id="clip-', f'id="{prefix}clip-')
    defs, body = "".join(stage.art) + clips, body.replace("#clip-", f"#{prefix}clip-")
    edges = [f.page.bounds for f in faces]
    return defs, body, (min(b[0] for b in edges), min(b[1] for b in edges), max(b[2] for b in edges), max(b[3] for b in edges))


def load(folder, file):
    path = rec.inside(folder, file)
    try:
        plan = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise PoseError(f"{file} is not valid JSON at line {error.lineno}: {error.msg}") from None
    if not isinstance(plan, dict) or set(plan) != {"poses"} or not plan["poses"]:
        raise PoseError(f"{file} needs one list called poses, with at least one position")
    return plan["poses"]


def check(folder, file, data=None):
    """Findings of every position in a poses file."""
    stage = Stage(folder, data)
    return [found for pose in load(folder, file) for found in stage.findings(pose)]


def row(folder, file, data=None, drawn=None):
    """Every position side by side, at one scale and standing on one line. Returns (drawing, width, height) in millimetres."""
    stage, parts, x = Stage(folder, data, drawn), [], 0.0
    views = [view(stage, pose, f"p{n}-") for n, pose in enumerate(load(folder, file), 1)]
    high = max(b[3] - b[1] for *_, b in views)
    for defs, body, (left, _, right, bottom) in views:
        parts.append(f'<defs>{defs}</defs><g transform="translate({x - left:.3f} {high - bottom:.3f})">{body}</g>')
        x += right - left + GAP
    return "".join(parts), x - GAP, high


def sheet(folder, file):
    drawing, wide, high = row(folder, file)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{-GAP / 2:g} {-GAP / 2:g} {wide + GAP:.3f} {high + GAP:.3f}">'
            f'{drawing}</svg>\n')
