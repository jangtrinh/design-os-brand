"""Show the closed box from the same artwork file that is printed flat. Nothing is redrawn."""
from math import asin, cos, pi, radians, sin

TURN, TILT = 32, 22
SHADE = {"front": 0, "back": 0, "left": 0.1, "right": 0.1, "top": 0.04}
VIEWS = {"front": ("front", "right"), "back": ("back", "left")}


def _corners(box, size, name):
    """Three corners of a panel, flat and in space: (across, away, up) in millimetres."""
    wide, deep, high = size["width"], size["depth"], size["height"]
    left, top, right, bottom = box.panels[name if name != "top" else "lid"].bounds
    flat = [(left, top), (right, top), (left, bottom)]
    space = {"front": [(0, 0, high), (wide, 0, high), (0, 0, 0)], "right": [(wide, 0, high), (wide, deep, high), (wide, 0, 0)],
             "back": [(wide, deep, high), (0, deep, high), (wide, deep, 0)], "left": [(0, deep, high), (0, 0, high), (0, deep, 0)],
             "top": [(0, deep, high), (wide, deep, high), (0, 0, high)]}[name]
    return flat, space


def _seen(point, size, view):
    across, away, up = point[0] - size["width"] / 2, point[1] - size["depth"] / 2, point[2]
    if view == "back":
        across, away = -across, -away
    turn, tilt = radians(TURN), radians(TILT)
    x, depth = across * cos(turn) + away * sin(turn), -across * sin(turn) + away * cos(turn)
    return x, -(up * cos(tilt) + depth * sin(tilt))


def _matrix(flat, seen):
    (x0, y0), (x1, _), (_, y2) = flat
    (u0, v0), (u1, v1), (u2, v2) = seen
    a, b = (u1 - u0) / (x1 - x0), (v1 - v0) / (x1 - x0)
    c, d = (u2 - u0) / (y2 - y0), (v2 - v0) / (y2 - y0)
    return a, b, c, d, u0 - a * x0 - c * y0, v0 - b * x0 - d * y0


def view(box, size, side, art="art", prefix="face"):
    """SVG for one view, drawn by reusing the element whose id is `art`. Returns (svg, bounds)."""
    parts, points = [], []
    for name in (*VIEWS[side], "top"):
        if name == "top" and "lid" not in box.panels:
            edge = [_seen(p, size, side) for p in ((0, 0, size["height"]), (size["width"], 0, size["height"]),
                                                   (size["width"], size["depth"], size["height"]), (0, size["depth"], size["height"]))]
            parts.append(f'<polygon points="{_points(edge)}" fill="#ffffff"/>')
        else:
            flat, space = _corners(box, size, name)
            seen = [_seen(p, size, side) for p in space]
            edge = [seen[0], seen[1], (seen[1][0] + seen[2][0] - seen[0][0], seen[1][1] + seen[2][1] - seen[0][1]), seen[2]]
            place = " ".join(f"{v:.6f}" for v in _matrix(flat, seen))
            ident = f"{prefix}-{side}-{name}"
            parts.append(f'<clipPath id="{ident}"><polygon points="{_points(edge)}"/></clipPath><polygon points="{_points(edge)}" '
                         f'fill="#ffffff"/><g clip-path="url(#{ident})"><use href="#{art}" transform="matrix({place})"/></g>')
        parts.append(f'<polygon points="{_points(edge)}" fill="#000000" fill-opacity="{SHADE[name]}" stroke="#000000" '
                     'stroke-opacity="0.18" stroke-width="0.25" stroke-linejoin="round"/>')
        points += edge
    xs, ys = [p[0] for p in points], [p[1] for p in points]
    return "".join(parts), (min(xs), min(ys), max(xs), max(ys))


def around(box, across, art="art", prefix="face", strips=60):
    """The front of a flat label on a round pack, drawn as narrow upright strips of the same artwork."""
    left, top, right, bottom = box.panels["front"].bounds
    middle, half, high = (left + right) / 2, across / 2, bottom - top
    parts, reach = [], min((right - left) / 2, half * pi / 2)
    for n in range(strips):
        a, b = (-reach + 2 * reach * k / strips for k in (n, n + 1))
        u, v = half * sin(a / half), half * sin(b / half)
        squeeze, ident = (v - u) / (b - a), f"{prefix}-strip-{n}"
        # each strip runs a little under the next one and is flattened first, so no light line shows between them
        parts.append(f'<clipPath id="{ident}"><rect x="{u:.3f}" y="0" width="{min(v + 0.4, half * sin(reach / half)) - u:.3f}" height="{high:.3f}"/>'
                     f'</clipPath><g clip-path="url(#{ident})" opacity="0.999"><use href="#{art}" transform="matrix({squeeze:.6f} 0 0 1 '
                     f'{u - (middle + a) * squeeze:.4f} {-top:.4f})"/></g>')
    edge = half * sin(reach / half)
    stops = "".join(f'<stop offset="{k / 12:.3f}" stop-color="#000000" stop-opacity="{0.34 * (1 - cos(asin(max(-1, min(1, x / half))))):.3f}"/>'
                    for k, x in ((k, -edge + 2 * edge * k / 12) for k in range(13)))
    parts.append(f'<linearGradient id="{prefix}-round">{stops}</linearGradient><rect x="{-edge:.3f}" y="0" width="{2 * edge:.3f}" '
                 f'height="{high:.3f}" fill="url(#{prefix}-round)"/>')
    return "".join(parts), (-edge, 0, edge, high)


def _points(edge):
    return " ".join(f"{x:.3f},{y:.3f}" for x, y in edge)
