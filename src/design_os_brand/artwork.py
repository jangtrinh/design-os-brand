"""Check finished artwork on its box: bleed, safe area, glue, colours, text size, and whether the mark is still the mark."""
from dataclasses import dataclass

from shapely.affinity import affine_transform
from shapely.geometry import Polygon
from shapely.ops import unary_union

from design_os_brand import dieline, fineprint, label, limits, record as rec, svg, typeface
from design_os_brand.compose import hex_of
from design_os_brand.mark import visible_by_colour

SLACK = 0.02
SAME = 0.004


@dataclass
class Art:
    box: object
    drawing: object
    background: object
    grounds: list
    content: dict
    loose: list


def load(folder, surface):
    cut = surface["dieline"]
    box = dieline.read(rec.inside(folder, cut["svg"]), cut["style"], cut["size_mm"])
    drawing = svg.read(rec.inside(folder, surface["artwork"]))
    background, content, loose = [], {}, []
    for shape in drawing.shapes:
        top = shape.groups[0] if shape.groups else ""
        if top == "background":
            background.append(shape)
        elif top.removeprefix("panel-") in box.panels and top.startswith("panel-"):
            content.setdefault(top.removeprefix("panel-"), []).append(shape)
        else:
            loose.append(shape)
    return Art(box, drawing, unary_union([s.area for s in background]) if background else Polygon(), background, content, loose)


def check(folder):
    data = rec.load(folder)
    rows, findings = [], []
    for surface in data["surfaces"]:
        if surface["material"] != "screen":
            row, found = _surface(folder, data, surface)
            rows.append(row)
            findings += [{"surface": surface["id"], **f} for f in found]
    return {"ok": not findings, "surfaces": rows, "findings": findings}


def _surface(folder, data, surface):
    art = load(folder, surface)
    row = {"surface": surface["id"], "panels": sorted(art.content)}
    if [round(v, 2) for v in art.drawing.view_box] != [round(v, 2) for v in art.box.view_box]:
        return row, [{"kind": "page", "advice": "the artwork page and the dieline page have different sizes"}]

    def limit(name):
        return limits.pick(name, surface["material"], surface)["value"]
    found = [{"kind": "loose", "advice": "a shape is in no panel and not in the background"} for _ in art.loose]
    known = {hex_of(c["srgb"]) for c in data["colours"]}
    for colour in sorted({s.fill for s in art.drawing.shapes} - known):
        found.append({"kind": "colour", "colour": colour, "advice": "this colour is not in the brand record"})
    found += _safe(art, limit)
    found += _bleed(art, limit("bleed"))
    if "glue" in art.box.panels:
        found += _glue(art, limit("glue-ink-overlap"))
    found += _text(folder, data, art)
    marks = _marks(folder, data, art)
    found += fineprint.check(data, surface, art, marks)
    found += label.check(folder, data, surface, art)
    row["mark_width_mm"] = min((m["width"] for m in marks), default=None)
    if not marks:
        found.append({"kind": "no-mark", "advice": "no panel carries the mark"})
    for m in marks:
        if not m["same"]:
            found.append({"kind": "mark-drift", "panel": m["panel"], "advice": "this mark is not the approved master"})
        elif m["width"] < surface["mark_width_mm"] - SLACK:
            found.append({"kind": "mark-size", "panel": m["panel"], "measured_mm": round(m["width"], 2),
                          "limit_mm": surface["mark_width_mm"], "advice": "smaller than the size the mark was checked at"})
    return row, found


def _safe(art, limit_of):
    """Content must stay inside its panel and away from its edges. One finding per panel and edge kind."""
    for name, shapes in art.content.items():
        panel, ink = art.box.panels[name], unary_union([s.area for s in shapes])
        for edge, lines in (("cut", art.box.cuts), ("fold", art.box.folds)):
            own = panel.boundary.intersection(lines.buffer(SLACK))
            if own.is_empty:
                continue
            limit = limit_of(f"safe-from-{edge}")
            crossing = ink.difference(panel).intersection(own.buffer(limit + 200, cap_style="flat"))
            gap = ink.distance(own)
            if not ink.within(panel.buffer(SLACK)) and gap < SLACK:
                gap = -crossing.hausdorff_distance(own.intersection(ink.buffer(SLACK))) if not crossing.is_empty else -1.0
            if gap < limit - SLACK:
                yield {"kind": "safe-area", "panel": name, "edge": edge, "measured_mm": round(gap, 2), "limit_mm": limit,
                       "advice": f"move it away from the {edge} line"}


