"""The chilli that carries the page from one chapter to the next: flakes as the crushed pattern cuts them, falling like chips from a pestle.

    python page/flakes.py        writes chips-N.svg and grit-N.svg beside this file, and heap.svg

Each band starts where the one before ended, so the fall reads as one. The flakes get thicker on the way down and come to rest in a heap at the end.
"""
import sys
from math import pi, sin
from pathlib import Path
from random import Random

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "source"), str(HERE.parents[2] / "src")]

from draw import CHILLI, STONE, flake  # noqa: E402

WIDE = 1600
BANDS = [(300, 990, 1090), (300, 1090, 520), (300, 520, 880)]          # height, x where the fall comes in, x where it leaves


def drawing(high, shapes):
    paths = "".join('<path d="M' + "L".join(f"{x:.1f} {y:.1f}" for x, y in shape.exterior.coords[:-1]) + f'Z" fill="{ink}"/>' for shape, ink in shapes)
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDE} {high}" preserveAspectRatio="xMidYMid slice">{paths}</svg>\n'


def placed(rng, taken, x, y, size):
    piece = flake(rng, x, y, size)
    if any(piece.buffer(5).intersects(other) for other in taken):
        return None
    taken.append(piece)
    return piece


def band(number, high, top, bottom):
    """Large chips and fine grit, apart, so that the grit comes to rest a moment after the chips."""
    rng, taken, out = Random(number), [], []
    for count, size, spread in ((8, 50, 90), (18, 24, 160), (130, 8, 230)):
        shapes = []
        for n in range(count * 3):
            if len(shapes) >= count:
                break
            t = rng.random()
            x = top + (bottom - top) * (t * t * (3 - 2 * t)) + rng.gauss(0, spread * 0.5) + 40 * sin(3 * pi * t)
            piece = placed(rng, taken, x, 14 + (high - 28) * t, size * (0.6 + 0.6 * rng.random()))
            if piece:
                shapes.append((piece, STONE if size < 10 and rng.random() < 0.14 else CHILLI))
        out.append(shapes)
    return drawing(high, out[0] + out[1]), drawing(high, out[2])


def heap(high=300, middle=800):
    rng, taken, shapes = Random(12), [], []
    for count, size in ((16, 34), (70, 18), (420, 7)):
        for _ in range(count * 6):
            if count <= 0:
                break
            x = middle + rng.gauss(0, 150)
            top = high - 250 * 2.718 ** -(((x - middle) / 210) ** 2)
            piece = placed(rng, taken, x, high - 8 - (high - 8 - top) * rng.random() ** 1.6, size * (0.6 + 0.6 * rng.random()))
            if piece:
                count -= 1
                shapes.append((piece, STONE if size < 10 and rng.random() < 0.14 else CHILLI))
    return drawing(high, shapes)


if __name__ == "__main__":
    for number, one in enumerate(BANDS, 1):
        for name, text in zip(("chips", "grit"), band(number, *one)):
            (HERE / f"{name}-{number}.svg").write_text(text, encoding="utf-8")
    (HERE / "heap.svg").write_text(heap(), encoding="utf-8")
