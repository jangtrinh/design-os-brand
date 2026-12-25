"""Get a real box from design-os-origami and read its cut, fold and glue lines as named panels."""
import math
import os
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path
from xml.etree import ElementTree

from shapely import set_precision
from shapely.geometry import LineString, Point
from shapely.ops import polygonize, unary_union

from design_os_brand import record as rec

BOXES = ("tuck-box", "tuck-123-bottom")
FLAT = "flat-label"
DRAWN = "drawn"
STYLES = (*BOXES, FLAT, DRAWN)
MARGIN = 10
HOLE = "hole-"
BODY = ("left", "front", "right", "back")
GRID = 0.01
# Origami adds a small allowance for the thickness of the board, so a panel is a little wider than the box.
ALLOWANCE_MM = 2.5


class DielineError(Exception):
    """The box cannot be made or read."""


@dataclass
class Dieline:
    view_box: tuple
    panels: dict
    blank: object
    cuts: object
    folds: object
    tears: object = LineString()

    @property
    def creases(self):
        """Every line the board turns on: pressed folds, and rows of small cuts that are folded first and torn later."""
        return unary_union([self.folds, self.tears])

    @property
    def glue(self):
        """The names of the glue flaps: `glue`, and `glue-...` on a form that has several."""
        return [name for name in self.panels if name == "glue" or name.startswith("glue-")]


def generator():
    """How to call origami: the installed package, or a source folder named by DESIGN_OS_ORIGAMI."""
    source = os.environ.get("DESIGN_OS_ORIGAMI")
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
    if source:
        env["PYTHONPATH"] = str(Path(source).expanduser() / "src")
    command = [sys.executable, "-m", "origami_cad.cli"]
    try:
        ready = subprocess.run([*command, "--help"], env=env, capture_output=True, timeout=30).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        ready = False
    return (command, env) if ready else None


def generate(style, size):
    """Return the dieline SVG for one box or one flat label."""
    _known(style, size)
    if style == FLAT:
        return _flat(size["width"], size["height"])
    if style == DRAWN:
        raise DielineError("this form is drawn by hand: save its CUT, CREASE, PLEAT, PERF, GLUE and NAMES layers in the file the record names")
    tool = generator()
    if not tool:
        raise DielineError("design-os-origami was not found; install it or set DESIGN_OS_ORIGAMI to its folder")
    command, env = tool
    with tempfile.TemporaryDirectory() as folder:
        done = subprocess.run([*command, "generate", "--type", style, "--width", str(size["width"]), "--depth",
                               str(size["depth"]), "--height", str(size["height"]), "--output-dir", folder],
                              env=env, capture_output=True, text=True, timeout=120)
        made = sorted(Path(folder).glob("*.svg"))
        if done.returncode or len(made) != 1:
            raise DielineError(f"origami did not make one dieline: {(done.stderr or done.stdout).strip()[-300:]}")
        return made[0].read_text(encoding="utf-8")


def _known(style, size):
    if style not in STYLES:
        raise DielineError(f"panel names for {style} are not known yet; use one of {', '.join(STYLES)}")
    if style in BOXES and "depth" not in size:
        raise DielineError(f"{style} needs a depth in size_mm")


def _flat(width, height):
    left, top, right, bottom = MARGIN, MARGIN, MARGIN + width, MARGIN + height
    corners = [(left, top), (right, top), (right, bottom), (left, bottom), (left, top)]
    lines = "".join(f'<line x1="{a:g}" y1="{b:g}" x2="{c:g}" y2="{d:g}"/>' for (a, b), (c, d) in zip(corners, corners[1:]))
    page = f"{width + 2 * MARGIN:g} {height + 2 * MARGIN:g}"
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {page}" fill="none" stroke="#000000" stroke-width="0.2">'
            f'<g id="CUT">{lines}</g></svg>\n')


def _numbers(node, names, group):
    try:
        values = [float(node.get(name)) for name in names]
    except (TypeError, ValueError):
        values = [math.nan]
    if not all(map(math.isfinite, values)):
        raise DielineError(f"something in the {group} layer has no clear {', '.join(names)}")
    return values


def _lines(root, group):
    found = []
    for node in root.iter("{http://www.w3.org/2000/svg}g"):
        if node.get("id") == group:
            for line in node:
                if line.tag.split("}")[-1] != "line":
                    raise DielineError(f"the {group} layer holds something that is not a line")
                x1, y1, x2, y2 = _numbers(line, ("x1", "y1", "x2", "y2"), group)
                found.append(LineString([(x1, y1), (x2, y2)]))
    return set_precision(unary_union(found), GRID) if found else LineString()


def read(path, style, size):
    _known(style, size)
    if not Path(path).is_file():
        raise DielineError(f"{path} does not exist; {'draw this form first' if style == DRAWN else 'run `design-os-brand box` first'}")
    try:
        root = ElementTree.fromstring(rec.text_of(path, DielineError))
        page = tuple(float(v) for v in root.get("viewBox", "").replace(",", " ").split())
    except (ElementTree.ParseError, ValueError) as error:
        raise DielineError(f"{path} is not valid SVG: {error}") from None
    if len(page) != 4 or not all(map(math.isfinite, page)) or min(page[2:]) <= 0:
        raise DielineError(f"{path} needs a viewBox with four numbers, and the last two above 0")
    try:
        return _form(root, page, style, size)
    except DielineError as error:
        raise DielineError(f"{path}: {error}") from None


