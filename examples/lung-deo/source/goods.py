"""The shirt for two people on one motorbike, and the mug with a bend for every sip. Millimetres, x to the right, y up from the foot.

    python source/goods.py [FOLDER]        writes goods/ in the brand folder, or the folder named

The person behind reads the back of the shirt, the driver wears the other half of the joke on the chest. The road leaves the full stop of the last word.
"""
import math
import sys
from pathlib import Path

from shapely import affinity
from shapely.geometry import box
from shapely.ops import unary_union

from design_os_brand import compose, svg as reader, typeface
from land import BUD, HERE, LEAF, PAPER, PINE, hills, smooth, taper, turned_over, under

BOLD = HERE / "fonts/NationalPark-Bold.ttf"


def letters(words, size, x, y):
    """Words as a shape, y up, with the baseline at y."""
    line = typeface.outline(BOLD, words, size)
    drawn = reader.read_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 9 9"><path d="{line.d}" fill="#000000"/></svg>')
    return affinity.translate(turned_over(unary_union([shape.area for shape in drawn.shapes])), x, y).simplify(0.02)


def page(shapes, wide, high):
    body = "".join(f'<path d="{compose.path_of(affinity.translate(turned_over(shape), 0, high))}" fill="{ink}"/>' for shape, ink in shapes if not shape.is_empty)
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {wide:g} {high:g}" width="{wide:g}mm" height="{high:g}mm">{body}</svg>\n'


def rows(area, tops, road, look):
    """Only the tea rows of each hill, near ones wider apart than far ones, with the cloth left bare around the road."""
    out = []
    for n, (gap, thick, clear) in enumerate(look):
        drawn = hills(area, [(top, BUD, PAPER if k == n else None) for k, top in enumerate(tops)], road, gap=gap, thick=thick, clear=clear)
        out += [shape for shape, ink in drawn if ink == PAPER]
    return unary_union(out)


def back():
    """One ink. The words stand at the shoulders; the road runs from their full stop down to the hem."""
    wide, high, size = 260.0, 380.0, 38.5
    first, second = high - 40, high - 86
    said = letters("thì chỉ đường", size, 0, second)
    stop = (said.bounds[2] + 7.5, second + 3)
    way = smooth([stop, (246, 270), (196, 258), (120, 250), (82, 234), (104, 215), (172, 204), (212, 184), (190, 158), (112, 142), (58, 116), (78, 78), (150, 54), (186, 22), (182, -16)])
    road = taper(way, 6.6, 46)
    tops = [lambda x: 262 - 0.10 * x + 9 * math.sin(x / 46 + 1.0), lambda x: 178 + 0.12 * x + 9 * math.sin(x / 52 + 3.6), lambda x: 104 - 0.10 * x + 11 * math.sin(x / 60 + 0.4)]
    area = box(0, 0, wide, high)
    land = rows(area, tops, road, ((7.6, 1.5, 4), (10.4, 2.0, 5.5), (14, 2.8, 7)))
    return page([(unary_union([letters("Ngồi sau", size, 0, first), said, road.intersection(area), land]).simplify(0.02), PAPER)], wide, high)


def chest():
    wide, high = 86.0, 40.0
    return page([(unary_union([letters("Ngồi trước", 16.5, 0, 21), letters("thì lái.", 16.5, 0, 1.5)]), PAPER)], wide, high)


def mug():
    """The land climbs round the mug to the rim, where the lips meet the end of the road."""
    wide, high = 208.0, 84.0
    area, wider = box(0, 0, wide, high), box(-9, 0, wide + 9, high)                  # rows run past the edge, then the page cuts them
    far = lambda x: 34 + 0.225 * x + 4.0 * math.sin(x / 24 + 2.6)
    mid = lambda x: 22 + 0.165 * x + 4.6 * math.sin(x / 23 + 0.7)
    near = lambda x: 9 + 0.075 * x + 3.6 * math.sin(x / 27 + 3.7)
    way = smooth([(-8, 7), (10, 8), (44, 8), (66, 13), (58, 21), (34, 25), (30, 32), (52, 35), (92, 30), (120, 33), (122, 41), (98, 46), (92, 52), (112, 55), (146, 51),
                  (170, 54), (170, 62), (150, 66), (148, 71), (164, 74), (184, 76), (196, 86)])
    road = taper(way, 10, 3).intersection(under(wider, lambda x: far(x) + 0.2)).simplify(0.02)
    land = hills(wider, [(far, BUD, LEAF), (mid, LEAF, BUD), (near, PINE, LEAF)], road, gap=4.6, thick=1.1, clear=1.4, floor=3.8)
    said = unary_union([letters("Mỗi ngụm", 11.5, 5, 67), letters("một khúc cua.", 11.5, 5, 53)])
    # the road is the bare white of the mug, because this process has no white ink
    bare = [((shape.buffer(-0.3).buffer(0.3) if thin else shape).simplify(0.02).intersection(area).difference(road), ink) for thin, (shape, ink) in zip((0, 1) * 3, land)]
    return page([*bare, (said, PINE)], wide, high)


def main(folder):
    folder.mkdir(parents=True, exist_ok=True)
    for name, drawn in (("shirt-back", back()), ("shirt-chest", chest()), ("mug", mug())):
        (folder / f"{name}.svg").write_text(drawn, encoding="utf-8")


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "goods")
