"""Read artwork SVG as filled areas. Anything a press or a cutter cannot take as plain shapes is refused."""
import math
import re
from dataclasses import dataclass
from pathlib import Path
from xml.etree import ElementTree

from fontTools.misc.transform import Identity, Transform
from fontTools.pens.basePen import BasePen
from fontTools.pens.transformPen import TransformPen
from fontTools.svgLib.path import parse_path
from shapely import make_valid
from shapely.geometry import LineString, Polygon
from shapely.ops import polygonize, unary_union

from design_os_brand import record as rec

SVG = "{http://www.w3.org/2000/svg}"
CURVE_STEPS = 32
SHAPES = {"path", "rect", "circle", "ellipse", "polygon"}
SILENT = {"title", "desc", "metadata"}
GROUPS = {"svg", "g"}
BANNED = {"style", "class", "filter", "mask", "clip-path", "opacity", "fill-opacity", "href", "marker-end"}
HEX = re.compile(r"^#([0-9a-f]{3}|[0-9a-f]{6})$")
NUMBER = re.compile(r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?")
SIDE = re.compile(r"([0-9]*\.?[0-9]+(?:e[+-]?[0-9]+)?)\s*([a-z]*)", re.I)     # a length such as 60, 60mm or 60.5px; a share of the page says nothing
UNITS = {"": 1, "px": 1, "pt": 4 / 3, "pc": 16, "in": 96, "cm": 96 / 2.54, "mm": 96 / 25.4, "q": 96 / 101.6}    # one of each in px
SAME_SHAPE = 0.005                                              # a tolerance of the sum, for sizes written with few digits
HOLDS = {"matrix": (6,), "translate": (1, 2), "scale": (1, 2), "rotate": (1, 3), "skewX": (1,), "skewY": (1,)}    # how many numbers each one takes
MOVE = re.compile(r"(matrix|translate|scale|rotate|skewX|skewY)\s*\(([^)]*)\)")


class SvgError(Exception):
    """The file holds something that is not a plain filled shape."""


@dataclass
class Shape:
    area: object
    fill: str
    groups: tuple
    contours: list
    even_odd: bool
    data: dict


@dataclass
class Drawing:
    view_box: tuple
    shapes: list
    stretch: float = 0                                          # how much `width` and `height` pull the page out of its shape


class _Flat(BasePen):
    """Turns curves into short lines and keeps the curve commands beside them for writing PDF later."""

    def __init__(self):
        super().__init__(None)
        self.lines, self.commands = [], []

    def _moveTo(self, point):
        self.lines.append([point])
        self.commands.append([("m", point)])

    def _lineTo(self, point):
        self.lines[-1].append(point)
        self.commands[-1].append(("l", point))

    def _curveToOne(self, a, b, c):
        start = self.lines[-1][-1]
        for step in range(1, CURVE_STEPS + 1):
            t = step / CURVE_STEPS
            u = 1 - t
            self.lines[-1].append(tuple(
                u ** 3 * start[i] + 3 * u * u * t * a[i] + 3 * u * t * t * b[i] + t ** 3 * c[i] for i in (0, 1)))
        self.commands[-1].append(("c", a, b, c))

    def _closePath(self):
        pass

    def _endPath(self):
        pass


def read(path):
    text = _text(path)
    try:
        return read_text(text)
    except SvgError as error:
        raise SvgError(f"{Path(path).name}: {error}") from None


def _text(path):
    try:
        return rec.text_of(path, SvgError)
    except FileNotFoundError:
        raise SvgError(f"{Path(path).name} does not exist") from None


def page(path):
    """The four numbers of the page, without reading what is drawn on it."""
    box, stretch = _page(_root(_text(path)))
    if stretch:
        raise SvgError(f"{Path(path).name}: `width` and `height` have another shape than the `viewBox`, so the drawing would be pulled out of shape; take them out or correct them")
    return box


def _root(text):
    if "<!DOCTYPE" in text or "<!ENTITY" in text:
        raise SvgError("DOCTYPE and ENTITY are not allowed")
    try:
        return ElementTree.fromstring(text)
    except ElementTree.ParseError as error:
        raise SvgError(f"the file is not valid SVG: {error}") from None


def _page(root):
    """The page, and by how much `width` and `height` pull it: 0 when they agree with it or are not there."""
    box = [float(n) for n in NUMBER.findall(root.get("viewBox", ""))]
    if root.tag != SVG + "svg" or len(box) != 4 or box[2] <= 0 or box[3] <= 0:
        raise SvgError('the svg element needs a viewBox with a real size, such as viewBox="0 0 260 180" for a drawing of 260 by 180')
    sides = [SIDE.fullmatch(root.get(name, "").strip()) for name in ("width", "height")]
    if not all(sides) or not all(side[2].lower() in UNITS and float(side[1]) for side in sides):
        return tuple(box), 0
    wide, high = (float(side[1]) * UNITS[side[2].lower()] for side in sides)
    pull = wide / high / (box[2] / box[3])
    return tuple(box), 0 if abs(pull - 1) < SAME_SHAPE else round(pull, 3)


def read_text(text):
    root = _root(text)
    box, stretch = _page(root)
    problems, found = [], []
    _walk(root, Identity, None, "nonzero", (), problems, found)
    if problems:
        raise SvgError("; ".join(dict.fromkeys(problems)))
    return Drawing(box, found, stretch)


def _attributes(node, tag, problems):
    for name, value in node.attrib.items():
        plain = name.split("}")[-1]
        if plain in BANNED or plain.startswith("on"):
            problems.append(f"<{tag}> uses {plain}")
        elif plain == "stroke" and value.strip() != "none":
            problems.append(f"<{tag}> has a stroke; turn it into an outline first")
        elif "url(" in value:
            problems.append(f"<{tag}> points to url(...)")


def _walk(node, move, fill, rule, groups, problems, found):
    tag = node.tag.split("}")[-1] if isinstance(node.tag, str) else "comment"
    if tag in SILENT or tag == "comment":
        return
    if tag not in SHAPES | GROUPS or not node.tag.startswith(SVG):
        problems.append(f"<{tag}> is not a plain shape")
        return
    before = len(problems)
    _attributes(node, tag, problems)
    if len(problems) > before:
        return
    fill = node.get("fill", fill)
    rule = node.get("fill-rule", rule)
    move = move.transform(_move(node.get("transform", ""), problems))
    if tag in GROUPS:
        inner = groups + (node.get("id"),) if node.get("id") else groups
        for child in node:
            if child.tag == SVG + "svg":
                problems.append("<svg> stands inside another <svg>, which changes its size; put its shapes into a <g> with a transform")
                continue
            _walk(child, move, fill, rule, inner, problems, found)
        return
    if fill == "none":
        return
    if fill is None:
        problems.append(f"<{tag}> has no fill; name its colour")
        return
    colour = fill.strip().lower()
    if not HEX.match(colour):
        problems.append(f"<{tag}> has the fill {fill!r}; use a hex colour")
        return
    if len(colour) == 4:
        colour = "#" + "".join(c * 2 for c in colour[1:])
    pen = _Flat()
    try:
        parse_path(_path_data(node, tag), TransformPen(pen, move))
    except Exception as error:
        problems.append(f"<{tag}> has path data that cannot be read ({type(error).__name__})")
        return
    area = fill_area(pen.lines, rule == "evenodd")
    if area.is_empty:
        problems.append(f"<{tag}> encloses no area")
        return
    own = groups + (node.get("id"),) if node.get("id") else groups
    data = {name[5:]: value for name, value in node.attrib.items() if name.startswith("data-")}
    found.append(Shape(area, colour, own, pen.commands, rule == "evenodd", data))


def _move(text, problems):
    total = Identity
    rest = MOVE.sub("", text).strip(" ,\n\t")
    if rest:
        problems.append(f"transform {text!r} cannot be read")
        return total
    for name, inner in MOVE.findall(text):
        v = [float(n) for n in NUMBER.findall(inner)]
        if len(v) not in HOLDS[name]:
            problems.append(f"transform {text!r} cannot be read")
        elif name == "matrix":
            step = Transform(*v)
        elif name == "translate":
            step = Transform(1, 0, 0, 1, v[0], v[1] if len(v) > 1 else 0)
        elif name == "scale":
            step = Transform(v[0], 0, 0, v[1] if len(v) > 1 else v[0], 0, 0)
        elif name == "rotate":
            x, y = v[1:3] if len(v) == 3 else (0, 0)
            step = Identity.translate(x, y).rotate(math.radians(v[0])).translate(-x, -y)
        else:
            angle = math.tan(math.radians(v[0]))
            step = Transform(1, 0, angle, 1, 0, 0) if name == "skewX" else Transform(1, angle, 0, 1, 0, 0)
        total = total.transform(step) if len(v) in HOLDS[name] else total
    return total


def _path_data(node, tag):
    def number(name, default="0"):
        return float(node.get(name, default))
    if tag == "path":
        return node.get("d", "")
    if tag == "polygon":
        return "M" + node.get("points", "") + "Z"
    if tag == "rect":
        x, y, w, h = (number(n) for n in ("x", "y", "width", "height"))
        rx = float(node.get("rx", node.get("ry", 0)))
        ry = float(node.get("ry", rx))
        rx, ry = min(rx, w / 2), min(ry, h / 2)
        if not rx or not ry:
            return f"M{x} {y}H{x + w}V{y + h}H{x}Z"
        arc = f"A{rx} {ry} 0 0 1 "
        return (f"M{x + rx} {y}H{x + w - rx}{arc}{x + w} {y + ry}V{y + h - ry}{arc}{x + w - rx} {y + h}"
                f"H{x + rx}{arc}{x} {y + h - ry}V{y + ry}{arc}{x + rx} {y}Z")
    cx, cy = number("cx"), number("cy")
    rx, ry = (number("r"),) * 2 if tag == "circle" else (number("rx"), number("ry"))
    return f"M{cx - rx} {cy}A{rx} {ry} 0 1 0 {cx + rx} {cy}A{rx} {ry} 0 1 0 {cx - rx} {cy}Z"


def outline(d):
    """One path as rings of short lines, and as the commands it was written in."""
    pen = _Flat()
    parse_path(d, pen)
    return pen.lines, pen.commands


def fill_area(rings, even_odd=False):
    """The area a fill covers, by the winding rule, for outlines that may cross themselves."""
    rings = [r if r[0] == r[-1] else r + [r[0]] for r in rings if len(set(r)) > 2]
    if len(rings) == 1:
        single = Polygon(rings[0])
        if single.is_valid:
            return single
    faces = []
    for face in polygonize(unary_union([LineString(r) for r in rings])) if rings else []:
        winding = _winding(face.representative_point().coords[0], rings)
        if winding % 2 if even_odd else winding:
            faces.append(face)
    return make_valid(unary_union(faces)) if faces else Polygon()


def _winding(point, rings):
    x, y = point
    total = 0
    for ring in rings:
        for (x0, y0), (x1, y1) in zip(ring, ring[1:]):
            if (y0 <= y) != (y1 <= y):
                if x0 + (y - y0) * (x1 - x0) / (y1 - y0) > x:
                    total += 1 if y1 > y0 else -1
    return total
