"""Turn a layout file into artwork: floods with bleed, the real mark, and text already turned into outlines."""
import json
import math
from xml.sax.saxutils import quoteattr

from shapely.affinity import affine_transform, rotate
from shapely.geometry import MultiPolygon, box as frame
from shapely.geometry.polygon import orient
from shapely.ops import unary_union

from design_os_brand import dieline, limits, record as rec, svg, typeface

FIELDS = {
    "mark": ({"panel", "kind", "x", "y", "width"}, {"recolour", "turn"}),
    "drawing": ({"panel", "kind", "x", "y", "width", "file"}, {"recolour", "turn"}),
    "text": ({"panel", "kind", "x", "y", "size_mm", "font", "colour", "lines"},
             {"align", "leading", "spacing", "weight", "label", "lang", "turn"}),
}


PARTS = {"floods", "scenes", "items"}
FLOOD = ({"panels", "colour"}, set())
SCENE = ({"panels", "file", "x", "y", "width"}, {"recolour", "wraps"})
CRUMB_MM2 = 0.05


class LayoutError(Exception):
    """The layout file asks for something that does not exist or is not clear."""


def hex_of(srgb):
    return "#" + "".join(f"{round(v * 255):02x}" for v in srgb)


def find_surface(data, ident):
    for surface in data.get("surfaces", []):
        if surface["id"] == ident:
            return surface
    raise LayoutError(f"no surface has the id {ident}")


def flood_area(box, names, bleed, on_glue):
    """The chosen panels, out past every cut edge by the bleed, and a little way onto the glue flap."""
    chosen = unary_union([box.panels[name] for name in names])
    outside = chosen.buffer(bleed, join_style="mitre").difference(box.blank)
    onto = []
    for flap in (box.panels[name] for name in box.glue if name not in names):
        beside = [p for n, p in box.panels.items() if n in names and p.intersection(flap).length > 1]
        onto += [unary_union(beside).buffer(on_glue).intersection(flap)] if beside else []
    return unary_union([chosen, outside, *onto])


def _ring(ring):
    """The corners as they are written, from the smallest one on."""
    points = [(round(x, 3) + 0.0, round(y, 3) + 0.0) for x, y in ring.coords[:-1]]
    first = points.index(min(points))
    return points[first:] + points[:first]


def path_of(area):
    """One shape is always the same text. Cutting shapes gives their parts back in an order that differs between machines."""
    parts = [area] if area.geom_type == "Polygon" else [g for g in getattr(area, "geoms", []) if g.geom_type == "Polygon"]
    shapes = sorted([_ring(part.exterior), *sorted(map(_ring, part.interiors))] for part in map(orient, parts) if not part.is_empty)
    return "".join("M" + "L".join(f"{x:.3f} {y:.3f}" for x, y in ring) + "Z" for shape in shapes for ring in shape)


def _without_crumbs(area):
    """Cutting a picture at the edge of a panel can leave specks that no press holds."""
    return MultiPolygon([part for part in getattr(area, "geoms", [area]) if part.geom_type == "Polygon" and part.area > CRUMB_MM2])


