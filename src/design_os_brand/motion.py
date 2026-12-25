"""One way to move: the mark set in motion from a table, ending on the approved mark to the last point.

`motion.mark` in the record names the table: {"size": [1920, 1080], "wide": 0.5, "ground": ROLE, "seconds": 2.6, "hold": 1.2, "steps": [...]}.
A step has `at` and `lasts` in seconds; without `lasts` it takes the large time of the record. It does one of two things.
`open`: {"colour": ROLE, "gap": MM, "line": [[x, y], ...]}: a gap in the shape of that colour starts closed and opens along the line. `gap` is its widest place.
`arrive`: {"pieces": [[left, top, right, bottom], ...], "from": [x, y], "turn": DEGREES, "each": SECONDS}: each path of the mark whose middle lies in a box
comes from there, one after the other. All places are in the units of the mark's own file. Nothing else is moved and nothing is redrawn.

Here is also what keeps the tools that write films from writing over a file that is not theirs.
"""
import json
import math
import os
import re
import subprocess
import tempfile
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from xml.etree import ElementTree

from PIL import Image

from shapely import voronoi_polygons
from shapely.geometry import LineString, MultiPoint, box
from shapely.ops import unary_union

from design_os_brand import compose, record as rec, svg

FPS, SLICES = 30, 48                                            # frames in a second; pieces in which a gap opens
SPILL = 0.15                                                    # how far two of those pieces overlap, so that no hairline shows between them
KEYS = {"size", "wide", "ground", "seconds", "hold", "steps"}
NOTE = "design-os-brand, the mark in motion"                    # the comment in the film of the mark
SHEET = "design-os-brand, a sheet to look at"
OWN_SVG = re.compile(r'<svg xmlns="http://www.w3.org/2000/svg" viewBox="[^"<>]*"><style>@media \(prefers-reduced-motion:no-preference\)\{@keyframes go\{')


class MotionError(Exception):
    """The table of a moving mark cannot be used. The message says what to change."""


@dataclass
class Part:
    """One thing that moves: its markup when it has arrived, when it moves, and where it comes from. A cover has no place to come from: it goes away."""
    markup: str
    at: float
    lasts: float
    away: tuple = ()                                            # x, y, degrees, and the point that it turns about


def _comment(path):
    """The comment in a film, "" when it has none, or nothing when this is no film."""
    asked = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format_tags=comment", "-of", "json", str(path)], capture_output=True, timeout=60)
    return None if asked.returncode else json.loads(asked.stdout).get("format", {}).get("tags", {}).get("comment", "")


def made_svg(path):
    with open(path, "rb") as held:
        return bool(OWN_SVG.match(held.read(400).decode("utf-8", "replace")))


def made_mark_film(path):
    """A film with the tool's comment. One from before the comment has the encoder's setting that the tool uses, and stands beside an SVG that the tool made."""
    said, beside = _comment(path), path.with_suffix(".svg")
    return said == NOTE or said == "" and b"crf=14.0" in path.read_bytes() and beside.is_file() and made_svg(beside)


def made_film(path):
    """A film of `studio/film.py` holds the hash of what it was made from as its comment."""
    return bool(re.fullmatch(r"[0-9a-f]{64}", _comment(path) or ""))


def made_sheet(path):
    try:
        with Image.open(path) as picture:
            return picture.info.get("comment") in (SHEET, SHEET.encode())
    except OSError:
        return False


def _texts(value):
    if isinstance(value, str):
        yield value
    for one in value.values() if isinstance(value, dict) else value if isinstance(value, list) else ():
        yield from _texts(one)


def _same(a, b):
    """One file, however it is written: this computer may not tell capitals apart."""
    return str(a).casefold() == str(b).casefold() or os.path.exists(a) and os.path.exists(b) and os.path.samefile(a, b)


def refused(folder, data, out, ours):
    """Why a tool must not write `out`, or nothing. `ours` says whether a file that is there was made by that tool."""
    root, out = rec.inside(folder, "."), Path(out).resolve()
    name = out.relative_to(root).as_posix() if out.is_relative_to(root) else str(out)
    # a film is what a tool makes, and a list is what a film writes, so naming one of those gives the file no other purpose
    places = [one for one in data.get("places", {}).get("seen_in", []) if one.get("kind") != "list"]
    others = {**data, "approvals": [], "places": places, "motion": {**data.get("motion", {}), "films": []}}
    if any(_same(out, os.path.normpath(os.path.join(root, text))) for text in _texts(others)):
        return f"{name} is a file that the record names; give the table or the picture another name"
    if out.exists() and not ours(out):
        return f"{name} is there and this tool did not make it; move it away, or give the table another name"
    return None


