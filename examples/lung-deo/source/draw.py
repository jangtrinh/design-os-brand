"""Draw the mark and the wrap-around scene of the example brand. Run from the repository root with the package importable."""
from math import pi, sin
from pathlib import Path

from design_os_brand import typeface

HERE = Path(__file__).parents[1]
PINE, LEAF, BUD, PAPER = "#235142", "#54a44c", "#b6cf4b", "#ffffff"
WIDTH = 252.9


def smooth(points, closed=False):
    """A cubic path through the points."""
    out = [f"M{points[0][0]:.3f} {points[0][1]:.3f}"]
    for i in range(len(points) - 1):
        before, a, b, after = points[max(i - 1, 0)], points[i], points[i + 1], points[min(i + 2, len(points) - 1)]
        out.append(f"C{a[0] + (b[0] - before[0]) / 6:.3f} {a[1] + (b[1] - before[1]) / 6:.3f} "
                   f"{b[0] - (after[0] - a[0]) / 6:.3f} {b[1] - (after[1] - a[1]) / 6:.3f} {b[0]:.3f} {b[1]:.3f}")
    return "".join(out) + ("Z" if closed else "")


def road(bottom, top, middle, swing, wide, narrow, turns, start):
    """A road seen from a low camera: it narrows, swings less and bends faster as it climbs. One closed outline."""
    left, right = [], []
    for step in range(61):
        t = step / 60
        y = bottom + (top - bottom) * t
        half = (narrow + (wide - narrow) * (1 - t) ** 1.7) / 2
        x = middle(t) + swing * (1 - t) ** 0.9 * sin(start + 2 * pi * turns * t ** 1.15)
        left.append((x - half, y))
        right.append((x + half, y))
    return smooth(left) + "L" + smooth(right[::-1])[1:] + "Z"


def curve(points, steps=24):
    """Points along a smooth curve through the given points."""
    around, out = [points[0], *points, points[-1]], []
    for a, b, c, d in zip(around, around[1:], around[2:], around[3:]):
        for k in range(steps):
            t = k / steps
            out.append(tuple(0.5 * (2 * q + (r - p) * t + (2 * p - 5 * q + 4 * r - s) * t ** 2 + (3 * q - p - 3 * r + s) * t ** 3)
                             for p, q, r, s in zip(a, b, c, d)))
    return [*out, points[-1]]


def mark():
    """The name walks up a slope. The road up the pass is cut out of the slope: it turns back twice and narrows as it climbs."""
    from shapely.affinity import translate
    from shapely.geometry import LineString, Polygon
    from shapely.ops import unary_union
    from design_os_brand import compose, svg

    def area(d):
        return svg.read_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 9 9"><path d="{d}" fill="#000000"/></svg>').shapes[0].area

    font, climb, letters, at = HERE / "fonts/NationalPark-Bold.ttf", 0.13, [], 0
    for letter in "Lưng Đèo":
        line = typeface.outline(font, letter, 40)
        if line.d:
            shape = area(line.d)
            if letter == "è":  # the font's grave is short and steep; a long flat one cannot be read as an acute
                body = max(shape.geoms, key=lambda part: part.area)
                left, top, right, _ = body.bounds
                middle = (left + right) / 2
                shape = unary_union([body, LineString([(middle - 7.2, top - 8.6), (middle + 2.6, top - 4.2)]).buffer(1.9)])
            letters.append(translate(shape, at, -climb * (at + line.width / 2)))
        at += line.width + (1.7 if letter == "ư" else 0.5)  # the horn of ư needs air before the n
    word = unary_union(letters)
    left, high, right, _ = word.bounds
    foot = 14.5
    slope = Polygon([(left, 6.5 - climb * left), (right, 6.5 - climb * right), (right, foot), (left, foot)])
    way = curve([(right - x, y) for x, y in ((64, foot + 3), (50, 8.6), (22, 5.2), (10.5, 2.6), (13.5, -0.6), (30, -1.2), (37, -3.4),
                                             (32.5, -5.6), (16, -7.2), (6, -9))])
    road_up = unary_union([LineString(pair).buffer((5.2 - 3.5 * n / len(way)) / 2) for n, pair in enumerate(zip(way, way[1:]))])
    cut = slope.difference(word.buffer(2.6)).difference(road_up)
    slope = unary_union([part for part in getattr(cut, "geoms", [cut]) if part.area > 4])
    paths = "".join(f'<path d="{compose.path_of(translate(shape, -left, -high))}" fill="{ink}"/>' for shape, ink in ((word, PINE), (slope, LEAF)))
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {right - left:.2f} {foot - high:.2f}">{paths}</svg>\n'


def ridge(base, waves):
    """A hill line that ends at the height it starts from, so the box corner has no step."""
    return lambda x: base - sum(a * sin(2 * pi * n * x / WIDTH + turn) for a, n, turn in waves)


def band(top, thick=None, low=130):
    xs = [WIDTH * i / 120 for i in range(121)]
    upper = [(x, top(x)) for x in xs]
    lower = [(x, top(x) + thick) for x in xs] if thick else [(0, low), (WIDTH, low)]
    if thick:
        return smooth(upper) + "L" + smooth(lower[::-1])[1:] + "Z"
    return smooth(upper) + f"V{low}H0Z"


def scene():
    far = ridge(91, [(4.5, 2, 0.4), (1.6, 5, 1.2)])
    middle = ridge(100, [(4.2, 3, 2.6), (1.2, 7, 0.3)])
    near = ridge(110.5, [(3.8, 2, 3.9), (1.4, 5, 2.2)])
    parts = [(band(far), BUD), (band(middle), LEAF)]
    parts += [(band(lambda x, k=k: middle(x) + 2.6 * k, 0.75), BUD) for k in range(1, 5)]
    parts += [(band(near), PINE)]
    parts += [(band(lambda x, k=k: near(x) + 2.9 * k, 0.8), LEAF) for k in range(1, 5)]
    parts += [(road(134, far(88) - 0.2, lambda t: 96 - 8 * t, 27, 44, 1.6, 1.6, 0.2), PAPER)]
    body = "".join(f'<path d="{d}" fill="{fill}"/>' for d, fill in parts)
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} 134">{body}</svg>\n'


if __name__ == "__main__":
    (HERE / "mark/master.svg").write_text(mark(), encoding="utf-8")
    (HERE / "box/scene.svg").write_text(scene(), encoding="utf-8")
