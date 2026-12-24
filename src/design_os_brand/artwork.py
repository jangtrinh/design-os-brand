"""Check finished artwork on its box: bleed, safe area, glue, colours, text size, and whether the mark is still the mark."""
from dataclasses import dataclass

from shapely.affinity import affine_transform, rotate
from shapely.geometry import Point, Polygon, box
from shapely.ops import linemerge, unary_union
from shapely.prepared import prep

from design_os_brand import clearspace, colour, dieline, fineprint, label, limits, poses, record as rec, svg, typeface
from design_os_brand.compose import hex_of
from design_os_brand.mark import visible_by_colour

SLACK = 0.02
SAME = 0.004
STEP = 0.2
JOIN = 1.0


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


def check(folder, only=None):
    """Every printed surface of the brand, or one of them."""
    data = rec.load(folder)
    rows, findings = [], []
    for surface in data["surfaces"]:
        if surface["material"] != "screen" and only in (None, surface["id"]):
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
    known = {hex_of(c["srgb"]) for c in colour.printed(data)}
    screen = {hex_of(c["srgb"]) for c in data["colours"]}
    for fill in sorted({s.fill for s in art.drawing.shapes} - known):
        why = "is for screens only; draw it in a printed colour" if fill in screen else "is not in the brand record"
        found.append({"kind": "colour", "colour": fill, "advice": f"this colour {why}"})
    found += _safe(art, limit)
    printed = _printed(art, fineprint.Inks(data, surface, hex_of))
    found += _bleed(art, printed, limit("bleed"))
    if art.box.glue:
        found += [*_glue(art, printed, limit("glue-ink-overlap")), *_wrap(art)]
    found += _text(folder, data, art)
    if "poses" in surface:
        found += poses.check(folder, surface["poses"], data)
    marks = _marks(folder, data, art, surface)
    found += clearspace.check(data, art, marks)
    found += fineprint.check(data, surface, art, marks)
    found += label.check(folder, data, surface, art)
    row["closest"], row["bleed_mm"] = fineprint.closest(data, surface, art), limit("bleed")
    row["mark_width_mm"] = min((m["width"] for m in marks), default=None)
    if not marks:
        found.append({"kind": "no-mark", "advice": "no panel carries the mark"})
    for m in marks:
        if not m["same"]:
            found.append({"kind": "mark-drift", "panel": m["panel"], "advice": "this mark is not the approved drawing"})
        elif m["width"] < surface["mark_width_mm"] - SLACK:
            found.append({"kind": "mark-size", "panel": m["panel"], "measured_mm": round(m["width"], 2),
                          "limit_mm": surface["mark_width_mm"], "advice": "smaller than the size the mark was checked at"})
    return row, found


def _safe(art, limit_of):
    """Content must stay inside its panel and away from its edges. One finding per panel and edge kind."""
    for name, shapes in art.content.items():
        panel, ink = art.box.panels[name], unary_union([s.area for s in shapes])
        for edge, lines in (("cut", art.box.cuts), ("fold", art.box.creases)):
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


def _printed(art, inks):
    """Two areas: where the background shows ink, and where ink was drawn at all, white shapes on top or not.

    Bare board is not ink, whatever shape is drawn there.
    """
    shown = drawn = Polygon()
    for shape in art.grounds:
        if inks.none(shape.fill):
            shown = shown.difference(shape.area)
        else:
            shown, drawn = shown.union(shape.area), drawn.union(shape.area)
    return _solid(shown), _solid(drawn)


def _short(ink, panel, edge, reach, allowed):
    """Length of edge where ink inside the panel does not carry on across it. `allowed` is where ink is needed."""
    shown, drawn = (prep(area.buffer(SLACK)) for area in ink)
    needed, worst = prep(allowed), 0.0
    for line in _lines(linemerge(edge) if edge.geom_type == "MultiLineString" else edge):
        inked = run = longest = 0.0
        for number in range(int(line.length / STEP) + 1):
            p, across = _step_out(line, panel, min((number + 0.5) * STEP, line.length - 0.01))
            if shown.contains(Point(p.x - across[0] * 0.05, p.y - across[1] * 0.05)) and number < int(line.length / STEP):
                steps = [Point(p.x + across[0] * d, p.y + across[1] * d) for d in (0.05, reach / 2, reach - 0.05)]
                inked += STEP
                run = run + STEP if any(needed.contains(s) and not drawn.contains(s) for s in steps) else 0.0
                longest = max(longest, run)
                continue
            # an ink edge that crosses the line at a slope leaves a short run, no longer than the bleed itself
            if longest > min(reach, inked * 0.9):
                worst = max(worst, longest)
            inked = run = longest = 0.0
    return worst


def _step_out(line, panel, at):
    """A point on the edge and the direction that leaves the panel there."""
    p, q = line.interpolate(at), line.interpolate(at + 0.01)
    long = p.distance(q)
    across = ((q.y - p.y) / long, -(q.x - p.x) / long)
    if panel.contains(Point(p.x + across[0] * 0.05, p.y + across[1] * 0.05)):
        across = (-across[0], -across[1])
    return p, across