@contextmanager
def whole(out):
    """A place to write beside `out`. It takes the place of `out` only when the writing went well."""
    handle, name = tempfile.mkstemp(dir=Path(out).parent, prefix=".made-", suffix=Path(out).suffix)
    os.close(handle)
    try:
        yield Path(name)
        os.chmod(name, 0o644)
        os.replace(name, out)
    finally:
        Path(name).unlink(missing_ok=True)


def save_sheet(page, out):
    """A sheet of moments, signed so that the next run may write over it."""
    from PIL.PngImagePlugin import PngInfo
    signed = PngInfo()
    signed.add_text("comment", SHEET)
    with whole(out) as part:
        page.save(part, pnginfo=signed, comment=SHEET.encode())


def size_fault(size):
    """Why this is no size for a film, or nothing."""
    good = isinstance(size, list) and len(size) == 2 and all(type(v) is int and v > 0 and v % 2 == 0 for v in size)
    return None if good else f"{json.dumps(size)} is no size for a film; write [width, height] and use even numbers, such as [1920, 1080]"


def number(value, least=0, more=False):
    """A real number from `least` up, or more than `least`. A text or `true` is none."""
    return type(value) in (int, float) and math.isfinite(value) and (value > least if more else value >= least)


def _spot(value, many=2):
    return isinstance(value, list) and len(value) == many and all(number(v, -math.inf) for v in value)


def _boxes(value):
    return isinstance(value, list) and bool(value) and all(_spot(one, 4) for one in value)


# for each value: whether it must be there, what it must be, and the words for that
PLAN = {"ground": (True, lambda v: isinstance(v, str), "the role of a colour"), "seconds": (True, lambda v: number(v, more=True), "a number above 0"),
        "hold": (False, number, "a number from 0 up"), "wide": (False, lambda v: number(v, more=True), "a number above 0"),
        "steps": (True, lambda v: isinstance(v, list) and bool(v), "a list of steps")}
STEP = {"at": (True, number, "a number of seconds from 0 up"), "lasts": (False, lambda v: number(v, more=True), "a number of seconds above 0")}
MOVE = {"open": {"colour": (True, lambda v: isinstance(v, str), "the role of a colour"), "gap": (True, lambda v: number(v, more=True), "a width above 0"),
                 "line": (True, lambda v: isinstance(v, list) and len(v) > 1 and all(map(_spot, v)), "at least two places [x, y]")},
        "arrive": {"pieces": (True, _boxes, "boxes [left, top, right, bottom]"), "from": (True, _spot, "a place [x, y]"),
                   "turn": (False, lambda v: number(v, -math.inf), "a number of degrees"), "each": (False, number, "a number of seconds from 0 up")}}


def _wrong(found, rules):
    return [f"`{key}`: write {words}" for key, (needed, good, words) in rules.items() if (needed or key in found) and not good(found.get(key))]


def _step_faults(step):
    if not isinstance(step, dict) or ("open" in step) == ("arrive" in step):
        return ["each step needs `at` and either `open` or `arrive`"]
    move = "open" if "open" in step else "arrive"
    return _wrong(step, STEP) + (_wrong(step[move], MOVE[move]) if isinstance(step[move], dict) else [f"`{move}`: write a table"])


def eased(curve, share):
    """How far a move has come after this share of its time, on a cubic-bezier curve as CSS draws it."""
    x1, y1, x2, y2 = curve
    low, high = 0.0, 1.0
    for _ in range(40):
        t = (low + high) / 2
        low, high = (t, high) if 3 * t * (1 - t) ** 2 * x1 + 3 * t * t * (1 - t) * x2 + t ** 3 < share else (low, t)
    return 3 * t * (1 - t) ** 2 * y1 + 3 * t * t * (1 - t) * y2 + t ** 3


def when(curve, way):
    """The share of the time after which a move has come this far."""
    low, high = 0.0, 1.0
    for _ in range(40):
        middle = (low + high) / 2
        low, high = (middle, high) if eased(curve, middle) < way else (low, middle)
    return low


