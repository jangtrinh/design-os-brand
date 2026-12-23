"""Draw the mark and the wrap-around scene of the example brand. Run from the repository root with the package importable."""
from math import pi, sin
from pathlib import Path

from design_os_brand import typeface

HERE = Path(__file__).parents[1]
CAP, PINE, LEAF, BUD, PAPER = "#e84238", "#235142", "#54a44c", "#b6cf4b", "#ffffff"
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


def mark():
    """A Vietnamese kilometre stone. The road up the pass is cut out of its body; the letters are as tall as the body."""
    from shapely.geometry import box
    from design_os_brand import compose, svg
    wide, cap, gap, low = 36, 25, 2.8, 60
    cut = road(low, cap + gap, lambda t: 15.5 + 2.5 * t, 8.2, 16, 3.2, 1.2, 0)
    area = svg.read_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 40 60"><path d="{cut}" fill="#000000"/></svg>').shapes[0].area
    body = compose.path_of(box(0, cap + gap, wide, low).difference(area))
    font = HERE / "fonts/NationalPark-Bold.ttf"
    tall = -typeface.outline(font, "L", 1).bounds[1]
    size = (low - cap - gap) / tall
    first, rest = (typeface.outline(font, part, size, 0.3) for part in ("Lư", "ng Đèo"))
    left = wide + 9 - first.bounds[0]
    after = left + first.width + 1.7  # opens the narrow gap between the horn of ư and the n
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {after + rest.bounds[2]:.2f} {low + rest.bounds[3]:.2f}">'
            f'<path d="M0 {wide / 2}A{wide / 2} {wide / 2} 0 0 1 {wide} {wide / 2}V{cap}H0Z" fill="{CAP}"/><path d="{body}" fill="{PINE}"/>'
            f'<path d="{first.d}" transform="translate({left:.3f} {low})" fill="{PINE}"/>'
            f'<path d="{rest.d}" transform="translate({after:.3f} {low})" fill="{PINE}"/></svg>\n')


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
