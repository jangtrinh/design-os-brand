"""Does a pattern go on where two copies meet? Measured on the shapes of one tile, edge against edge."""
from shapely.affinity import translate
from shapely.geometry import LineString
from shapely.ops import unary_union

from design_os_brand import svg

SAME_MM = 0.05                                                  # how near two edges are one edge; a tolerance of the sum, no limit of a printer


def _edges(path):
    """The two pairs of edges of a tile, and what each colour covers."""
    drawing = svg.read(path)
    left, top, wide, high = drawing.view_box
    by_fill = {}
    for shape in drawing.shapes:
        by_fill.setdefault(shape.fill, []).append(shape.area)
    return {"left and right": (LineString([(left, top), (left, top + high)]), wide, 0),
            "top and bottom": (LineString([(left, top), (left + wide, top)]), 0, high)}, list(by_fill.values())


def seams(path):
    """How many mm of a pattern miss each other where two copies meet, for each pair of edges: a shape runs over one edge and is not drawn again at the other."""
    edges, colours = _edges(path)
    missed = {name: round(sum(_missed(areas, *edge, -SAME_MM) for areas in colours), 2) for name, edge in edges.items()}
    return {name: gap for name, gap in missed.items() if gap > SAME_MM}


def stops(path):
    """How many mm of a pattern end exactly on an edge and meet nothing. A stripe may do so, and so does a drawing that was cut off: only an eye can tell."""
    edges, colours = _edges(path)
    ends = {name: round(sum(_missed(areas, *edge, SAME_MM) for areas in colours), 2) for name, edge in edges.items()}
    return {name: gap for name, gap in ends.items() if gap > 4 * SAME_MM}


def _missed(areas, near, dx, dy, reach):
    """What comes to one edge and meets nothing at the other, one tile away. `reach` below zero counts only what runs over the edge."""
    far = translate(near, dx, dy)

    def on(edge, grow, home=(0, 0)):
        cut = unary_union([area.buffer(grow).intersection(edge) for area in areas])
        return translate(cut, *home)
    over = ((on(near, reach), on(far, SAME_MM, (-dx, -dy))), (on(far, reach, (-dx, -dy)), on(near, SAME_MM)))
    return sum(runs.difference(meets).length for runs, meets in over)
