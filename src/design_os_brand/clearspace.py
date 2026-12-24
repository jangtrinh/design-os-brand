"""Free ground around the mark: nothing else may stand close to it, and the colour under it may not change close to it."""
from shapely.affinity import rotate
from shapely.geometry import Polygon
from shapely.ops import unary_union

SLACK = 0.05


def frame(mark):
    """The mark's own upright rectangle, turned as the mark is turned on the panel, and its height."""
    turn = float(mark["shapes"][0].data.get("turn", 0))
    upright = rotate(unary_union([s.area for s in mark["shapes"]]), -turn, origin=(0, 0)).envelope
    return rotate(upright, turn, origin=(0, 0)), upright.bounds[3] - upright.bounds[1]


def grounds(shapes, zone):
    """What each colour of the background shows inside the zone, the last drawn on top."""
    seen, covered = {}, Polygon()
    for shape in reversed(shapes):
        part = shape.area.intersection(zone)
        if part.area > 0:
            seen.setdefault(shape.fill, []).append(part.difference(covered))
            covered = covered.union(part)
    seen["bare board"] = [zone.difference(covered)]
    return {ink: area for ink, area in ((ink, unary_union(parts).buffer(-SLACK)) for ink, parts in seen.items()) if not area.is_empty}


def check(data, art, marks):
    share = data["mark"]["clear_space"]["share_of_height"]
    for mark in marks:
        rectangle, tall = frame(mark)
        need = share * tall
        own = {id(s) for s in mark["shapes"]}
        others = [s for shapes in art.content.values() for s in shapes if id(s) not in own]
        nearest = min(others, key=lambda s: rectangle.distance(s.area), default=None)
        for found in _near(mark, "another element", rectangle.distance(nearest.area) if nearest else need, need):
            yield {**found, **({"text": nearest.data["text"]} if "text" in nearest.data else {})}
        under = grounds(art.grounds, rectangle.buffer(need, join_style="mitre"))
        first = max(under, key=lambda ink: under[ink].intersection(rectangle).area)
        around = [area.difference(rectangle.buffer(SLACK)) for ink, area in under.items() if ink != first]
        rest = [area for area in around if not area.is_empty]         # a plate laid only behind the mark is part of its drawing
        yield from _near(mark, "another ground colour", min((rectangle.distance(a) for a in rest), default=need), need)


def _near(mark, what, gap, need):
    if gap < need - 2 * SLACK:
        yield {"kind": "clear-space", "panel": mark["panel"], "near": what, "measured_mm": round(gap, 2), "limit_mm": round(need, 2),
               "advice": f"{what} stands too close to the mark; move it or make the mark smaller"}