class _Page:
    def __init__(self, folder, data, surface):
        self.folder, self.data, self.surface = folder, data, surface
        cut = surface["dieline"]
        self.box = dieline.read(rec.inside(folder, cut["svg"]), cut["style"], cut["size_mm"])
        self.colours = {c["role"]: hex_of(c["srgb"]) for c in data["colours"]}
        self.fonts = {f["role"]: f["file"] for f in data["type"]}
        self.count = {}

    def colour(self, role):
        if role not in self.colours:
            raise LayoutError(f"no colour has the role {role}")
        return self.colours[role]

    def panel(self, name):
        if name not in self.box.panels:
            raise LayoutError(f"this box has no panel {name}; it has {', '.join(self.box.panels)}")
        return self.box.panels[name]

    def ident(self, kind):
        self.count[kind] = self.count.get(kind, 0) + 1
        return f"{kind}-{self.count[kind]}"

    def source(self, file, width):
        shapes = svg.read(rec.inside(self.folder, file)).shapes
        if not shapes:
            raise LayoutError(f"{file} draws nothing")
        bounds = unary_union([s.area for s in shapes]).bounds
        return shapes, width / (bounds[2] - bounds[0]), bounds

    def swap(self, item):
        return {self.colour(a): self.colour(b) for a, b in item.get("recolour", {}).items()}

    def reach(self, names):
        """Everything that may be printed for these panels: the panels, their bleed, and a strip of the glue flap."""
        for name in names:
            self.panel(name)
        bleed = limits.pick("bleed", self.surface["material"], self.surface)["value"]
        onto = limits.pick("glue-ink-overlap", self.surface["material"], self.surface)["value"] if self.box.glue else 0
        return flood_area(self.box, names, bleed, onto)

    def flood(self, flood):
        _fields("flood", flood, *FLOOD)
        return f'<path d="{path_of(self.reach(flood["panels"]))}" fill="{self.colour(flood["colour"])}"/>'

    def scene(self, scene):
        """A picture that runs behind several panels. x and y start at the top left corner of the first panel named."""
        _fields("scene", scene, *SCENE)
        left, top = self.panel(scene["panels"][0]).bounds[:2]
        clip = self.reach(scene["panels"])
        shapes, scale, low = self.source(scene["file"], scene["width"])
        move = (scale, left + scene["x"] - low[0] * scale, top + scene["y"] - low[1] * scale)
        swap = self.swap(scene)
        note = ' data-wraps="yes"' if scene.get("wraps") else ""
        # a picture that wraps continues past both ends, so the bleed and the glue strip carry on with it
        turns = (-1, 1, 0) if scene.get("wraps") else (0,)
        parts = [self.clipped(shape, (move[0], move[1] + turn * scene["width"], move[2]), clip, swap, note)
                 for turn in turns for shape in shapes]
        return f'<g id="{self.ident("scene")}">{"".join(parts)}</g>'

    @staticmethod
    def clipped(shape, move, clip, swap, note):
        area = affine_transform(shape.area, [move[0], 0, 0, move[0], move[1], move[2]])
        whole = clip.buffer(1e-6).covers(area)
        path = _commands(shape.contours, move) if whole else path_of(_without_crumbs(area.intersection(clip)))
        rule = ' fill-rule="evenodd"' if whole and shape.even_odd else ""
        return f'<path d="{path}" fill="{swap.get(shape.fill, shape.fill)}"{rule}{note}/>' if path else ""

    def item(self, item):
        if not isinstance(item, dict):
            raise LayoutError(f"each item must be an object with a kind, and one is {item!r}")
        if not isinstance(item.get("kind"), str) or item["kind"] not in FIELDS:
            raise LayoutError(f"kind must be one of {', '.join(FIELDS)}")
        _fields(item["kind"], item, *FIELDS[item["kind"]])
        left, top = self.panel(item["panel"]).bounds[:2]
        x, y = left + item["x"], top + item["y"]
        turn = item.get("turn", 0)
        if isinstance(turn, bool) or not isinstance(turn, (int, float)) or not 0 <= turn < 360:
            raise LayoutError("turn must be degrees, clockwise, from 0 up to 360")
        return self.text(item, x, y) if item["kind"] == "text" else self.picture(item, x, y)

    def picture(self, item, x, y):
        """Turned or not, x and y are the top left corner of what is seen, and width runs along the reading direction."""
        file = rec.mark_file(self.data, self.surface) if item["kind"] == "mark" else item["file"]
        shapes, scale, (low_x, low_y, high_x, high_y) = self.source(file, item["width"])
        swap, turn = self.swap(item), item.get("turn", 0)
        seen = rotate(frame(0, 0, (high_x - low_x) * scale, (high_y - low_y) * scale), turn, origin=(0, 0)).bounds
        x, y = x - seen[0], y - seen[1]
        turned = f"translate({x:.4f} {y:.4f}) rotate({turn}) translate({-low_x * scale:.4f} {-low_y * scale:.4f})" if turn else (
            f"translate({x - low_x * scale:.4f} {y - low_y * scale:.4f})")
        note = f' data-turn="{turn}"' if turn else ""
        inner = "".join(f'<path d="{_commands(s.contours)}" fill="{swap.get(s.fill, s.fill)}"'
                        f'{" fill-rule=" + quoteattr("evenodd") if s.even_odd else ""}{note}/>' for s in shapes)
        return f'<g id="{self.ident(item["kind"])}" transform="{turned} scale({scale:.6f})">{inner}</g>'

    def text(self, item, x, y):
        if item["font"] not in self.fonts:
            raise LayoutError(f"no font has the role {item['font']}")
        shift = {"start": 0, "middle": 0.5, "end": 1}.get(item.get("align", "start"))
        if shift is None:
            raise LayoutError("align must be start, middle or end")
        parts, turn = [], item.get("turn", 0)
        for number, words in enumerate(item["lines"]):
            line = typeface.outline(rec.inside(self.folder, self.fonts[item["font"]]), words, item["size_mm"],
                                    item.get("spacing", 0), item.get("weight"))
            along, down = -line.width * shift, number * item["size_mm"] * item.get("leading", 1.4)
            place = f"translate({x:.4f} {y:.4f}) rotate({turn}) translate({along:.4f} {down:.4f})" if turn else (
                f"translate({x + along:.4f} {y + down:.4f})")
            about = {"text": words, "size-mm": item["size_mm"], "font": item["font"], "spacing": item.get("spacing", 0),
                     "weight": "" if item.get("weight") is None else item["weight"], "label": item.get("label", ""), "lang": item.get("lang", "vi")}
            about.update({"turn": turn} if turn else {})
            notes = " ".join(f"data-{key}={quoteattr(str(value))}" for key, value in about.items())
            parts.append(f'<path d="{line.d}" transform="{place}" fill="{self.colour(item["colour"])}" {notes}/>')
        return f'<g id="{self.ident("text")}">' + "".join(parts) + "</g>"