def table(folder, data):
    path = rec.inside(folder, data["motion"]["mark"])
    try:
        found = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise MotionError(f"{data['motion']['mark']} cannot be read: {error}") from None
    missing = sorted({"ground", "seconds", "steps"} - set(found)) if isinstance(found, dict) else ["a table"]
    unknown = sorted(set(found) - KEYS) if isinstance(found, dict) else []
    if missing or unknown:
        raise MotionError(f"{data['motion']['mark']}: " + (f"missing {', '.join(missing)}" if missing else f"unknown {', '.join(unknown)}; it takes {', '.join(sorted(KEYS))}"))
    wrong = _wrong(found, PLAN) + ([f"`size`: {size_fault(found['size'])}"] if "size" in found and size_fault(found["size"]) else [])
    wrong = wrong or [f"step {n}: {line}" for n, step in enumerate(found["steps"], 1) for line in _step_faults(step)]
    if wrong:
        raise MotionError(f"{data['motion']['mark']}: " + "; ".join(wrong))
    return {"size": [1920, 1080], "wide": 0.5, "hold": 1.0, **found}


def _colour(data, role):
    for one in data["colours"]:
        if one["role"] == role:
            return compose.hex_of(one["srgb"])
    raise MotionError(f"the record has no colour {role}")


def _markup(node):
    """One path of the master as text of its own, with every attribute escaped and its namespaces declared."""
    path = ElementTree.Element("path", node.attrib)
    return ElementTree.tostring(path, encoding="unicode").removesuffix(" />") + "/>"


def _draws_nothing(node):
    """What a drawing program keeps beside the drawing: notes of its own, a title, an empty list of definitions."""
    space, _, tag = node.tag.rpartition("}")
    return space not in ("", "{http://www.w3.org/2000/svg") or tag in ("title", "desc", "metadata") or tag == "defs" and not len(node)


