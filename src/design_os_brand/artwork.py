"""Check finished artwork on its box: bleed, safe area, glue, colours, text size, and whether the mark is still the mark."""
import math
from dataclasses import dataclass

from shapely.affinity import affine_transform, rotate, translate
from shapely.geometry import Point, Polygon, box
from shapely.ops import unary_union

from design_os_brand import blanks, bleed, clearspace, colour, dieline, fineprint, label, limits, poses, record as rec, svg, typeface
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


def lacks(folder, surface):
    """What a planned surface still needs before it can be read: a dieline, its artwork, or the files the record names for them."""
    found = [f"no {part}" for part in ("dieline", "artwork") if part not in surface]
    named = [surface["dieline"]["svg"]] if "dieline" in surface else []
    named += [surface["artwork"]] if "artwork" in surface else []
    return found + [f"no file {name}" for name in named if not rec.inside(folder, name).is_file()]


def _notes(data, surface, shape):
    """What compose wrote beside a text: its font, its size, its turn. Each check reads them, so none can judge a text without them."""
    note, words = shape.data, f"{surface['artwork']}, text {shape.data['text']!r}" if "text" in shape.data else surface["artwork"]
    if "text" in note and not note["text"].strip():
        raise rec.RecordError(f"{surface['artwork']}: a text has no words; compose the artwork again")
    needed = ("font", "size-mm", "spacing", "weight", *(("lang",) if note.get("label") else ())) if "text" in note else ()
    for name in needed:
        if name not in note:
            raise rec.RecordError(f"{words} needs data-{name}; compose the artwork again")
    for name in [name for name in ("turn", "size-mm", "spacing", "weight") if name in note]:
        if name == "weight" and not note[name]:
            continue  # the font has one weight, and nobody chose it
        try:
            clear = math.isfinite(float(note[name])) and (name != "size-mm" or float(note[name]) > 0)
        except ValueError:
            clear = False
        if not clear:
            above = " above 0" if name == "size-mm" else ""
            raise rec.RecordError(f"{words}: data-{name} must be a number{above}, and it is {note[name]!r}; compose the artwork again")
    if needed and note["font"] not in {face["role"] for face in data.get("type", [])}:
        raise rec.RecordError(f"{words}: the brand record has no font with the role {note['font']}")


def load(folder, surface):
    missing = lacks(folder, surface)
    if missing:
        raise rec.RecordError(f"surface {surface['id']} has {' and '.join(missing)} yet; `box` makes a dieline and `compose` makes the artwork")
    cut = surface["dieline"]
    box = dieline.read(rec.inside(folder, cut["svg"]), cut["style"], cut["size_mm"])
    drawing = svg.read(rec.inside(folder, surface["artwork"]))
    background, content, loose, data = [], {}, [], rec.load(folder)
    for shape in drawing.shapes:
        _notes(data, surface, shape)
        top = shape.groups[0] if shape.groups else ""
        if top == "background":
            background.append(shape)
        elif top.removeprefix("panel-") in box.panels and top.startswith("panel-"):
            content.setdefault(top.removeprefix("panel-"), []).append(shape)
        else:
            loose.append(shape)
    return Art(box, drawing, unary_union([s.area for s in background]) if background else Polygon(), background, content, loose)


def packs(data):
    """The surfaces that need artwork of their own. A screen needs none, and neither does a stamp or a sign that carries only the mark."""
    return [surface for surface in data["surfaces"] if surface["material"] != "screen" and "only_mark" not in surface]


def check(folder, only=None):
    """Every printed surface of the brand, or one of them. One that is planned and not drawn yet is named, and no pass covers it."""
    data = rec.load(folder)
    rows, findings, due = [], [], packs(data)
    for surface in due:
        if only in (None, surface["id"]):
            lack = lacks(folder, surface)
            row, found = ({"surface": surface["id"], "why": f"{' and '.join(lack)} yet"}, []) if lack else _surface(folder, data, surface)
            rows.append(row)
            findings += [{"surface": surface["id"], **f} for f in found]
    told = [f"{surface['id']}: only the mark goes on it, {surface['only_mark']}; `mark` measures it" for surface in data["surfaces"] if "only_mark" in surface]
    if not due:
        told.append("not verified: nothing in the record has artwork of its own, so there was nothing to measure")
    return {"ok": not findings and (not due or any("why" not in row for row in rows)), "surfaces": rows, "findings": findings, "told": told}


