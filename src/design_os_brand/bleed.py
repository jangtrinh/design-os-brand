"""Ink at a cut edge must run on past it, in the same colour, or a crooked cut leaves an edge of something else."""
from shapely.geometry import LineString, Point, box
from shapely.ops import linemerge
from shapely.prepared import prep

from design_os_brand import fineprint

SLACK = 0.02
STEP = 0.2
ON_THE_LINE = 0.1


def check(art, printed, bleed):
    """Where ink reaches a cut edge, it must run on past it, or a crooked cut leaves a white edge."""
    outside = box(*art.box.blank.buffer(bleed + 1).bounds).difference(art.box.blank)
    for name, panel in art.box.panels.items():
        if name in art.box.glue:
            continue
        missing = short(printed, panel, panel.boundary.intersection(art.box.cuts.buffer(SLACK)), bleed, outside)
        if missing:
            yield {"kind": "bleed", "panel": name, "limit_mm": bleed, "length_mm": round(missing, 1),
                   "advice": f"the ink must run {bleed:g} mm past the cut line"}
    for name, length in _stops(art, bleed).items():
        yield {"kind": "bleed", "panel": name, "limit_mm": bleed, "length_mm": round(length, 1),
               "advice": f"a picture ends along the cut line and another colour shows beyond it; run it {bleed:g} mm past the line"}


def short(ink, panel, edge, reach, allowed):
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


def _stops(art, bleed):
    """The longest picture edge, by panel, that lies on a cut line while another colour runs on beyond it.

    A crooked cut would show a sliver of that colour. A pattern that crosses the line, or a corner, makes short pieces. They do not count.
    """
    line, found = art.box.blank.boundary.buffer(ON_THE_LINE), {}
    for shape in art.grounds:
        edge = shape.area.boundary.intersection(line)
        for part in _lines(linemerge(edge) if edge.geom_type == "MultiLineString" else edge):
            run = 0.0
            for number in range(int(part.length / STEP)):
                panel = _ends_here(art, bleed, part.interpolate(number * STEP), part.interpolate((number + 1) * STEP))
                run = run + STEP if panel else 0.0
                if run > max(2 * bleed, found.get(panel, 0)):
                    found[panel] = run
    return found


def _ends_here(art, bleed, a, b):
    """The panel on the inner side of this piece of picture edge, when the colour beyond the cut is ink of another colour."""
    long = a.distance(b)
    if long < SLACK:
        return None
    x, y, across, down = (a.x + b.x) / 2, (a.y + b.y) / 2, (b.y - a.y) / long * 0.15, (a.x - b.x) / long * 0.15
    inside, beyond = sorted((Point(x + k * across, y + k * down) for k in (-1, 1)), key=art.box.blank.contains, reverse=True)
    if not art.box.blank.contains(inside) or art.box.blank.contains(beyond):
        return None
    if LineString([beyond, (x + (beyond.x - x) / 0.15 * bleed, y + (beyond.y - y) / 0.15 * bleed)]).intersects(art.box.blank):
        return None  # a notch: the two sides are closer than one bleed, so they share it
    if fineprint.under(art.grounds, beyond) in (fineprint.BARE, fineprint.under(art.grounds, inside)):
        return None
    panel = min(art.box.panels, key=lambda name: art.box.panels[name].distance(inside))
    return None if panel in art.box.glue else panel
