"""Which parts of a print an eye can tell from what lies below them.

A list of inks cannot answer that. A white word is lost on a white shirt and clear on a dark panel of the same print. So each shape is compared with what is
really below it: the thing itself, or the ink that was put down before.
"""
from shapely.geometry import box
from shapely.ops import unary_union

from design_os_brand import colour, compose, limits

DYE = ("sublimation",)                                          # a dye goes into the thing and has no white, so what is below shows through
TOUCH_MM2 = 0.5                                                 # two areas that share less than this only touch
MOST = 0.9                                                      # a shape is lost when this share of what is left open of it lies on a colour like its own


def _below(open_, earlier, ground):
    """What lies under an open area, as (colour, area): the latest ink first, then the thing."""
    for shape, fill in reversed(earlier):
        if open_.is_empty:
            return
        part = open_.intersection(shape)
        if not part.is_empty:
            yield fill, part.area
            open_ = open_.difference(shape)
    yield ground, open_.area


def _apart(area, scale):
    """Each separate shape of one path by itself, so that four letters are not hidden behind a fifth. Those too small to judge alone are judged together."""
    parts = [part for part in getattr(area, "geoms", [area]) if part.area > 0]
    small = [part for part in parts if part.area * scale ** 2 < TOUCH_MM2]
    return [part for part in parts if part.area * scale ** 2 >= TOUCH_MM2] + ([unary_union(small)] if small else [])


def unseen(data, thing, one, drawing):
    """(findings, what only an eye can judge) for one print. Two colours count as one when they are as near as a print may come to its colour on the screen."""
    known = {compose.hex_of(row["srgb"]).lower(): row for row in data["colours"]}
    cloth = next((row["srgb"] for row in data["colours"] if row["role"] == thing["colour"]), None)
    if cloth is None:
        return [], []
    left, top, wide, high = drawing.view_box
    scale, page, dye = one["width_mm"] / wide, box(left, top, left + wide, top + high), one["process"] in DYE
    look = {fill: colour.dyed(row["srgb"], cloth) if dye else row["srgb"] for fill, row in known.items()} | {None: cloth}
    shapes = [(part, shape.fill.lower()) for shape in drawing.shapes if shape.fill.lower() in known for part in _apart(shape.area.intersection(page), scale)]
    least, clear, lost, best = limits.pick("colour-difference"), limits.pick("contrast-graphic", "screen"), {}, {}
    for n, (area, fill) in enumerate(shapes):
        over = [other for other, _ in shapes[n + 1:] if other.intersects(area)]
        open_ = area
        for other in over:
            open_ = open_.difference(other)
        if open_.area * scale ** 2 < TOUCH_MM2:
            continue
        alike = 0
        for under, size in _below(open_, shapes[:n], None):
            apart = colour.difference(colour.lab_of(look[fill]), colour.lab_of(look[under]))
            if apart <= least["value"]:
                alike += size
            elif size > open_.area * (1 - MOST):
                best[fill] = max(best.get(fill, 0), colour.contrast(look[fill], look[under]))
        carries = any(other.intersection(area).area * scale ** 2 > TOUCH_MM2 for other in over)
        if alike >= MOST * open_.area and not carries:
            under = max(_below(open_, shapes[:n], None), key=lambda row: row[1])[0]
            lost.setdefault((fill, under), []).append(open_)
    found = []
    for (fill, under), areas in lost.items():
        apart, spot = round(colour.difference(colour.lab_of(look[fill]), colour.lab_of(look[under])), 1), areas[0].representative_point()
        where = f"{len(areas)} shape{'s' * (len(areas) > 1)}, the first {(spot.x - left) * scale:.0f} mm from the left and {(spot.y - top) * scale:.0f} mm from the top"
        why = f"on the {thing['kind']} itself, which is {thing['colour']}" if under is None else f"on {known[under]['role']}, printed below"
        found.append({"kind": "cannot-be-seen", "text": known[fill]["role"], "measured": apart, "limit": least,
                      "advice": f"{where}, lie {why}, and look the same; " + ("a dye has no white, so the thing must be white" if dye and under is None else "take another colour, or take the shapes out")})
    faint = [f"whether people can see {known[fill]['role']}; where it stands out most its contrast is {value:.2f}, and {clear['value']:g} is the least for a sign on a screen; look at it on the {thing['kind']}"
             for fill, value in best.items() if value < clear["value"] and known[fill]["role"] not in {row["text"] for row in found}]
    return found, faint