def _surface(folder, data, surface):
    art = load(folder, surface)
    row = {"surface": surface["id"], "panels": sorted(art.content)}
    if [round(v, 2) for v in art.drawing.view_box] != [round(v, 2) for v in art.box.view_box]:
        return row, [{"kind": "page", "advice": "the artwork page and the dieline page have different sizes"}]

    def limit(name):
        return limits.pick(name, surface["material"], surface)["value"]
    found = [{"kind": "loose", "advice": "a shape is in no panel and not in the background"} for _ in art.loose]
    known = {hex_of(c["srgb"]) for c in colour.printed(data, surface)}
    screen, other = {hex_of(c["srgb"]) for c in data["colours"] if "screen_only" in c}, {hex_of(c["srgb"]) for c in colour.printed(data)}
    for fill in sorted({s.fill for s in art.drawing.shapes} - known):
        why = ("is for screens only; draw it in a printed colour" if fill in screen
               else "is not one of the `colours` this surface prints" if fill in other else "is not in the brand record")
        found.append({"kind": "colour", "colour": fill, "advice": f"this colour {why}"})
    found += _safe(art, limit)
    printed = _printed(art, fineprint.Inks(data, surface, hex_of))
    found += bleed.check(art, printed, limit("bleed"))
    if art.box.glue:
        found += [*_glue(art, printed, limit("glue-ink-overlap")), *_wrap(art)]
    found += _text(folder, data, art)
    if "poses" in surface:
        found += poses.check(folder, surface["poses"], data)
    marks = _marks(folder, data, art, surface)
    found += clearspace.check(data, art, marks)
    found += fineprint.check(data, surface, art, marks)
    found += label.check(folder, data, surface, art)
    row["closest"], row["bleed_mm"] = {**(fineprint.closest(data, surface, art) or {}), **label.closest(folder, data, surface, art)}, limit("bleed")
    row["blanks"] = blanks.of(art)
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
            short = bleed.short(printed, panel, seam, onto, glue)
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


def _points(contours, turn=0.0):
    """Every point of an outline, stood upright and counted from the first one."""
    points = [point for contour in contours for _, *some in contour for point in some]
    across, down = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    x0, y0 = points[0] if points else (0, 0)
    return [((x - x0) * across + (y - y0) * down, (y - y0) * across - (x - x0) * down) for x, y in points]


def _strokes(contours):
    return [[(kind, len(some)) for kind, *some in contour] for contour in contours]


def _same_letters(shape, d):
    """The words as the font draws them. A line that lost one tone mark keeps its width and its height, so the shapes are compared."""
    rings, commands = svg.outline(d)
    turn, slack = float(shape.data.get("turn", 0)), min(SLACK, float(shape.data["size-mm"]) / 100)  # a dot in small print is small too
    drawn, wanted = _points(shape.contours, turn), _points(commands)
    if not shape.even_odd and _strokes(shape.contours) == _strokes(commands) and all(math.dist(a, b) < slack / 2 for a, b in zip(drawn, wanted)):
        return True
    right, seen = svg.fill_area(rings) if rings else Polygon(), _upright(shape.area, shape.data)
    if right.is_empty:
        return False
    moved = translate(seen, right.bounds[0] - seen.bounds[0], right.bounds[1] - seen.bounds[1])
    return right.symmetric_difference(moved).buffer(-slack).is_empty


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
            if abs(right - left - wide) > SLACK or abs(bottom - top - high) > SLACK or not _same_letters(shape, line.d):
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