def _form(root, page, style, size):
    cuts, folds, glue, tears = (_lines(root, name) for name in ("CUT", "CREASE", "GLUE", "PERF"))
    faces = list(polygonize(unary_union([cuts, folds, tears])))
    if style == DRAWN:
        panels = _by_points(faces, root, size)
        folds = unary_union([folds, _lines(root, "PLEAT")])  # a pleat is folded like a crease, but a picture may run over it
    else:
        panels = _label(faces, size) if style == FLAT else _name(faces, glue, folds, size)
    return Dieline(page, panels, unary_union(list(panels.values())), cuts, folds, tears)


def _size(face):
    left, top, right, bottom = face.bounds
    return right - left, bottom - top


def _said(faces):
    return "0 x 0" if not faces else " x ".join(f"{round(v, 1):g}" for v in _size(unary_union(faces)))


def _near(value, wanted):
    return -0.1 <= value - wanted <= ALLOWANCE_MM


def _label(faces, size):
    if len(faces) != 1 or [round(v, 1) for v in _size(faces[0])] != [round(size["width"], 1), round(size["height"], 1)]:
        raise DielineError(f"the label in the file is {_said(faces)} mm and the record says {size['width']:g} x {size['height']:g} mm in size_mm")
    return {"front": faces[0]}


def _by_points(faces, root, size):
    """A hand-drawn form names its panels with one circle inside each: <circle id="front" cx="40" cy="60"/> in the NAMES layer.

    A closed cut inside a panel is a hole when its name starts with `hole-`. It is not board, so nothing is printed there.
    """
    points = [(node.get("id"), Point(*_numbers(node, ("cx", "cy"), "NAMES"))) for group in root.iter("{http://www.w3.org/2000/svg}g")
              if group.get("id") == "NAMES" for node in group]
    if not all(name for name, _ in points):
        raise DielineError("a circle in the NAMES layer has no id, and its id is the name of the panel")
    panels, open_ = {}, []
    for face in faces:
        names = [name for name, point in points if face.contains(point)]
        if len(names) != 1:
            here = face.representative_point()
            raise DielineError(f"the panel at {here.x:.0f}, {here.y:.0f} mm needs exactly one name; it has {len(names)}")
        if names[0] in panels:
            raise DielineError(f"two panels are called {names[0]}")
        if names[0].startswith(HOLE):
            open_.append(face)
        else:
            panels[names[0]] = face
    if len(points) != len(panels) + len(open_) or not panels:
        raise DielineError("a name lies outside every closed panel; close the cut lines or move the name")
    if [round(v, 1) for v in _size(unary_union(faces))] != [round(size["width"], 1), round(size["height"], 1)]:
        raise DielineError(f"the drawn form is {_said(faces)} mm and the record says {size['width']:g} x {size['height']:g} mm in size_mm; "
                           "that is the flat form from cut line to cut line, without the empty margin of the file")
    return panels


def _name(faces, glue, folds, size):
    wide = {"left": size["depth"], "front": size["width"], "right": size["depth"], "back": size["width"]}
    tall = [f for f in faces if _near(_size(f)[1], size["height"])]
    glued = [f for f in tall if f.intersects(glue.buffer(GRID))]
    body = sorted((f for f in tall if f not in glued), key=lambda f: f.bounds[0])
    if len(glued) != 1 or len(body) != 4 or not all(_near(_size(f)[0], wide[n]) for f, n in zip(body, BODY)):
        raise DielineError("the panels in the file do not match the box size in the record")
    panels = {"glue": glued[0], **dict(zip(BODY, body))}
    rest = [f for f in faces if f not in glued and f not in body]
    for name in BODY:
        _attached(panels, rest, folds.buffer(2 * GRID), name)
    if rest:
        raise DielineError(f"{len(rest)} panel(s) of this box have no name")
    if "lid" not in panels or not _near(_size(panels["lid"])[1], size["depth"]):
        raise DielineError("nothing on this dieline closes the top of the box: it needs a flap as deep as the box, with its own tuck")
    return panels


def _attached(panels, rest, folds, name):
    """Name the flaps above and below one body panel. A flap with its own tuck is the lid or the base.

    Two flaps belong together when a fold joins them. Flaps that only lie side by side share a cut.
    """
    body = panels[name]
    for side, edge in (("top", body.bounds[1]), ("bottom", body.bounds[3])):
        here = [f for f in rest if body.intersection(f).length > 1 and
                abs((f.bounds[3] if side == "top" else f.bounds[1]) - edge) < 0.05]
        for number, flap in enumerate(sorted(here, key=lambda f: f.bounds[0])):
            rest.remove(flap)
            beyond = [f for f in rest if flap.intersection(f).intersection(folds).length > 1]
            closing = len(beyond) == 1 and _size(flap)[0] > 0.9 * _size(body)[0]
            title = {"top": "lid", "bottom": "base"}[side] if closing else f"{side}-{name}"
            title += f"-{number + 1}" if len(here) > 1 else ""
            if title in panels:
                raise DielineError(f"two panels of this box would be called {title}")
            panels[title] = flap
            for index, more in enumerate(beyond):
                rest.remove(more)
                panels[f"{title}-tuck" if closing else f"{title}-part-{index + 1}"] = more
