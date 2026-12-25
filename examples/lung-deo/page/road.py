"""The road that carries the reader to three of the chapters: hills with tea rows, drawn by `source/land.py`, and one white road.

    python page/road.py        writes hills-NAME.svg and road-NAME.svg beside this file

Each band does its own work for what comes after it. `climb` opens the road up the pass to the hills where the tea grows. `bends` turns three times,
as the knob on the box does. `summit` is the end: the road goes up one mountain, narrower all the way, as in the mark, and carries on over the top.
The hills stand still; only the road opens.
"""
import sys
from math import exp, pi, sin
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "source"), str(HERE.parents[2] / "src")]

from shapely.geometry import Polygon, box  # noqa: E402

from halfway import BUD, LEAF, PAPER, PINE  # noqa: E402
from land import hills, smooth, taper  # noqa: E402

WIDE = 1600


def wave(height, at, size, turns, phase):
    return lambda x: height * at + height * size * sin(turns * 2 * pi * x / WIDE + phase)


def peak(height, at, rise, middle, spread):
    return lambda x: height * at + height * rise * exp(-((x - middle) / spread) ** 2)


def path(area, high):
    rings = [area] if area.geom_type == "Polygon" else [g for g in getattr(area, "geoms", []) if g.geom_type == "Polygon"]
    rings = [one for one in rings if one.area > 200]      # a splinter left beside the road reads as dirt
    return "".join("M" + "L".join(f"{x:.0f} {high - y:.0f}" for x, y in ring.coords[:-1]) + "Z"
                   for one in rings for ring in (one.exterior, *one.interiors))


def drawing(high, shapes):
    body = "".join(f'<path d="{path(shape, high)}" fill="{ink}"/>' for shape, ink in shapes)
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDE} {high}" preserveAspectRatio="xMidYMid slice">{body}</svg>\n'


def band(high, tops, points, first, last, phase):
    """`tops` are the sky lines from the far hill to the near one; `points` is the road from the top down, in shares of the height."""
    road = taper(smooth([(x, high * z) for x, z in points]), first, last)
    low = wave(high, 0.07, 0.05, 1.4, phase)
    ground = Polygon([(-20, high + 60), *((x, low(x)) for x in range(-20, WIDE + 40, 20)), (WIDE + 20, high + 60)])
    layers = [(tops[0], BUD, LEAF), (tops[1], LEAF, BUD), (tops[2], PINE, LEAF)]
    land = hills(ground, layers, road, gap=15, thick=4, clear=9, floor=high * 0.08)
    return drawing(high, land), drawing(high, [(road.intersection(box(-5, -5, WIDE + 5, high + 5)), PAPER)])


def bands():
    yield "climb", band(440, [wave(440, 0.82, 0.09, 1.1, 0.4), wave(440, 0.6, 0.11, 0.8, 2.8), wave(440, 0.36, 0.09, 1.3, 4.8)],
                        [(930, 1.2), (930, 0.94), (760, 0.75), (1010, 0.5), (620, 0.25), (800, 0.04), (800, -0.15)], 16, 124, 2.4)
    yield "bends", band(420, [wave(420, 0.9, 0.04, 0.7, 4.0), wave(420, 0.66, 0.05, 1.6, 1.0), wave(420, 0.34, 0.05, 0.9, 3.0)],
                        [(800, 1.2), (800, 0.95), (1090, 0.83), (1080, 0.69), (560, 0.57), (520, 0.43), (1060, 0.31), (1080, 0.17), (800, 0.05), (800, -0.15)], 46, 62, 0.6)
    yield "summit", band(560, [peak(560, 0.34, 0.6, 800, 330), peak(560, 0.24, 0.34, 420, 300), peak(560, 0.17, 0.22, 1230, 380)],
                         [(815, 0.93), (790, 0.82), (850, 0.69), (740, 0.53), (900, 0.37), (690, 0.2), (800, 0.04), (800, -0.15)], 6, 190, 5.0)


if __name__ == "__main__":
    for name, texts in bands():
        for layer, text in zip(("hills", "road"), texts):
            (HERE / f"{layer}-{name}.svg").write_text(text, encoding="utf-8")
            print(f"{layer}-{name}.svg", len(text) // 1024, "kB")
