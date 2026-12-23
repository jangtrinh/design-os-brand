"""Turn a layout file into artwork: floods with bleed, the real mark, and text already turned into outlines."""
import json
from xml.sax.saxutils import quoteattr

from shapely.ops import unary_union

from design_os_brand import dieline, limits, record as rec, svg, typeface

FIELDS = {
    "mark": ({"panel", "kind", "x", "y", "width"}, {"recolour"}),
    "drawing": ({"panel", "kind", "x", "y", "width", "file"}, {"recolour"}),
    "text": ({"panel", "kind", "x", "y", "size_mm", "font", "colour", "lines"},
             {"align", "leading", "spacing", "weight", "label", "lang"}),
}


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
    onto = None
    if "glue" in box.panels and "glue" not in names:
        onto = chosen.buffer(on_glue, join_style="mitre").intersection(box.panels["glue"])
    return unary_union([part for part in (chosen, outside, onto) if part is not None])


def path_of(area):
    parts = [area] if area.geom_type == "Polygon" else [g for g in area.geoms if g.geom_type == "Polygon"]
    return "".join("M" + "L".join(f"{x:.3f} {y:.3f}" for x, y in ring.coords[:-1]) + "Z"
                   for part in parts for ring in (part.exterior, *part.interiors))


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

    def flood(self, flood):
        for name in flood["panels"]:
            self.panel(name)
        bleed = limits.pick("bleed", self.surface["material"], self.surface)["value"]
        onto = limits.pick("glue-ink-overlap", self.surface["material"], self.surface)["value"] if "glue" in self.box.panels else 0
        return f'<path d="{path_of(flood_area(self.box, flood["panels"], bleed, onto))}" fill="{self.colour(flood["colour"])}"/>'

    def item(self, item):
        needed, optional = FIELDS.get(item.get("kind"), (None, None))
        if needed is None:
            raise LayoutError(f"kind must be one of {', '.join(FIELDS)}")
        for name in sorted(set(item) - needed - optional):
            raise LayoutError(f"{item['kind']} has an unknown field {name}")
        for name in sorted(needed - set(item)):
            raise LayoutError(f"{item['kind']} needs {name}")
        left, top = self.panel(item["panel"]).bounds[:2]
        x, y = left + item["x"], top + item["y"]
        return self.text(item, x, y) if item["kind"] == "text" else self.picture(item, x, y)

    def picture(self, item, x, y):
        file = self.data["mark"]["master"] if item["kind"] == "mark" else item["file"]
        shapes = svg.read(rec.inside(self.folder, file)).shapes
        low_x, low_y, high_x, _ = unary_union([s.area for s in shapes]).bounds
        scale = item["width"] / (high_x - low_x)
        swap = {self.colour(a): self.colour(b) for a, b in item.get("recolour", {}).items()}
        inner = "".join(f'<path d="{_commands(s.contours)}" fill="{swap.get(s.fill, s.fill)}"'
                        f'{" fill-rule=" + quoteattr("evenodd") if s.even_odd else ""}/>' for s in shapes)
        return (f'<g id="{self.ident(item["kind"])}" transform="translate({x - low_x * scale:.4f} {y - low_y * scale:.4f}) '
                f'scale({scale:.6f})">{inner}</g>')

    def text(self, item, x, y):
        if item["font"] not in self.fonts:
            raise LayoutError(f"no font has the role {item['font']}")
        shift = {"start": 0, "middle": 0.5, "end": 1}.get(item.get("align", "start"))
        if shift is None:
            raise LayoutError("align must be start, middle or end")
        parts = []
        for number, words in enumerate(item["lines"]):
            line = typeface.outline(rec.inside(self.folder, self.fonts[item["font"]]), words, item["size_mm"],
                                    item.get("spacing", 0), item.get("weight"))
            place = f'translate({x - line.width * shift:.4f} {y + number * item["size_mm"] * item.get("leading", 1.4):.4f})'
            about = {"text": words, "size-mm": item["size_mm"], "font": item["font"], "spacing": item.get("spacing", 0),
                     "weight": item.get("weight", ""), "label": item.get("label", ""), "lang": item.get("lang", "vi")}
            notes = " ".join(f"data-{key}={quoteattr(str(value))}" for key, value in about.items())
            parts.append(f'<path d="{line.d}" transform="{place}" fill="{self.colour(item["colour"])}" {notes}/>')
        return f'<g id="{self.ident("text")}">' + "".join(parts) + "</g>"


def _commands(contours):
    out = []
    for contour in contours:
        for name, *points in contour:
            out.append({"m": "M", "l": "L", "c": "C"}[name] + " ".join(f"{px:.4f} {py:.4f}" for px, py in points))
        out.append("Z")
    return "".join(out)


def build(folder, surface_id):
    data = rec.load(folder)
    surface = find_surface(data, surface_id)
    for part in ("dieline", "layout", "artwork"):
        if part not in surface:
            raise LayoutError(f"surface {surface_id} has no {part}")
    plan = json.loads(rec.inside(folder, surface["layout"]).read_text(encoding="utf-8"))
    if set(plan) - {"floods", "items"}:
        raise LayoutError(f"unknown part in the layout: {', '.join(sorted(set(plan) - {'floods', 'items'}))}")
    page = _Page(folder, data, surface)
    floods = "".join(page.flood(flood) for flood in plan.get("floods", []))
    panels = {}
    for item in plan.get("items", []):
        panels.setdefault(item.get("panel"), []).append(page.item(item))
    width, height = page.box.view_box[2:]
    body = f'<g id="background">{floods}</g>' + "".join(
        f'<g id="panel-{name}">{"".join(parts)}</g>' for name, parts in panels.items())
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width:g} {height:g}" width="{width:g}mm" '
            f'height="{height:g}mm">{body}</svg>\n')


def write(folder, surface_id):
    text = build(folder, surface_id)
    path = rec.inside(folder, find_surface(rec.load(folder), surface_id)["artwork"])
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path