def _lines(edge):
    return [part for part in getattr(edge, "geoms", [edge]) if part.geom_type in ("LineString", "LinearRing") and not part.is_empty]


def _bleed(art, printed, bleed):
    """Where ink reaches a cut edge, it must run on past it, or a crooked cut leaves a white edge."""
    outside = box(*art.box.blank.buffer(bleed + 1).bounds).difference(art.box.blank)
    for name, panel in art.box.panels.items():
        if name in art.box.glue:
            continue
        short = _short(printed, panel, panel.boundary.intersection(art.box.cuts.buffer(SLACK)), bleed, outside)
        if short:
            yield {"kind": "bleed", "panel": name, "limit_mm": bleed, "length_mm": round(short, 1),
                   "advice": f"the ink must run {bleed:g} mm past the cut line"}


def _glue(art, printed, onto):
    for flap in art.box.glue:
        yield from _flap(art, printed, onto, flap)


def _flap(art, printed, onto, flap):
    glue = art.box.panels[flap]
    others = unary_union([p for n, p in art.box.panels.items() if n not in art.box.glue])
    ink = unary_union([printed[0], *(s.area for shapes in art.content.values() for s in shapes)])
    over = _solid(ink.intersection(glue)).difference(others.buffer(onto + SLACK, join_style="mitre"))
    if over.area > SLACK:
        yield {"kind": "glue", "panel": flap, "measured_mm2": round(over.area, 1), "limit_mm": onto,
               "advice": "keep ink off the glue flap, or the box will not hold"}
    for name, panel in art.box.panels.items():
        seam = panel.intersection(glue)
        if name not in art.box.glue and seam.length > 1:
            short = _short(printed, panel, seam, onto, glue)
            if short:
                yield {"kind": "glue-seam", "panel": name, "limit_mm": onto, "length_mm": round(short, 1),
                       "advice": f"the ink must run {onto:g} mm onto the glue flap, or a white line shows at the corner"}


def _wrap(art):
    """A picture that runs around the box must meet itself where the last panel is glued to the first."""
    if not any(shape.data.get("wraps") for shape in art.grounds) or not {"left", "back"} <= set(art.box.panels):
        return
    first, last = art.box.panels["left"], art.box.panels["back"]
    (x1, top, _, bottom), x2 = first.bounds, last.bounds[2]
    wrong = 0
    for step in range(int((bottom - top) / STEP)):
        y = top + (step + 0.5) * STEP
        wrong += fineprint.under(art.grounds, Point(x1 + 0.05, y)) != fineprint.under(art.grounds, Point(x2 - 0.05, y))
    if wrong * STEP > JOIN:
        yield {"kind": "seam-step", "panel": "back", "measured_mm": round(wrong * STEP, 1), "limit_mm": JOIN,
               "advice": "the picture does not meet itself at the glued corner; make both ends the same height"}


def _upright(area, note):
    """Undo the turn that the layout asked for, so words and marks are compared standing up."""
    return rotate(area, -float(note.get("turn", 0)), origin=(0, 0))


def _text(folder, data, art):
    fonts = {f["role"]: f["file"] for f in data["type"]}
    for name, shapes in art.content.items():
        for shape in shapes:
            if "text" not in shape.data:
                continue
            note, size = shape.data, float(shape.data["size-mm"])
            line = typeface.outline(rec.inside(folder, fonts[note["font"]]), note["text"], size, float(note["spacing"]),
                                    float(note["weight"]) if note["weight"] else None)
            left, top, right, bottom = _upright(shape.area, note).bounds
            wide, high = line.bounds[2] - line.bounds[0], line.bounds[3] - line.bounds[1]
            if abs(right - left - wide) > SLACK or abs(bottom - top - high) > SLACK:
                yield {"kind": "text-changed", "panel": name, "text": note["text"],
                       "advice": "the outlines do not match these words; compose the artwork again"}


def _normal(colours):
    """Colour areas moved to the origin and scaled to width 1, so size and place do not matter."""
    left, top, right, _ = unary_union(list(colours.values())).bounds
    k = 1 / (right - left)
    return [affine_transform(a, [k, 0, 0, k, -left * k, -top * k]) for a in colours.values()], right - left


def _same(wanted, drawn):
    return len(drawn) == len(wanted) and all(
        min(one.symmetric_difference(other).area / one.area for other in drawn) < SAME for one in wanted)


def _marks(folder, data, art, surface):
    master, _ = _normal(visible_by_colour(svg.read(rec.inside(folder, rec.mark_file(data, surface))).shapes))
    found = []
    for name, shapes in art.content.items():
        groups = {}
        for shape in shapes:
            if len(shape.groups) > 1 and shape.groups[1].startswith("mark"):
                groups.setdefault(shape.groups[1], []).append(shape)
        for group in groups.values():
            drawn, width = _normal({colour: _upright(area, group[0].data) for colour, area in visible_by_colour(group).items()})
            same = _same(master, drawn) or (len(drawn) == 1 and _same([unary_union(master)], drawn))
            found.append({"panel": name, "width": width, "same": same, "shapes": group})
    return found