def _paths(folder, data):
    """The paths of the master as text, each with its shape, and the box of the drawing."""
    name = data["mark"]["master"]
    try:
        root = ElementTree.fromstring(rec.inside(folder, name).read_text(encoding="utf-8"))
        view = [float(v) for v in re.split(r"[\s,]+", root.get("viewBox", "").strip())]
        if len(view) != 4 or not (view[2] > 0 and view[3] > 0):
            raise ValueError("it has no viewBox of four numbers")
        found = []
        for node in root:
            if _draws_nothing(node):
                continue
            if node.tag.rsplit("}", 1)[-1] != "path":
                raise MotionError("the master holds more than plain paths; export the mark as filled paths without groups")
            markup = _markup(node)
            found.append((markup, svg.read_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{root.get("viewBox")}">{markup}</svg>').shapes[0]))
    except (OSError, ValueError, IndexError, ElementTree.ParseError, svg.SvgError) as error:
        raise MotionError(f"{name} cannot be read; export the mark again as filled paths: {error}") from None
    return found, view


def _covers(step, paths, data, curve):
    """The gap cut into pieces along the line, each with the moment at which it goes away."""
    how, ink = step["open"], _colour(data, step["open"]["colour"])
    shape = unary_union([one.area for _, one in paths if one.fill.lower() == ink.lower()])
    if shape.is_empty:
        raise MotionError(f"no path of the mark is in the colour {how['colour']}")
    line, reach = LineString(how["line"]), how["gap"] / 2 + 0.05
    closed = shape.buffer(reach, join_style="mitre").buffer(-reach, join_style="mitre")
    gap = unary_union([one for one in getattr(closed.difference(shape), "geoms", [closed.difference(shape)]) if one.intersects(line)])
    if gap.is_empty:
        raise MotionError(f"no gap up to {how['gap']} wide lies along that line in the colour {how['colour']}")
    spots = [line.interpolate((n + 0.5) / SLICES, normalized=True) for n in range(SLICES)]
    left, top, right, bottom = gap.bounds
    cells = list(voronoi_polygons(MultiPoint(spots), extend_to=box(left - 9, top - 9, right + 9, bottom + 9)).geoms)
    for n, spot in enumerate(spots):
        piece = next(cell for cell in cells if cell.covers(spot)).intersection(gap).buffer(SPILL, quad_segs=2).intersection(closed).simplify(0.01)
        if not piece.is_empty:
            yield Part(f'<path d="{compose.path_of(piece)}" fill="{ink}"/>', step["at"] + step["lasts"] * when(curve, (n + 0.5) / SLICES), 0)


def _arrivals(step, paths):
    how, taken = step["arrive"], []
    for left, top, right, bottom in how["pieces"]:
        inside = [n for n, (_, one) in enumerate(paths) if box(left, top, right, bottom).contains(one.area.envelope.centroid)]
        if not inside:
            raise MotionError(f"no path of the mark has its middle in {left:g}, {top:g}, {right:g}, {bottom:g}; a piece that moves needs its own path in the master")
        spot = unary_union([paths[n][1].area for n in inside]).envelope.centroid
        yield inside, Part("".join(paths[n][0] for n in inside), step["at"] + how.get("each", 0) * len(taken), step["lasts"], (*how["from"], how.get("turn", 0), spot.x, spot.y))
        taken.append(inside)


def scene(folder, data):
    """What stands still, what moves, the box of the drawing, and the curve."""
    said, plan = data["motion"], table(folder, data)
    (paths, view), still, moving, covers = _paths(folder, data), None, [], []
    gone = set()
    for step in plan["steps"]:
        step = {"lasts": said["times"]["large_ms"] / 1000, **step}
        if "open" in step:
            covers += _covers(step, paths, data, said["ease"])
        else:
            for numbers, part in _arrivals(step, paths):
                if gone & set(numbers):
                    raise MotionError("one piece of the mark is moved twice")
                gone |= set(numbers)
                moving.append(part)
    late = max((part.at + part.lasts for part in covers + moving), default=0)
    if not covers + moving or late > plan["seconds"] + 1e-6:
        raise MotionError(f"the last move ends at {late:.2f} s and the table stops at {plan['seconds']} s" if late else "no step moves anything")
    still = [markup for n, (markup, _) in enumerate(paths) if n not in gone]
    return {"plan": plan, "view": view, "still": still, "covers": covers, "moving": moving, "curve": said["ease"], "ground": _colour(data, plan["ground"])}


def _set(part, share):
    """One moving part when this share of its way is behind it."""
    x, y, turn, across, down = part.away
    left = 1 - share
    return f'<g opacity="{min(1, share * 3):.3f}" transform="translate({x * left:.3f} {y * left:.3f}) rotate({turn * left:.3f} {across:.3f} {down:.3f})">{part.markup}</g>'


def frame(scene, second):
    """The mark at one moment, as the inside of an SVG. After the last move it is the master and nothing more."""
    out = list(scene["still"]) + [part.markup for part in scene["covers"] if second < part.at]
    for part in scene["moving"]:
        share = 1.0 if second >= part.at + part.lasts else eased(scene["curve"], max(0.0, (second - part.at) / part.lasts)) if second > part.at else 0.0
        out += [part.markup] if share >= 1 else [_set(part, share)] if share > 0 else []
    return "".join(out)


def animated(scene):
    """The whole move as one SVG that plays once. Without the style, or with motion switched off, it is the mark itself."""
    curve = ", ".join(f"{v:g}" for v in scene["curve"])
    rules, body = ["@keyframes go{from{opacity:1}to{opacity:0}}"], list(scene["still"])
    rules.append(".go{animation:go 1ms steps(1,end) both}")
    body += [f'<g class="go" opacity="0" style="animation-delay:{part.at * 1000:.0f}ms">{part.markup}</g>' for part in scene["covers"]]
    for n, part in enumerate(scene["moving"]):
        x, y, turn, across, down = part.away
        rules.append(f"@keyframes in{n}{{from{{opacity:0;transform:translate({x:g}px,{y:g}px) rotate({turn:g}deg)}}33%{{opacity:1}}to{{opacity:1;transform:none}}}}"
                     f".in{n}{{transform-origin:{across:.3f}px {down:.3f}px;animation:in{n} {part.lasts * 1000:.0f}ms cubic-bezier({curve}) {part.at * 1000:.0f}ms both}}")
        body.append(f'<g class="in{n}">{part.markup}</g>')
    view = " ".join(f"{v:g}" for v in scene["view"])
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{view}"><style>@media (prefers-reduced-motion:no-preference){{{"".join(rules)}}}</style>'
            f'{"".join(body)}</svg>\n')


def picture(scene, second):
    """One whole frame of the film: the mark in the middle of its ground."""
    (wide, high), (left, top, across, down) = scene["plan"]["size"], scene["view"]
    k = min(wide * scene["plan"]["wide"] / across, high * 0.8 / down)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{wide}" height="{high}" viewBox="0 0 {wide} {high}"><rect width="{wide}" height="{high}" fill="{scene["ground"]}"/>'
            f'<g transform="translate({(wide - across * k) / 2:.3f} {(high - down * k) / 2:.3f}) scale({k:.5f}) translate({-left:g} {-top:g})">{frame(scene, second)}</g></svg>')