def _solid(area):
    """Only the parts with a surface. Areas that merely touch also give stray lines and points."""
    parts = getattr(area, "geoms", [area])
    return unary_union([p for p in parts if p.geom_type in ("Polygon", "MultiPolygon")])


def _bleed(art, bleed):
    """Where the background covers a panel, it must also run past that panel's cut edges."""
    for name, panel in art.box.panels.items():
        inside = _solid(art.background.intersection(panel))
        if name == "glue" or inside.area < 0.5 * panel.area:
            continue
        own = inside.boundary.intersection(panel.boundary.intersection(art.box.cuts.buffer(SLACK)))
        strip = own.buffer(bleed, cap_style="flat").difference(art.box.blank)
        missing = strip.difference(art.background.buffer(SLACK))
        if missing.area > SLACK:
            yield {"kind": "bleed", "panel": name, "limit_mm": bleed, "missing_mm2": round(missing.area, 1),
                   "advice": f"the background must run {bleed:g} mm past the cut line"}


def _glue(art, onto):
    glue = art.box.panels["glue"]
    others = unary_union([p for n, p in art.box.panels.items() if n != "glue"])
    ink = unary_union([art.background, *(s.area for shapes in art.content.values() for s in shapes)])
    over = _solid(ink.intersection(glue)).difference(others.buffer(onto + SLACK, join_style="mitre"))
    if over.area > SLACK:
        yield {"kind": "glue", "panel": "glue", "measured_mm2": round(over.area, 1), "limit_mm": onto,
               "advice": "keep ink off the glue flap, or the box will not hold"}
    for name, panel in art.box.panels.items():
        seam = panel.intersection(glue)
        if name == "glue" or seam.length < 1 or not _solid(art.background.intersection(panel)).buffer(SLACK).covers(seam):
            continue
        short = seam.buffer(onto, cap_style="flat").intersection(glue).difference(art.background.buffer(SLACK))
        if short.area > SLACK * seam.length:
            yield {"kind": "glue-seam", "panel": name, "limit_mm": onto,
                   "advice": f"the background must run {onto:g} mm onto the glue flap, or a white line shows at the seam"}


def _text(folder, data, art):
    fonts = {f["role"]: f["file"] for f in data["type"]}
    for name, shapes in art.content.items():
        for shape in shapes:
            if "text" not in shape.data:
                continue
            note, size = shape.data, float(shape.data["size-mm"])
            line = typeface.outline(rec.inside(folder, fonts[note["font"]]), note["text"], size, float(note["spacing"]),
                                    float(note["weight"]) if note["weight"] else None)
            left, top, right, bottom = shape.area.bounds
            wide, high = line.bounds[2] - line.bounds[0], line.bounds[3] - line.bounds[1]
            if abs(right - left - wide) > SLACK or abs(bottom - top - high) > SLACK:
                yield {"kind": "text-changed", "panel": name, "text": note["text"],
                       "advice": "the outlines do not match these words; compose the artwork again"}


def _normal(colours):
    """Colour areas moved to the origin and scaled to width 1, so size and place do not matter."""
    left, top, right, _ = unary_union(list(colours.values())).bounds
    k = 1 / (right - left)
    return [affine_transform(a, [k, 0, 0, k, -left * k, -top * k]) for a in colours.values()], right - left


def _marks(folder, data, art):
    master, _ = _normal(visible_by_colour(svg.read(rec.inside(folder, data["mark"]["master"])).shapes))
    found = []
    for name, shapes in art.content.items():
        groups = {}
        for shape in shapes:
            if len(shape.groups) > 1 and shape.groups[1].startswith("mark"):
                groups.setdefault(shape.groups[1], []).append(shape)
        for group in groups.values():
            drawn, width = _normal(visible_by_colour(group))
            same = len(drawn) == len(master) and all(
                min(one.symmetric_difference(other).area / one.area for other in drawn) < SAME for one in master)
            found.append({"panel": name, "width": width, "same": same, "shapes": group})
    return found
