"""Get a real box from design-os-origami and read its cut, fold and glue lines as named panels."""
import os
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path
from xml.etree import ElementTree

from shapely import set_precision
from shapely.geometry import LineString
from shapely.ops import polygonize, unary_union

STYLES = ("tuck-box", "tuck-123-bottom", "crash-lock-box")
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
    """Return the dieline SVG for one box."""
    if style not in STYLES:
        raise DielineError(f"panel names for {style} are not known yet; use one of {', '.join(STYLES)}")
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


def _lines(root, group):
    found = []
    for node in root.iter("{http://www.w3.org/2000/svg}g"):
        if node.get("id") == group:
            for line in node:
                if line.tag.split("}")[-1] != "line":
                    raise DielineError(f"the {group} layer holds something that is not a line")
                found.append(LineString([(float(line.get("x1")), float(line.get("y1"))),
                                         (float(line.get("x2")), float(line.get("y2")))]))
    return set_precision(unary_union(found), GRID) if found else LineString()


def read(path, style, size):
    if style not in STYLES:
        raise DielineError(f"panel names for {style} are not known yet; use one of {', '.join(STYLES)}")
    root = ElementTree.fromstring(Path(path).read_text(encoding="utf-8"))
    cuts, folds, glue = (_lines(root, name) for name in ("CUT", "CREASE", "GLUE"))
    faces = list(polygonize(unary_union([cuts, folds])))
    panels = _name(faces, glue, size)
    box = tuple(float(v) for v in root.get("viewBox").split())
    return Dieline(box, panels, unary_union(faces), cuts, folds)


def _size(face):
    left, top, right, bottom = face.bounds
    return right - left, bottom - top


def _near(value, wanted):
    return -0.1 <= value - wanted <= ALLOWANCE_MM


def _name(faces, glue, size):
    wide = {"left": size["depth"], "front": size["width"], "right": size["depth"], "back": size["width"]}
    tall = [f for f in faces if _near(_size(f)[1], size["height"])]
    glued = [f for f in tall if f.intersects(glue.buffer(GRID))]
    body = sorted((f for f in tall if f not in glued), key=lambda f: f.bounds[0])
    if len(glued) != 1 or len(body) != 4 or not all(_near(_size(f)[0], wide[n]) for f, n in zip(body, BODY)):
        raise DielineError("the panels in the file do not match the box size in the record")
    panels = {"glue": glued[0], **dict(zip(BODY, body))}
    rest = [f for f in faces if f not in glued and f not in body]
    for name in BODY:
        _attached(panels, rest, name)
    if rest:
        raise DielineError(f"{len(rest)} panel(s) of this box have no name")
    return panels


def _attached(panels, rest, name):
    """Name the flaps above and below one body panel. A flap with its own tuck is the lid or the base."""
    body = panels[name]
    for side, edge in (("top", body.bounds[1]), ("bottom", body.bounds[3])):
        here = [f for f in rest if body.intersection(f).length > 1 and
                abs((f.bounds[3] if side == "top" else f.bounds[1]) - edge) < 0.05]
        for number, flap in enumerate(sorted(here, key=lambda f: f.bounds[0])):
            rest.remove(flap)
            beyond = [f for f in rest if flap.intersection(f).length > 1]
            closing = len(beyond) == 1 and _size(flap)[0] > 0.9 * _size(body)[0]
            title = {"top": "lid", "bottom": "base"}[side] if closing else f"{side}-{name}"
            title += f"-{number + 1}" if len(here) > 1 else ""
            panels[title] = flap
            for index, more in enumerate(beyond):
                rest.remove(more)
                panels[f"{title}-tuck" if closing else f"{title}-part-{index + 1}"] = more
