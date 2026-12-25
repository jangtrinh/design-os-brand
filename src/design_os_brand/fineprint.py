"""Small text and thin lines, judged by how many inks print them and by what they are printed on."""
from shapely.ops import unary_union

from design_os_brand import colour, limits, measure

PT = 72 / 25.4
LARGE_PT = 18
BARE = "#ffffff"


class Inks:
    """Ink counts by drawn colour. An unknown count is treated as several inks, the stricter case."""

    def __init__(self, data, surface, hex_of):
        self.values = {hex_of(c["srgb"]): c["srgb"] for c in data["colours"]}
        roles = colour.inks(data, surface)
        self.count = {hex_of(c["srgb"]): roles[c["role"]] for c in colour.printed(data, surface)}

    def one(self, fill):
        return self.count.get(fill) == 1

    def none(self, fill):
        return self.count.get(fill) == 0 or (fill == BARE and fill not in self.count)


def ground(art, area, below=()):
    """The colour under a shape: the last drawn background shape that holds its middle, or bare board."""
    return under([*art.grounds, *below], area.representative_point())


def under(grounds, point):
    for shape in reversed(grounds):
        if shape.area.contains(point):
            return shape.fill
    return BARE


def grounds(art, area):
    """Every colour that a shape stands on, bare board included. A sliver under one part in a hundred does not count."""
    left, found, least = area, [], area.area / 100
    for shape in reversed(art.grounds):
        part = left.intersection(shape.area)
        if part.area > least:
            found.append(shape.fill)
        left = left.difference(shape.area)
    return list(dict.fromkeys(found + ([BARE] if left.area > least or not found else [])))


def check(data, surface, art, marks):
    from design_os_brand.compose import hex_of
    inks = Inks(data, surface, hex_of)

    def limit(name):
        return limits.pick(name, surface["material"], surface)["value"]
    found = []
    for panel, shapes in art.content.items():
        for shape in shapes:
            if "text" in shape.data:
                found += [{"panel": panel, "text": shape.data["text"], **f} for f in _text(shape, art, inks, limit)]
    seen = set()
    for mark in marks:
        key = (round(mark["width"], 2), tuple(s.fill for s in mark["shapes"]), ground(art, mark["shapes"][0].area))
        if key not in seen:
            seen.add(key)
            found += [{"panel": mark["panel"], **f} for f in _mark(mark, art, inks, limit)]
    return found


def _smallest(fill, inks, limit):
    """The lowest text size for this fill, or None where no source gives a safe size."""
    if inks.one(fill):
        return limit("smallest-text")
    for name in (("smallest-text-white",) if inks.none(fill) else ()) + ("smallest-text-several-inks",):
        try:
            return limit(name)
        except limits.LimitError:
            continue
    return None


def _read(shape, art, inks, limit):
    """Size and contrast of one line of text, each beside the number it must reach. Of several grounds the worst one counts."""
    size, fine = float(shape.data["size-mm"]) * PT, inks.one(shape.fill)

    def seen(fill):
        return inks.values.get(fill, [int(fill[i:i + 2], 16) / 255 for i in (1, 3, 5)])
    contrast, under = min((colour.contrast(seen(shape.fill), seen(fill)), fill) for fill in grounds(art, shape.area))
    return {"size": size, "smallest": _smallest(shape.fill, inks, limit), "fine": fine, "contrast": contrast, "under": under,
            "least": limit("print-contrast-large-text" if size >= LARGE_PT else "print-contrast-text")}


def closest(data, surface, art):
    """The text nearest to its limit, for the proof sheet. None when there is no text."""
    from design_os_brand.compose import hex_of
    inks = Inks(data, surface, hex_of)
    rows = [_read(s, art, inks, lambda name: limits.pick(name, surface["material"], surface)["value"])
            for shapes in art.content.values() for s in shapes if "text" in s.data]
    if not rows:
        return None
    sized = [r for r in rows if r["smallest"]]
    if not sized:
        return None
    size, tone = min(sized, key=lambda r: r["size"] / r["smallest"]), min(rows, key=lambda r: r["contrast"] / r["least"])
    return {"text_pt": round(size["size"], 2), "text_limit_pt": size["smallest"],
            "contrast": int(tone["contrast"] * 100) / 100, "contrast_limit": tone["least"]}


def _text(shape, art, inks, limit):
    row = _read(shape, art, inks, limit)
    if row["smallest"] is None:
        yield {"kind": "text-inks", "advice": "no source gives a safe size for text built from several inks here; print it in one ink"}
    elif row["size"] < row["smallest"] - 0.005:
        yield {"kind": "text-size", "measured_pt": round(row["size"], 2), "limit_pt": row["smallest"],
               "advice": "too small to print clearly" if row["fine"] else
               "too small for white text or a mix of inks; enlarge it or use one ink"}
    if row["contrast"] < row["least"]:
        yield {"kind": "contrast", "measured": int(row["contrast"] * 100) / 100, "limit": row["least"],
               "advice": f"{shape.fill} on {row['under']} is hard to read"}


def _mark(mark, art, inks, limit):
    from design_os_brand.mark import visible_by_colour
    colours = visible_by_colour(mark["shapes"])
    under = ground(art, mark["shapes"][0].area)
    behind = "" if inks.one(under) or inks.none(under) else "-several-inks"
    for fill, area in colours.items():
        name = f"smallest-gap{behind}" if inks.none(fill) else "smallest-part" + ("" if inks.one(fill) else "-several-inks")
        yield from _thin(area, limit(name), "thin-part", fill)
    fills = set(colours)
    if all(inks.none(f) for f in fills):
        name = f"smallest-part{behind}"
    else:
        simple = not behind and all(inks.one(f) or inks.none(f) for f in fills)
        name = "smallest-gap" + ("" if simple else "-several-inks")
    yield from _thin(measure.background(unary_union(list(colours.values()))), limit(name), "narrow-gap", under)


def _thin(area, limit, kind, fill):
    spots = measure.thin_spots(area, limit)
    if spots:
        yield {"kind": kind, "colour": fill, "places": len(spots), "measured_mm": round(spots[0].width, 3), "limit_mm": limit,
               "x_mm": round(spots[0].x, 2), "y_mm": round(spots[0].y, 2),
               "advice": "draw the mark larger here, print it in one ink, or open the shape"}
