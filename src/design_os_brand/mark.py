"""Check the mark at the size it is really printed: thin parts, narrow gaps, and the smallest screen size."""
from xml.sax.saxutils import escape

from shapely.ops import unary_union

from design_os_brand import limits, measure, record as rec, svg


class MarkError(Exception):
    """The mark cannot be checked."""


def visible_by_colour(shapes):
    """What each colour still shows after later shapes cover earlier ones."""
    seen = {}
    for shape in shapes:
        for colour in seen:
            seen[colour] = seen[colour].difference(shape.area)
        seen[shape.fill] = unary_union([seen[shape.fill], shape.area]) if shape.fill in seen else shape.area
    return {colour: area for colour, area in seen.items() if not area.is_empty}


def _findings(colours, ink, scale, part, gap):
    found = []
    left, top = ink.bounds[:2]
    looks = [("part", colour, area, part) for colour, area in colours.items()]
    looks.append(("gap", None, measure.background(ink), gap))
    for kind, colour, area, limit in looks:
        for spot in measure.thin_spots(area, limit["value"] / scale):
            found.append({"kind": kind, "colour": colour, "x": round(spot.x, 3), "y": round(spot.y, 3),
                          "x_mm": round((spot.x - left) * scale, 2), "y_mm": round((spot.y - top) * scale, 2),
                          "width_mm": round(spot.width * scale, 3), "limit_mm": limit["value"]})
    return found


def _measured(folder, file):
    """Colours, ink, width, thinnest part and narrowest gap of one drawing, in its own units."""
    drawing = svg.read(rec.inside(folder, file))
    if not drawing.shapes:
        raise MarkError(f"{file} draws nothing")
    colours = visible_by_colour(drawing.shapes)
    ink = unary_union(list(colours.values()))
    return (colours, ink, ink.bounds[2] - ink.bounds[0], min(measure.narrowest(area) for area in colours.values()),
            measure.narrowest(measure.background(ink)))


def audit(folder):
    data = rec.load(folder)
    master = data["mark"]["master"]
    seen = {master: _measured(folder, master)}
    rows = []
    for surface in data["surfaces"]:
        if surface["material"] == "screen":
            continue
        file = rec.mark_file(data, surface)
        colours, ink, width, thinnest, narrowest = seen[file] = seen.get(file) or _measured(folder, file)
        scale = surface["mark_width_mm"] / width
        part = limits.pick("smallest-part", surface["material"], surface)
        gap = limits.pick("smallest-gap", surface["material"], surface)
        rows.append({"surface": surface["id"], "material": surface["material"], "mark_width_mm": surface["mark_width_mm"],
                     "form": surface.get("mark_form", "master"),
                     "thinnest_part_mm": round(thinnest * scale, 3),
                     "narrowest_gap_mm": round(narrowest * scale, 3) if narrowest < width else None,
                     "limits": {"part": part, "gap": gap},
                     "findings": _findings(colours, ink, scale, part, gap)})
    colours, _, width, thinnest, narrowest = seen[master]
    scale = data["mark"]["min_width_px"] / width
    screen = {"width_px": data["mark"]["min_width_px"], "thinnest_part_px": round(thinnest * scale, 2),
              "narrowest_gap_px": round(narrowest * scale, 2) if narrowest < width else None,
              "note": "measured only; no standard sets a limit, so an owner judges it by eye"}
    told = [] if rows else ["not verified: no surface in the record is printed, so no part of the mark was measured in mm"]
    return {"ok": not any(row["findings"] for row in rows), "colours": sorted(colours), "surfaces": rows,
            "screen": screen, "told": told}


def picture(folder, result):
    """The mark in grey with every finding numbered, one row per surface, and the numbers listed below it."""
    data = rec.load(folder)
    named = {surface["id"]: surface for surface in data["surfaces"]}
    if not result["surfaces"]:
        raise MarkError("no surface in the record is printed, so there is no size to show the mark at")
    parts, down, frames = [], 0, []
    for row in result["surfaces"]:
        text = rec.inside(folder, rec.mark_file(data, named[row["surface"]])).read_text(encoding="utf-8")
        x, y, width, height = svg.read_text(text).view_box
        unit = width / 100
        body = text[text.index(">", text.index("<svg")) + 1:text.rindex("</svg>")]
        frames.append((x - 6 * unit, y - 9 * unit, x + width + 6 * unit))
        count = len(row["findings"])
        title = f"{row['surface']}, {row['material']}, mark {row['mark_width_mm']:g} mm wide: " + (
            "nothing below the limit" if not count else f"{count} place{'' if count == 1 else 's'} below the limit")
        parts.append(f'<g transform="translate(0 {down})">' + _text(x, y - 3 * unit, 2.6 * unit, title, "#000000", "bold")
                     + f'<g opacity="0.35">{body}</g>')
        for number, f in enumerate(row["findings"], 1):
            parts.append(f'<circle cx="{f["x"]}" cy="{f["y"]}" r="{0.9 * unit}" fill="#d00000"/>'
                         + _text(f["x"], f["y"] + 0.45 * unit, 1.3 * unit, str(number), "#ffffff", "bold", "middle"))
            what = "gap" if f["kind"] == "gap" else f"part {f['colour']}"
            parts.append(_text(x + (number - 1) % 3 * 34 * unit, y + height + (5 + (number - 1) // 3 * 3) * unit, 1.8 * unit,
                               f"{number}  {what} {f['width_mm']:.3f} mm, needs {f['limit_mm']:.2f} mm", "#000000"))
        parts.append("</g>")
        down += height + (14 + (count + 2) // 3 * 3) * unit
    left, top, right = min(f[0] for f in frames), min(f[1] for f in frames), max(f[2] for f in frames)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{left} {top} {right - left} {down}"><rect x="{left}" y="{top}" '
            f'width="{right - left}" height="{down}" fill="#ffffff"/>' + "".join(parts) + "</svg>\n")


def _text(x, y, size, words, colour, weight="normal", anchor="start"):
    return (f'<text x="{x}" y="{y}" font-family="Helvetica, Arial, sans-serif" font-size="{size}" font-weight="{weight}" '
            f'text-anchor="{anchor}" fill="{colour}">{escape(words)}</text>')