def _number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def _words(values):
    return all(isinstance(value, str) and value.strip() for value in values)


MUST_BE = {
    **dict.fromkeys(("x", "y", "leading", "spacing"), ("a number", _number)),
    **dict.fromkeys(("width", "size_mm"), ("a number above 0", lambda value: _number(value) and value > 0)),
    "weight": ("a number", lambda value: value is None or _number(value)),
    **dict.fromkeys(("panels", "lines"), ("a list of text, with a word in each", lambda value: isinstance(value, list) and value and _words(value))),
    **dict.fromkeys(("panel", "file", "font", "colour", "align", "label", "lang"), ("text", lambda value: isinstance(value, str))),
    "recolour": ("an object that names a colour for a colour", lambda value: isinstance(value, dict) and _words(value.values())),
}


def _fields(kind, item, needed, optional):
    if not isinstance(item, dict):
        raise LayoutError(f"each {kind} must be an object, and one is {item!r}")
    for name in sorted(set(item) - needed - optional):
        raise LayoutError(f"{kind} has an unknown field {name}")
    for name in sorted(needed - set(item)):
        raise LayoutError(f"{kind} needs {name}")
    for name in sorted(MUST_BE.keys() & set(item)):
        what, fits = MUST_BE[name]
        if not fits(item[name]):
            raise LayoutError(f"{kind}: {name} must be {what}, and it is {item[name]!r}")


def _plan(path):
    """The layout file as it stands, with the parts that this tool knows."""
    try:
        plan = json.loads(rec.text_of(path, LayoutError))
    except json.JSONDecodeError as error:
        raise LayoutError(f"{path} is not valid JSON at line {error.lineno}: {error.msg}") from None
    if not isinstance(plan, dict) or not all(isinstance(rows, list) for name, rows in plan.items() if name in PARTS):
        raise LayoutError(f"{path} needs one object with the lists {', '.join(sorted(PARTS))}")
    if set(plan) - PARTS:
        raise LayoutError(f"unknown part in the layout: {', '.join(sorted(set(plan) - PARTS))}")
    return plan


def _commands(contours, move=(1, 0, 0)):
    scale, right, down = move
    out = []
    for contour in contours:
        for name, *points in contour:
            out.append({"m": "M", "l": "L", "c": "C"}[name] + " ".join(
                f"{px * scale + right:.4f} {py * scale + down:.4f}" for px, py in points))
        out.append("Z")
    return "".join(out)


def build(folder, surface_id):
    data = rec.load(folder)
    surface = find_surface(data, surface_id)
    for part in ("dieline", "layout", "artwork"):
        if part not in surface:
            raise LayoutError(f"surface {surface_id} has no {part}")
    plan = _plan(rec.inside(folder, surface["layout"]))
    page, panels = _Page(folder, data, surface), {}
    try:
        behind = "".join([page.flood(flood) for flood in plan.get("floods", [])] + [page.scene(s) for s in plan.get("scenes", [])])
        for item in plan.get("items", []):
            drawn = page.item(item)
            panels.setdefault(item["panel"], []).append(drawn)
    except LayoutError as error:
        raise LayoutError(f"{surface['layout']}: {error}") from None
    width, height = page.box.view_box[2:]
    body = f'<g id="background">{behind}</g>' + "".join(
        f'<g id="panel-{name}">{"".join(parts)}</g>' for name, parts in panels.items())
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width:g} {height:g}" width="{width:g}mm" '
            f'height="{height:g}mm">{body}</svg>\n')


def write(folder, surface_id):
    text = build(folder, surface_id)
    path = rec.inside(folder, find_surface(rec.load(folder), surface_id)["artwork"])
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path
