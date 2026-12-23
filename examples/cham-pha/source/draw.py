"""Draw the mark and the crushed-chilli pattern of the second example. Run from the repository root with the package importable."""
from math import cos, pi, sin
from pathlib import Path
from random import Random

from shapely.affinity import translate
from shapely.geometry import LineString, Polygon, box
from shapely.ops import unary_union

from design_os_brand import typeface

HERE = Path(__file__).parents[1]
CHILLI, STONE = "#d8301f", "#2b2523"
WIDE, HIGH, BLEED = 154, 54, 2


def chip(middle, points):
    """One broken flake of chilli, laid as a tone mark."""
    return "M" + "L".join(f"{middle[0] + x:.3f} {middle[1] + y:.3f}" for x, y in points) + "Z"


HAT = ((-20.5, 6.5), (-18, -0.5), (-3, -11.5), (2.6, -11), (18.5, -1), (21, 5.5), (13, 6), (0.4, -3.4), (-11, 5.6))
RISING = ((17.5, -10), (9, -11.2), (-14.5, 2), (-13.2, 8.2), (2.5, 5.6))


def mark():
    """The tone marks of the name are broken flakes of chilli, the same flakes that lie at the foot of the label."""
    from design_os_brand import compose, svg
    font, size = HERE / "fonts/Boldonse-Regular.ttf", 60
    parts, at, bowls = [], 0, []
    for piece in ("c", "h", "a", "m", " ", "p", "h", "a"):
        line = typeface.outline(font, piece, size, 1.2)
        if piece == "a":
            bowls.append((at + (line.bounds[0] + line.bounds[2]) / 2, line.bounds[1]))
        path = line.d
        if piece == "c":  # the font's c is almost closed and reads as an o when small, so its mouth is cut wider
            shape = svg.read_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 9 9"><path d="{path}" fill="#000000"/></svg>').shapes[0].area
            left, top, right, low = shape.bounds
            middle, half = (top + low) / 2, (low - top) * 0.15
            mouth = Polygon([((left + right) / 2, middle - half * 0.8), (right + 1, middle - half * 1.25), (right + 1, middle + half * 1.25),
                             ((left + right) / 2, middle + half * 0.8)])
            path = compose.path_of(shape.difference(mouth))
        if path:
            parts.append(f'<path d="{path}" transform="translate({at:.3f} 0)" fill="{STONE}"/>')
        at += line.width * (0.8 if piece == " " else 1)
    (x, top), (last, _) = bowls
    flakes = [((x - 3, top - 11.5), HAT), ((x + 36, top - 21), RISING), ((last, top - 14), RISING)]
    parts += [f'<path d="{chip(middle, shape)}" fill="{CHILLI}"/>' for middle, shape in flakes]
    low = max(typeface.outline(font, "p", size).bounds[3], 0)
    left = typeface.outline(font, "c", size).bounds[0]
    up = min(middle[1] + y for middle, shape in flakes for _, y in shape)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{left:.2f} {up:.2f} {at - left - 1.2:.2f} {low - up:.2f}">{"".join(parts)}</svg>\n')


def flake(rng, x, y, size):
    corners = rng.choice((4, 5, 5, 6))
    start, flat = rng.random() * 2 * pi, 0.55 + 0.45 * rng.random()
    turn = rng.random() * pi
    points = []
    for n in range(corners):
        angle = start + 2 * pi * (n + 0.5 * rng.random()) / corners
        r = size * (0.75 + 0.25 * rng.random())
        a, b = r * cos(angle), r * flat * sin(angle)
        points.append((x + a * cos(turn) - b * sin(turn), y + a * sin(turn) + b * cos(turn)))
    return Polygon(points).convex_hull


def crushed(keep, seed=7, gap=0.55):
    """Chilli flakes and a few stone-dark seeds: packed at the foot of the label, thinning out as they rise."""
    rng, done, out = Random(seed), [], {CHILLI: [], STONE: []}
    cuts = ((LineString([(0, HIGH - BLEED), (WIDE, HIGH - BLEED)]), 0, 1), (LineString([(BLEED, 0), (BLEED, HIGH)]), -1, 0),
            (LineString([(WIDE - BLEED, 0), (WIDE - BLEED, HIGH)]), 1, 0))
    for size, tries in ((2.6, 500), (1.7, 2200), (1.05, 5200), (0.7, 7000)):
        for _ in range(tries):
            x, y = rng.random() * WIDE, HIGH - 22 * rng.random() ** 1.9
            if rng.random() < ((HIGH - y) / 22) ** 0.8 * (0.35 + size / 3.2):
                continue
            piece = flake(rng, x, y, size)
            for line, right, down in cuts:
                if piece.intersects(line):  # a flake on a cut line runs straight on to the end of the bleed
                    piece = unary_union([piece, translate(piece.intersection(line), right * 2.4, down * 2.4)]).convex_hull
            near = piece.buffer(gap)
            if near.intersects(keep) or any(near.intersects(p) for p in done if abs(p.bounds[0] - x) < 8):
                continue
            done.append(piece)
            out[STONE if size < 1.2 and rng.random() < 0.16 else CHILLI].append(piece)
    paths = "".join('<path d="' + "".join("M" + "L".join(f"{x:.2f} {y:.2f}" for x, y in list(p.exterior.coords)[:-1]) + "Z" for p in shapes)
                    + f'" fill="{ink}"/>' for ink, shapes in out.items())
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDE} {HIGH}">{paths}</svg>\n'


if __name__ == "__main__":
    (HERE / "mark/master.svg").write_text(mark(), encoding="utf-8")
    # the places the words need, in the pattern's own millimetres: two text columns and the middle
    keep = unary_union([box(0, 0, 50, 40.5), box(104, 0, 154, 40.5), box(50, 0, 104, 42.5)])
    (HERE / "label/crushed.svg").write_text(crushed(keep), encoding="utf-8")
