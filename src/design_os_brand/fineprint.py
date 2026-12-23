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
        self.count = {hex_of(c["srgb"]): roles[c["role"]] for c in data["colours"]}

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


def _text(shape, art, inks, limit):
    size, under = float(shape.data["size-mm"]) * PT, ground(art, shape.area)
    fine = inks.one(shape.fill)
    smallest = limit("smallest-text" if fine else "smallest-text-several-inks")
    if size < smallest - 0.005:
        yield {"kind": "text-size", "measured_pt": round(size, 2), "limit_pt": smallest,
               "advice": "too small to print clearly" if fine else "too small for white text or a mix of inks; enlarge it or use one ink"}
    front, back = (inks.values.get(fill, [int(fill[i:i + 2], 16) / 255 for i in (1, 3, 5)]) for fill in (shape.fill, under))
    least = limit("contrast-large-text" if size >= LARGE_PT else "contrast-text")
    real = colour.contrast(front, back)
    if real < least:
        yield {"kind": "contrast", "measured": int(real * 100) / 100, "limit": least,
               "advice": f"{shape.fill} on {under} is hard to read"}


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
        name = "smallest-gap" + ("" if all(inks.one(f) for f in fills) else "-several-inks")
    yield from _thin(measure.background(unary_union(list(colours.values()))), limit(name), "narrow-gap", under)


def _thin(area, limit, kind, fill):
    spots = measure.thin_spots(area, limit)
    if spots:
        yield {"kind": kind, "colour": fill, "places": len(spots), "measured_mm": round(spots[0].width, 3), "limit_mm": limit,
               "x_mm": round(spots[0].x, 2), "y_mm": round(spots[0].y, 2),
               "advice": "draw the mark larger here, print it in one ink, or open the shape"}
