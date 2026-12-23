"""The screen set: avatar, cover, and three posts that join into one pass when they are swiped. One unit is 10 pixels.

    python source/screens.py [FOLDER]        writes screen/ in the brand folder, or the folder named

On the posts the road climbs from the first picture to the third, and each picture holds one step of making the tea: how much, how hot, how long.
"""
import math
import subprocess
import sys
from pathlib import Path

from shapely import affinity
from shapely.geometry import Point, box

from design_os_brand import compose, svg as reader, typeface
from land import BUD, HERE, LEAF, PAPER, PINE, hills, smooth, taper, turned_over, under

BOLD, TEXT = HERE / "fonts/NationalPark-Bold.ttf", HERE / "fonts/NationalPark-Regular.ttf"
WIDE, HIGH = 108.0, 135.0                        # one post


def drawing(shapes, wide, high, words=(), left=0.0):
    """Shapes with x to the right and y up from the foot, cut to one picture that starts at `left`."""
    page, body = box(left, 0, left + wide, high), [f'<path d="M0 0H{wide:g}V{high:g}H0Z" fill="{PAPER}"/>']
    for shape, ink in shapes:
        d = compose.path_of(affinity.translate(turned_over(shape.intersection(page)), -left, high).simplify(0.01))
        if d:
            body.append(f'<path d="{d}" fill="{ink}"/>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {wide:g} {high:g}" width="{wide * 10:g}" height="{high * 10:g}">'
            f'{"".join(body)}{"".join(words)}</svg>\n')


def say(words, x, y, size, font=BOLD, ink=PINE):
    return f'<path transform="translate({x:g} {y:g})" d="{typeface.outline(font, words, size).d}" fill="{ink}"/>'


def mark(x, y, wide, white=False):
    """The master at one width. White: the name and the slope in one white, for a dark ground."""
    drawn = reader.read(HERE / "mark/master.svg")
    k = wide / drawn.view_box[2]
    return "".join(f'<path transform="translate({x:g} {y:g}) scale({k:.5f})" d="{compose.path_of(s.area)}" fill="{PAPER if white else s.fill}"/>' for s in drawn.shapes)


def pass_():
    """The three posts as one land, 324 wide: every line runs on from one picture to the next."""
    area = box(-6, -6, 3 * WIDE + 6, HIGH + 6)
    far = lambda x: 66 + 0.115 * x + 4.6 * math.sin(x / 33 + 2.9)
    mid = lambda x: 46 + 0.085 * x + 5.2 * math.sin(x / 29 + 0.9)
    near = lambda x: 21 + 0.05 * x + 5.0 * math.sin(x / 36 + 4.0)
    way = smooth([(-14, 9), (0, 11), (34, 12), (70, 15), (88, 23), (78, 32), (48, 33), (26, 38), (32, 47), (62, 49), (108, 45), (140, 41), (174, 44), (192, 53),
                  (178, 62), (150, 63), (134, 69), (142, 77), (170, 77), (216, 71), (246, 71), (276, 75), (290, 82), (278, 89), (258, 90), (250, 94.5),
                  (260, 99), (276, 101)])
    road = taper(way, 14, 2.6).intersection(under(area, lambda x: far(x) + 0.2))
    return [*hills(area, [(far, BUD, LEAF), (mid, LEAF, BUD), (near, PINE, LEAF)], road, gap=5.2, thick=1.35, clear=1.7), (road, PAPER)]


def avatar():
    """One bend of the road on the hills. Everything that matters lies inside the circle an app cuts out."""
    area = box(-3, -3, 83, 83)
    top = lambda x: 63 + 3.2 * math.sin(x / 13 + 0.4)
    mid = lambda x: 43 + 3.0 * math.sin(x / 13 + 3.2)
    near = lambda x: 22 + 3.0 * math.sin(x / 14 + 1.4)
    way = smooth([(6, -8), (14, 4), (34, 14), (54, 20), (60, 28), (50, 34.5), (32, 38), (25, 45), (33, 51), (46, 54), (50, 59), (47, 66)])
    road = taper(way, 15, 5).intersection(under(area, lambda x: top(x) + 0.1))
    return [*hills(area, [(top, BUD, LEAF), (mid, LEAF, BUD), (near, PINE, LEAF)], road, gap=5.4, thick=1.7, clear=1.8), (road, PAPER)]


def cover():
    area = box(-4, -4, 168, 66)
    far = lambda x: 12 + 0.235 * x + 3.2 * math.sin(x / 22 + 1.2)
    mid = lambda x: 5 + 0.18 * x + 3.0 * math.sin(x / 19 + 3.4)
    near = lambda x: -4 + 0.12 * x + 2.8 * math.sin(x / 21 + 0.4)
    way = smooth([(46, -8), (62, 0), (96, 6), (134, 9), (148, 14.5), (138, 20), (114, 21), (104, 25.5), (112, 30.5), (134, 32), (146, 36), (142, 40.5), (130, 42.5), (128, 45)])
    road = taper(way, 9, 1.7).intersection(under(area, lambda x: far(x) + 0.1))
    return [*hills(area, [(far, BUD, LEAF), (mid, LEAF, BUD), (near, PINE, LEAF)], road, gap=3.3, thick=0.9, clear=1.1), (road, PAPER)]


def main(folder):
    folder.mkdir(exist_ok=True)
    land, steps = pass_(), (("3 g", "trà búp"), ("80 °C", "nước để nguội bớt"), ("2 phút", "rồi rót hết"))
    files = {"avatar": drawing(avatar(), 80, 80), "cover": drawing(cover(), 164, 62.4, [mark(9, 9, 62)])}
    for n, (big, small) in enumerate(steps):
        files[f"post-{n + 1}"] = drawing(land, WIDE, HIGH, [say(big, 9, 27, 22), say(small, 9.4, 41, 6.4, TEXT)], n * WIDE)
    for name, text in files.items():
        (folder / f"{name}.svg").write_text(text, encoding="utf-8")
        subprocess.run(["rsvg-convert", str(folder / f"{name}.svg"), "-o", str(folder / f"{name}.png")], check=True)
    print("wrote", *files)


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "screen")
