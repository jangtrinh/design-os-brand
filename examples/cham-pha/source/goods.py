"""The shirt that is stained before the first bite, and the market bag that is its own shopping list. Millimetres, y runs down.

    python source/goods.py [FOLDER]        writes goods/ in the brand folder, or the folder named

Every tone mark is a flake of chilli, as in the name. On the bag the last words are a joke of the language: "chấm hết" is a full stop, and also "dip it all".
"""
import sys
from math import cos, pi, sin
from pathlib import Path
from random import Random
from unicodedata import normalize

from shapely import affinity
from shapely.geometry import Polygon, box
from shapely.ops import unary_union
from shapely.prepared import prep

from draw import RISING, flake
from sheet import BRAND, ink_of, letters, svg

RED, INK = ink_of("chilli"), ink_of("stone")
TONES = {"\u0301": "rising", "\u0300": "falling", "\u0309": "hook", "\u0303": "wave", "\u0323": "dot"}
WAVE = ((-19, 5), (-14, -5), (-2, -7), (6, -1.5), (17, -8), (19.5, -2), (12, 6.5), (2, 5.5), (-9, 1.5))
HOOK = ((-9, -9), (4, -11.5), (11, -4), (6, 4), (-1, 10), (-5, 6), (1, -2), (-6, -3))
DOT = ((-8, 1), (-4, -7), (5, -7.5), (9, 0), (3, 7.5), (-5, 6.5))


def tone(name, middle, foot, size):
    """One flake as a tone mark. It stands on `foot`; the dot hangs from it."""
    shape = {"rising": RISING, "falling": [(-x, y) for x, y in RISING], "hook": HOOK, "wave": WAVE, "dot": DOT}[name]
    piece = affinity.scale(Polygon(shape), size / 74, size / 74, origin=(0, 0))
    down = foot - piece.bounds[1] if name == "dot" else foot - piece.bounds[3]
    return affinity.translate(piece, middle, down)


def words(text, size, x, y):
    """(letters, flakes): the words in the bold face without their tone marks, and a flake where each mark belongs."""
    plain, marks, at = "", [], x
    for one in normalize("NFC", text):
        apart = normalize("NFD", one)
        found = next((sign for sign in apart if sign in TONES), None)
        base = normalize("NFC", apart.replace(found, "")) if found else one
        if found:
            marks.append((TONES[found], plain, base))
        plain += base
    line, flakes = letters(plain, size), []
    for name, before, base in marks:
        left = letters(before + base, size).bounds[2] - (letters(base, size).bounds[2] - letters(base, size).bounds[0])
        own = letters(base, size).bounds
        beside = name == "hook" and base in "ÂÊÔâêô"                       # a hook stands beside the hat, not on top of it
        middle = x + left + (own[2] - own[0]) / 2 + 0.25 * size * beside
        flakes.append(tone(name, middle, y + (0.06 * size if name == "dot" else own[1] + (0.14 if beside else -0.045) * size), size))
    return affinity.translate(line, x, y), unary_union(flakes)


def shirt():
    """Stains that were planned: one meal, four drops. The big flakes lie where a drop landed, the small ones flew off, and the words own up to it."""
    wide, high, rng, done, size = 250.0, 330.0, Random(4), [], 21
    lines = [words("Mấy vết này", size, 0, high - 34), words("in sẵn.", size, 0, high - 8)]
    said, flakes = unary_union([one for one, _ in lines]), [one for _, one in lines]
    calm = prep(box(-5, high - 66, 140, high + 5))
    for x, y, reach, count in ((150, 128, 34, 130), (196, 40, 15, 34), (62, 206, 17, 40), (206, 258, 21, 56)):
        for n in range(count):
            away = abs(rng.gauss(0, 1)) * (0.25 + n / count)              # the first ones lie near the middle
            turn = rng.random() * 2 * pi
            piece = flake(rng, x + reach * away * cos(turn), y + reach * away * sin(turn) * 1.25, max(2.2, 10.5 * (reach / 34) ** 0.4 * (1 - n / count) ** 1.6))
            inside = 1 < piece.bounds[0] and piece.bounds[2] < wide - 1 and 1 < piece.bounds[1] and piece.bounds[3] < high - 1
            if inside and not calm.intersects(piece) and not any(piece.distance(other) < 1.2 for other in done):
                done.append(piece)
    return svg(wide, high, [(said, INK), (unary_union([*done, *flakes]), RED)])


def bag():
    """Five fruits to buy, one flake each. Then the full stop."""
    wide, high, size, step = 150.0, 380.0, 50, 67
    text = [words(one, size, 0, 54 + step * n) for n, one in enumerate(("Xoài", "Ổi", "Cóc", "Mận", "Khóm"))]
    last = words("Chấm hết", 30, 0, high - 6)
    end = last[0].bounds[2]
    stop = affinity.translate(affinity.scale(Polygon(DOT), 0.42, 0.42, origin=(0, 0)), end + 7, high - 9)
    return svg(wide, high, [(unary_union([one for one, _ in (*text, last)]), INK), (unary_union([*(one for _, one in (*text, last)), stop]), RED)])


def main(folder):
    folder.mkdir(parents=True, exist_ok=True)
    for name, drawn in (("shirt", shirt()), ("bag", bag())):
        (folder / f"{name}.svg").write_text(drawn, encoding="utf-8")


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else BRAND / "goods")
