"""The bowl's red lid as one welded skin, the same piece on the bowl and as the dish. Millimetres."""
from math import cos, pi, sin

from mathutils import Vector

from parts import thing


def around(ring, steps):
    """how far an outline lies from the middle, along `steps` rays"""
    out = []
    for k in range(steps):
        d = Vector((cos(2 * pi * k / steps), sin(2 * pi * k / steps)))
        far = 0.0
        for a, b in zip(ring, ring[1:] + ring[:1]):
            u, v = Vector(a), Vector(b) - Vector(a)
            under = d.x * v.y - d.y * v.x
            if abs(under) < 1e-12:
                continue
            r, t = (u.x * v.y - u.y * v.x) / under, (u.x * d.y - u.y * d.x) / under
            if r > 0 and -1e-9 <= t <= 1 + 1e-9:
                far = max(far, r)
        out.append(far)
    return out


def piece(g, mat, steps=720):
    """the bowl's lid as one skin, standing on its well with the middle at 0, 0: plate, well, rounded edges, a foot ring under it"""
    plate, neck, foot = (around(r, steps) for r in (g["plate"], *g["well"]))
    mouth, floor = (around(r, steps) for r in g["dish"])
    top, down, low = g["down"] + g["thick"], g["down"], g["floor"]
    rings = []

    def ring(outline, by, z):
        """`by` mm inside the outline, or outside it when negative"""
        k = 1 - by / min(outline)
        rings.append([(r * k * cos(2 * pi * i / steps), r * k * sin(2 * pi * i / steps), z) for i, r in enumerate(outline)])

    def bend(outline, r, z, start, end, by=0.0):
        """a quarter round of radius r; angles in quarters, 0 points out, 1 points up"""
        for n in range(7):
            a = (start + (end - start) * n / 6) * pi / 2
            ring(outline, by + r - r * cos(a), z + r * sin(a))
    ring(foot, 9, 1.0)
    ring(foot, 5, 1.0)
    ring(foot, 4, 0.05)
    ring(foot, 1.6, 0.03)
    bend(foot, 1.2, 1.23, -1, 0)
    ring(neck, 0.1, down - 1.8)
    for n in range(1, 5):          # the inner corner under the plate is filled with glaze
        a = n / 4 * pi / 2
        ring(neck, -1.6 * (1 - cos(a)), down - 1.6 + 1.6 * sin(a))
    ring(neck, -2.4, down)
    ring(plate, 2.2, down)
    bend(plate, 1.5, down + 1.5, -1, 0)
    bend(plate, 1.7, top - 1.7, 0, 1)
    ring(plate, 2.6, top)
    ring(mouth, -2.6, top)
    for n in range(7):
        a = n / 6 * pi / 2
        ring(mouth, -1.7 * (1 - sin(a)), top - 1.7 * (1 - cos(a)))
    ring(mouth, 0.05, top - 2.4)
    ring(floor, -0.1, low + 3.2)
    for n in range(7):
        a = n / 6 * pi / 2
        ring(floor, 2.8 * (1 - cos(a)), low + 2.8 * (1 - sin(a)))
    ring(floor, 4, low)
    count, points = len(rings), [p for r in rings for p in r]
    faces = [(k * steps + i, k * steps + (i + 1) % steps, (k + 1) * steps + (i + 1) % steps, (k + 1) * steps + i) for k in range(count - 1) for i in range(steps)]
    faces += [tuple(range(steps))[::-1], tuple(range((count - 1) * steps, count * steps))]
    return thing("lid", points, faces, [mat], smooth=True)
