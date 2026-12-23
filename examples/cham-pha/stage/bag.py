"""A filled film bag lying on its back: printed front with clear windows over dry salt, open at the tear, the red corner still hanging."""
import json
import sys
from math import cos, pi, radians, sin
from pathlib import Path

from mathutils import Vector, noise

sys.path.insert(0, str(Path(__file__).parent))
import parts  # noqa: E402


def make(item, plan):
    g = json.loads((Path(plan["brand"]) / item["geometry"]).read_text(encoding="utf-8"))
    art = plan["art"][item["label"]]
    rest, outline, ends, seal = g["rest"], g["outline"], g["ends"], g["seal"]
    thick = item["thick"]
    n = Vector(g["n"])
    a, b = Vector(ends[0]), Vector(ends[1])
    mouth = lambda p: abs((Vector(p) - a).dot(n)) < 0.3
    sealed = [(Vector(p), Vector(q)) for p, q in zip(rest, rest[1:] + rest[:1]) if not (mouth(p) and mouth(q))]

    brow = max(p[1] for ring in [*g["windows"], *g["red"]] for p in ring)          # above this the name stands: the film lies nearly flat there

    def pillow(x, y):
        """how high the front film stands: nothing in the welded edges, full in the middle, a lens-shaped opening at the tear"""
        p = Vector((x, y, 0))
        far = 1e9
        for u, v in sealed:
            u, v = Vector((*u, 0)), Vector((*v, 0))
            _, t = parts.intersect_point_line(p, u, v)
            far = min(far, (p - u.lerp(v, max(0.0, min(1.0, t)))).length)
        k = min(1.0, max(0.0, far - seal * 0.6) / (seal * 2.0))
        head = min(1.0, max(0.0, (brow - seal * item.get("low", 0) - y) / (seal * 3.6)))
        head = 0.1 + 0.9 * head * head * (3 - 2 * head)          # it rises slowly from the head seal; "low": later still, for a low camera
        high = 0.25 + thick * (1 - (1 - k) ** 2) ** 0.8 * head
        # film over loose salt is never smooth: soft lumps and slack creases
        lumps = noise.noise(Vector((x / 9, y / 9, 0.3))) * 0.8 + noise.noise(Vector(((x + y) / 4.5, (x - y) / 17, 1.7))) * 0.7 * (1 - k)
        return max(0.6, high + lumps * k * head)

    cx = sum(p[0] for p in rest) / len(rest)
    cy = sum(p[1] for p in rest) / len(rest)

    def world(x, y, z):          # the studio then places the item by its "at" and "turn"
        return x - cx, y - cy, z

    face = parts.printed(studio, f"{item['label']} film", art, rough=0.2, coat=0.6, back="#f1efea", grain=0.04)  # noqa: F821
    plain = studio.material(f"{item['label']} inside", colour="#f4f2ee", rough=0.4, grain=0.2, grain_mm=4)  # noqa: F821
    window = parts.clear(f"{item['label']} window", sheen=2.8, rough=0.07, wrinkle=0.6, wrinkle_mm=16, haze=0.012)
    uv = parts.sheet_uv(art, *g["front"])

    def sheet(name, ring, holes, mat, lift, printed=True, step=1.4):
        flat, faces = parts.triangles(ring, holes, step)
        points = [world(x, y, lift(x, y)) for x, y in flat]
        return parts.thing(name, points, faces, [mat], uvs=[uv(x, y) for x, y in flat] if printed else None, smooth=True)

    sheet("bag back", rest, (), plain, lambda x, y: 0.05, printed=False, step=0)
    sheet("bag front", rest, g["windows"], face, pillow)
    for i, ring in enumerate(g["windows"]):
        sheet(f"bag window {i}", ring, (), window, pillow, printed=False)

    salt = parts.Salt(studio, g["share"], seed=item.get("seed", 3))  # noqa: F821
    for ring in g["windows"]:          # salt is made only where it shows, and always under the film
        salt.fill(ring, 0, 8.0, lambda x, y, z: world(x, y, max(0.2, (pillow(x, y) - 1.1) * min(z, 8) / 7)), per_mm2=1.0, walls_seen=False)

    # the torn corner, red on both sides, holding by the last few millimetres of the score
    swing, hang = radians(g["swing"]), g["hang"]

    def torn(x, y):
        u, v = x - b.x, y - b.y
        return b.x + u * cos(swing) - v * sin(swing) - n.x * hang, b.y + u * sin(swing) + v * cos(swing) - n.y * hang

    # salt that has run out of the mouth: a fan on the table, thick at the start, thin further out, never under or through film
    if item.get("spill", True):
        films = [rest, [torn(x, y) for x, y in g["corner"]]]
        heading = ((a - b).normalized() * 0.75 + n * 0.65).normalized()
        start = a.lerp(b, 0.06)
        across, reach, left = Vector((-heading.y, heading.x)), seal * 1.5 + 17, int(seal * 14) + 90
        for _ in range(left * 40):
            far = reach * salt.rng.random() ** 1.9
            p = start + heading * far + across * salt.rng.gauss(0, 1.2 + far * 0.24)
            if any(parts.inside(p, f) or parts.edge_gap(p, f) < 2.7 for f in films):
                continue
            x, y, _ = world(p.x, p.y, 0)
            salt.grain((x, y, 0.45), tilt=0.15)
            left -= 1
            if not left:
                break

    red = studio.material(f"{item['label']} red film", image=art["file"], rough=0.28, coat=0.35, grain=0.06)  # noqa: F821
    flat, faces = parts.triangles(g["corner"], (), 2.0)
    along = Vector((-n.y, n.x))
    rise = lambda x, y: 0.5 + max(0.0, ((Vector((x, y)) - b).dot(n))) * 0.16
    parts.thicken(parts.thing("torn corner", [world(*torn(x, y), rise(x, y)) for x, y in flat], faces, [red],
                              uvs=[uv(x, y) for x, y in flat], smooth=True), 0.25)
