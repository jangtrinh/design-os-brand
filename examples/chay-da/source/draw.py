"""Draw the mark and the crushed-chilli pattern of the second example. Run from the repository root with the package importable."""
from math import atan2, cos, hypot, pi, sin
from pathlib import Path
from random import Random

from shapely.affinity import translate
from shapely.geometry import LineString, Polygon, box
from shapely.ops import unary_union

from design_os_brand import typeface

HERE = Path(__file__).parents[1]
CHILLI, STONE = "#d8301f", "#2b2523"
WIDE, HIGH, BLEED = 154, 54, 2


def pestle(foot, lean, long, fat, thin):
    """A stone pestle: a round foot that strikes, a slimmer round grip. `lean` is where the grip points, in degrees from up."""
    turn = lean * pi / 180
    top = (foot[0] + long * sin(turn), foot[1] - long * cos(turn))
    slope = atan2(top[1] - foot[1], top[0] - foot[0])
    open_by = pi / 2 - atan2(fat - thin, hypot(top[0] - foot[0], top[1] - foot[1]))
    ends = [(c[0] + r * cos(slope + s * open_by), c[1] + r * sin(slope + s * open_by)) for c, r, s in
            ((foot, fat, 1), (top, thin, 1), (top, thin, -1), (foot, fat, -1))]
    a, b, c, d = (f"{x:.3f} {y:.3f}" for x, y in ends)
    return f"M{a}L{b}A{thin} {thin} 0 0 0 {c}L{d}A{fat} {fat} 0 1 0 {a}Z"


def mark():
    """The two tone marks of the name are pestles, coming down from both sides. The letters stay as the font draws them."""
    font, size = HERE / "fonts/Boldonse-Regular.ttf", 60
    parts, at, bowls = [], 0, []
    for piece in ("ch", "a", "y", " ", "đ", "a"):
        line = typeface.outline(font, piece, size, 1.2)
        if piece == "a":
            bowls.append((at + (line.bounds[0] + line.bounds[2]) / 2, line.bounds[1]))
        if line.d:
            parts.append(f'<path d="{line.d}" transform="translate({at:.3f} 0)" fill="{STONE}"/>')
        at += line.width * (0.8 if piece == " " else 1)
    for (x, top), lean, shift in zip(bowls, (-32, 32), (3.2, -3.2)):
        parts.append(f'<path d="{pestle((x + shift, top - 11.5), lean, 27, 7.6, 4.4)}" fill="{CHILLI}"/>')
    low = max(typeface.outline(font, "y", size).bounds[3], 0)
    left = typeface.outline(font, "c", size).bounds[0]
    up = bowls[0][1] - 11.5 - 27 * cos(32 * pi / 180) - 4.4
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
