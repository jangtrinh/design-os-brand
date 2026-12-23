"""The tea itself, close."""
import random
import sys
from math import cos, pi, radians, sin, exp
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector, noise

sys.dont_write_bytecode = True
sys.path[:0] = [str(Path(studio.__file__).parent), str(Path(__file__).parent)]  # noqa: F821  the studio puts itself here before it runs this file
import leaf  # noqa: E402
import objects  # noqa: E402
import ware  # noqa: E402


def at(x, y, z=0.0, turn=0.0):
    return Matrix.Translation((x * leaf.MM, y * leaf.MM, z * leaf.MM)) @ Matrix.Rotation(turn, 4, "Z")


CELL = 0.6                                                    # mm, of the height map the leaves come to rest on
HEAP, HALF, HIGH = (16.0, -6.0), (37.0, 28.0), 18.0           # the heap: its middle, its half widths, its height
MOUTH, WAY = (-6.0, 31.0), radians(-14)                     # the middle of the bag's mouth, and where the bag points
WIDE, DEEP, OPEN, SEALED, GLUE, ROUND = 74.0, 38.0, 160.0, 188, 12, 224.0      # the refill bag, as in source/refill.py
CUP = (58.0, 60.0)


def shapes(mats):
    """Many different pieces of made tea, each turned to lie as flat as it can."""
    rng, out = random.Random(21), {"leaf": [], "bundle": [], "silver": [], "stalk": [], "crumb": []}
    for kind, count in (("leaf", 44), ("bundle", 8), ("silver", 5), ("stalk", 5), ("crumb", 16)):
        for n in range(count):
            m = leaf.Mesh()
            if kind == "stalk":
                leaf.stalk_piece(m, rng, 40 + n)
            elif kind == "crumb":
                leaf.crumb_piece(m, rng, 90 + n)
            else:
                leaf.dry_piece(m, rng, 100 * len(out[kind]) % 97 + 7 * n + len(kind), kind)
            points = np.array([tuple(v) for v in m.v])
            points -= points.mean(0)
            _, axes = np.linalg.eigh(np.cov(points.T))
            axes = axes[:, ::-1]                               # longest first, flattest last
            if np.linalg.det(axes) < 0:
                axes[:, 2] *= -1
            points = points @ axes
            m.v = [Vector(p) for p in points]
            out[kind].append((m.build(f"{kind} {n}", mats), points))
    return out


class Ground:
    """What lies where: the height of the table and of everything already laid on it."""

    def __init__(self, low=(-150.0, -100.0), high=(110.0, 110.0)):
        self.low = np.array(low)
        self.size = ((np.array(high) - self.low) / CELL).astype(int) + 1
        self.h = np.zeros(self.size)

    def cells(self, xy):
        at = ((xy - self.low) / CELL).astype(int)
        return np.clip(at[:, 0], 0, self.size[0] - 1), np.clip(at[:, 1], 0, self.size[1] - 1)

    def lay(self, mesh, points, x, y, yaw, pitch, roll, sink):
        """Let a piece fall straight down until it rests; `sink` is the share of its points that may dip into what is below."""
        turn = (Matrix.Rotation(yaw, 3, "Z") @ Matrix.Rotation(pitch, 3, "Y") @ Matrix.Rotation(roll, 3, "X"))
        moved = points @ np.array(turn).T
        i, j = self.cells(moved[:, :2] + (x, y))
        z = max(-moved[:, 2].min(), np.quantile(self.h[i, j] - moved[:, 2], 1 - sink))
        top = moved[:, 2] + z
        np.maximum.at(self.h, (i, j), top)
        thing = bpy.data.objects.new("tea", mesh)
        bpy.context.collection.objects.link(thing)
        thing.matrix_world = Matrix.Translation(Vector((x, y, z)) * leaf.MM) @ turn.to_4x4()
        return thing


def dome(x, y):
    """How high the spilled tea stands at a place: the heap, and the run of leaves from the mouth of the bag to it."""
    d = ((x - HEAP[0]) / HALF[0]) ** 2 + ((y - HEAP[1]) / HALF[1]) ** 2
    heap = HIGH * max(0.0, 1 - d) ** 0.75
    start = Vector((MOUTH[0] - 40 * cos(WAY), MOUTH[1] - 40 * sin(WAY)))
    line = Vector(HEAP) - start
    t = max(0.0, min(1.0, (Vector((x, y)) - start).dot(line) / line.length_squared))
    off = (Vector((x, y)) - start - line * t).length
    wide = 27 - 6 * t
    run = (8 + 5 * t ** 2) * max(0.0, 1 - (off / wide) ** 2)
    return max(heap, run) * (1 + 0.16 * noise.noise(Vector((x / 9, y / 9, 0.3))))


def heap(mats):
    rng, kinds, ground = random.Random(9), shapes(mats), Ground()
    pick = lambda: rng.choices(("leaf", "bundle", "silver", "stalk", "crumb"), (72, 15, 4, 3, 6))[0]
    laid = 0
    while laid < 500:
        places = []
        while len(places) < 14:
            x, y = rng.uniform(-85, 55), rng.uniform(-40, 80)
            if dome(x, y) > 1.5:
                places.append((x, y))
        x, y = max(places, key=lambda p: dome(*p) - ground.h[ground.cells(np.array([p]))][0] + rng.uniform(0, 3))
        if dome(x, y) - ground.h[ground.cells(np.array([(x, y)]))][0] < 0.5:
            break
        mesh, points = rng.choice(kinds[pick()])
        edge = 1 - min(1.0, dome(x, y) / HIGH)
        tipped = 0.12 + 0.38 * (1 - edge)
        ground.lay(mesh, points, x, y, rng.uniform(0, 2 * pi), rng.gauss(0, tipped), rng.gauss(0, tipped * 2), 0.4)
        laid += 1
    print("NOTE pieces in the heap", laid)
    # loose ones round the foot of the heap, lying on the table
    spread = 0
    while spread < 34:
        a, r = rng.uniform(0, 2 * pi), 1.0 + rng.random() ** 1.8 * 0.75
        x, y = HEAP[0] + HALF[0] * r * cos(a), HEAP[1] + HALF[1] * r * sin(a)
        if x > CUP[0] - 38 and y > 4 or y > 24:
            continue
        mesh, points = rng.choice(kinds[pick()])
        ground.lay(mesh, points, x, y, rng.uniform(0, 2 * pi), 0, rng.gauss(0, 0.15), 0.05)
        spread += 1
    for _ in range(100):                                     # broken bits, thickest at the foot of the heap
        a, r = rng.uniform(0, 2 * pi), 1.02 + rng.random() ** 2.2 * 0.75
        mesh, points = rng.choice(kinds["crumb"])
        ground.lay(mesh, points, HEAP[0] + HALF[0] * r * cos(a) - 4, HEAP[1] + HALF[1] * r * sin(a), rng.uniform(0, 2 * pi), 0, rng.uniform(0, 6), 0.05)


def section(wide, high, round_=0.42):
    """The cut across the bag as a rounded box, walked from the middle of the front (on top): a function from 0..1 to (across, up)."""
    r = min(high, wide) * round_
    a, b = wide / 2 - r, high / 2 - r
    parts = []                                                   # (length, function of 0..1)

    def line(p, q):
        parts.append((Vector((q[0] - p[0], q[1] - p[1])).length, lambda t: (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t)))

    def arc(c, first, last):
        parts.append((r * abs(last - first), lambda t: (c[0] + r * cos(first + (last - first) * t), c[1] + r * sin(first + (last - first) * t))))
    line((0, high / 2), (a, high / 2))
    arc((a, b), pi / 2, 0)
    line((wide / 2, b), (wide / 2, -b))
    arc((a, -b), 0, -pi / 2)
    line((a, -high / 2), (-a, -high / 2))
    arc((-a, -b), -pi / 2, -pi)
    line((-wide / 2, -b), (-wide / 2, b))
    arc((-a, b), pi, pi / 2)
    line((-a, high / 2), (0, high / 2))
    total = sum(p[0] for p in parts)

    def at(share):
        want = (share % 1.0) * total
        for long, fn in parts:
            if want <= long:
                return fn(want / long if long else 0)
            want -= long
        return parts[-1][1](1)
    return at


def bag(item, plan):
    """The refill bag lying on its back, its mouth rolled once and open towards the heap. The print keeps its place on the sheet."""
    sheet = ware.Sheet(item, plan, studio, objects, rough=0.78, coat=0.0, grain=0.45, grain_mm=0.5)  # noqa: F821
    sheet.skin.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = 0.25           # matte paper
    zero, foot = sheet.left + GLUE + DEEP, sheet.top + SEALED
    out = Vector((cos(WAY), sin(WAY), 0))
    side = Vector((out.y, -out.x, 0))
    cuts = {}

    def place(x, s, inset=0.0, calm=False):
        t = max(0.0, min(1.0, (s - (OPEN - 92)) / 92))
        slump = t * t * (3 - 2 * t)
        high, wide = DEEP - 13 * slump, WIDE + 8 * slump
        key = (round(wide, 2), round(high, 2))
        cuts.setdefault(key, section(wide, high, 0.2 + 0.2 * slump))
        across, up = cuts[key]((x - WIDE / 2) / ROUND)
        rx, ry = ROUND / (2 * pi) * cos(2 * pi * x / ROUND), ROUND / (2 * pi) * sin(2 * pi * x / ROUND)
        crumple = 1.3 * noise.noise(Vector((rx / 14, ry / 14, s / 13))) + 0.5 * noise.noise(Vector((rx / 5.5, ry / 5.5, s / 5 + 2)))
        near = max(0.0, min(1.0, (s - (OPEN - 80)) / 70))                                   # creases that run from the mouth
        lines = max(0.0, 1 - abs(noise.noise(Vector((rx / 7.5 + s / 90, ry / 7.5, s / 70 + 5)))) * 4.5) * near
        cross = max(0.0, 1 - abs(noise.noise(Vector((rx / 26, ry / 26, s / 17 + 11)))) * 7)
        if up < 0:
            crumple *= 0.2
        if calm:                                                                           # the strip is stiff: it rides over the creases
            crumple, lines, cross = 0.6, 0.0, 0.0
        pinch = slump ** 3 * exp(-(up / (high * 0.3)) ** 2) * (abs(across) / (wide / 2)) ** 4     # the folded sides draw in
        across *= 1 - 0.13 * pinch
        sag = slump ** 5 * (up > 0) * 3.4 * exp(-(across / 26) ** 2) * (1 + 0.6 * noise.noise(Vector((across / 14, 2.0, 1.0))))
        lip = 2.0 * noise.noise(Vector((rx / 12, ry / 12, 9.0))) * slump ** 4
        z = up + high / 2 + (crumple - 1.25 * lines - 0.7 * cross) * (0.45 + 0.55 * slump) * (1 if up > 0 else 0.3) + lip * (up > 0) - sag
        across *= (1 - 2 * inset / wide)
        z = z - inset * (2 * (z - high / 2) / high)
        e = max(0.0, min(1.0, (s - (OPEN - 44)) / 44))                                     # the top lip is cut further back than the floor
        over = max(0.0, min(1.0, (up / high + 0.15) / 0.5))
        here = Vector((MOUTH[0], MOUTH[1], 0)) - out * (OPEN - s + 19 * e * e * (3 - 2 * e) * over * (1 + 0.12 * noise.noise(Vector((x / 9, 3.0, 0))))) + side * across
        return here.x, here.y, max(0.15 + inset, z)

    spot = lambda x, s: (zero + (x if x <= WIDE + DEEP + WIDE else x - ROUND), foot - s)
    xs = ware.spread(-DEEP, 2 * WIDE + DEEP, 320)
    ss = ware.spread(0, OPEN - 92, 24) + ware.spread(OPEN - 90, OPEN, 130)
    sheet.grid("bag", xs, ss, place, spot, back=True)
    lining = studio.material("bag lining", colour="#e8e5d8", rough=0.34, grain=0.5, grain_mm=1.1, Metallic=0.12)  # noqa: F821
    wide = len(xs)
    faces = [(r * wide + c, r * wide + c + 1, (r + 1) * wide + c + 1, (r + 1) * wide + c) for r in range(len(ss) - 1) for c in range(wide - 1)]
    objects._object("bag inside", [place(x, s, 0.5) for s in ss for x in xs], faces, lining)
    objects._object("bag foot", [place(x, 0) for x in xs[:-1]], [tuple(range(len(xs) - 1))], lining, smooth=False)
    # the mouth: rolled over once, so it has a soft thick edge, and the cut end of the film shows raggedly above it
    paper = studio.material("bag paper", colour="#efede4", rough=0.75, grain=0.5, grain_mm=0.45)  # noqa: F821
    ring = [Vector(place(x, OPEN - 0.6, 0.25)) for x in xs[:-1]]
    count, sides, points, faces = len(ring), 12, [], []
    for n, p in enumerate(ring):
        t = (ring[(n + 1) % count] - ring[n - 1]).normalized()
        a = t.cross(out).normalized()
        b = t.cross(a).normalized()
        thick = 0.62 + 0.2 * noise.noise(Vector((n / 17, 0.3, 4.0)))
        for k in range(sides):
            turn = 2 * pi * k / sides
            q = p + (a * cos(turn) + b * sin(turn)) * thick
            points.append((q.x, q.y, max(0.1, q.z)))
    faces = [(n * sides + k, n * sides + (k + 1) % sides, (n + 1) % count * sides + (k + 1) % sides, (n + 1) % count * sides + k) for n in range(count) for k in range(sides)]
    objects._object("bag rolled edge", points, faces, paper)
    torn = []
    for row, reach in ((0, -1.6), (1, 0.7)):
        for n, x in enumerate(xs):
            p = Vector(place(x, OPEN - 0.6, 0.1))
            jag = (0.8 * noise.noise(Vector((n / 11.0, 1.0, 0.0))) + 0.22 * noise.noise(Vector((n / 2.3, 2.0, 0.0)))) * row
            q = p + out * (reach + 1.6 * jag) + Vector((0, 0, 1.1 * (p.z > 9) + 0.5 * jag))
            torn.append((q.x, q.y, max(0.12, q.z)))
    objects._object("bag cut end", torn, [(c, c + 1, wide + c + 1, wide + c) for c in range(wide - 1)], paper, smooth=False)
    # the closing strip lies across the front under the roll; its two ends stick out with dark tabs, as on the other bags
    pine = studio.material("wire strip", colour=plan["colours"]["pine"], rough=0.55)  # noqa: F821

    def solid(name, verts, faces, skin, thick=0.6):
        thing = objects._object(name, verts, faces, skin, smooth=False)
        body = thing.modifiers.new("thick", "SOLIDIFY")
        body.thickness, body.offset = thick * objects.MM, 0
        soft = thing.modifiers.new("edge", "BEVEL")
        soft.width, soft.segments = 0.22 * objects.MM, 2
    across = ware.spread(-8, WIDE + 8, 110)
    low, up = OPEN - 33.0, OPEN - 27.0
    verts = []
    for s in (low, up):
        for x in across:
            p = place(x, s, calm=True)
            verts.append((p[0], p[1], p[2] + 1.1))
    n = len(across)
    solid("closing strip", verts, [(c, c + 1, n + c + 1, n + c) for c in range(n - 1)], paper, 0.7)
    for x, sign in ((-8.0, -1), (WIDE + 8, 1)):
        a, b = Vector(place(x, low, calm=True)), Vector(place(x, up, calm=True))
        step = side * sign
        rows = [(-4.0, 1.0), (1.0, 0.9), (6.0, -0.6), (10.5, -3.4)]
        verts = []
        for far, drop in rows:
            for p in (a, b):
                q = p + step * far + Vector((0, 0, drop + 0.9))
                verts.append((q.x, q.y, max(0.5, q.z)))
        solid(f"tab {sign}", verts, [(2 * r, 2 * r + 1, 2 * r + 3, 2 * r + 2) for r in range(len(rows) - 1)], pine, 0.9)


def porcelain():
    return studio.material("white porcelain", colour="#f4f3ee", rough=0.09, coat=0.5, grain=0.04, grain_mm=2.0)  # noqa: F821


def liquor(name, bottom, wall, level, breaks):
    """Tea that is clear where it is shallow and yellow-green where it is deep. Its top climbs the wall and climbs whatever pokes through it."""
    made = objects.glass(name, "#ffffff", 0.0)
    nodes, links = made.node_tree.nodes, made.node_tree.links
    nodes["Principled BSDF"].inputs["IOR"].default_value = 1.33
    take = nodes.new("ShaderNodeVolumeAbsorption")
    take.inputs["Color"].default_value, take.inputs["Density"].default_value = (0.80, 0.905, 0.12, 1), 2.1
    links.new(take.outputs[0], nodes["Material Output"].inputs["Volume"])
    around, points = 192, []
    for r, z in bottom:
        points += [(r * cos(2 * pi * s / around), r * sin(2 * pi * s / around), z) for s in range(around)]
    rings = [wall - wall * (n / 90) for n in range(90)] + [0.01]
    for r in rings:
        for s in range(around):
            x, y = r * cos(2 * pi * s / around), r * sin(2 * pi * s / around)
            rise = 1.35 * exp(-((wall - r) / 0.95) ** 2)                               # up the wall
            if breaks:
                near = min((x - a) ** 2 + (y - b) ** 2 for a, b in breaks)
                rise += 0.75 * exp(-near / 2.2)                                        # up the leaf
            points.append((x, y, level + rise + 0.07 * noise.noise(Vector((x / 6, y / 6, 2.0)))))
    count = len(bottom) + len(rings)
    faces = [(i * around + s, i * around + (s + 1) % around, (i + 1) * around + (s + 1) % around, (i + 1) * around + s)
             for i in range(count - 1) for s in range(around)]
    thing = objects._object(name, points, faces, made)
    thing.data.validate()
    return thing


def cup(item, plan):
    """A small white cup with fresh tea, and one bud and two leaves opened in it."""
    before = set(bpy.data.objects)
    body = [(0.01, 2.0), (16.5, 2.0), (18, 0.0), (21.5, 0.0), (22.6, 2.2), (27.6, 8.0), (30.8, 20.0), (32.2, 37.0), (31.7, 39.0), (30.6, 39.6),
            (29.5, 39.0), (29.2, 36.5), (28.2, 22.0), (25.2, 10.0), (19.0, 5.6), (0.01, 4.6)]
    objects.turned("cup", objects.soft(body, reach=2.2), porcelain(), steps=192)
    level = 31.0
    wall = 28.2 + (29.2 - 28.2) * (level - 22.0) / 14.5 + 0.22
    inner = lambda z: float(np.interp(z, (4.6, 5.6, 10.0, 22.0, 36.5), (0.0, 19.0, 25.2, 28.2, 29.2)))
    wet = leaf.wet_material(studio, through=0.4, glow=0.04)  # noqa: F821
    base = wet.node_tree.nodes["Principled BSDF"].inputs
    base["Roughness"].default_value, base["Coat Weight"].default_value = 0.42, 0.05
    nodes, links = wet.node_tree.nodes, wet.node_tree.links                        # the liquor scatters the sun: a paler shadow
    out = nodes["Material Output"].inputs["Surface"]
    was = out.links[0].from_socket
    ray, gap, weaker, mix = (nodes.new(k) for k in ("ShaderNodeLightPath", "ShaderNodeBsdfTransparent", "ShaderNodeMath", "ShaderNodeMixShader"))
    weaker.operation = "MULTIPLY"
    weaker.inputs[1].default_value = 0.6
    links.new(ray.outputs["Is Shadow Ray"], weaker.inputs[0])
    links.new(weaker.outputs[0], mix.inputs[0])
    links.new(was, mix.inputs[1])
    links.new(gap.outputs[0], mix.inputs[2])
    links.new(mix.outputs[0], out)
    m = leaf.Mesh()
    leaf.sprig(m, item.get("sprig", 11), spread=1.15, curls=(1.9, 0.85), widths=(11.0, 15.0))
    foot = sum(m.v[:10], Vector()) / 10
    for n, v in enumerate(m.v):
        far = (v - foot).length
        m.v[n] = v + Vector((0, 0, -0.0035 * far * far)) + Vector((noise.noise(v / 8), noise.noise(v / 8 + Vector((7, 0, 0))), noise.noise(v / 8 + Vector((0, 9, 0))))) * 1.1
        c = m.c[n]
        m.c[n] = (c[0] * 1.3, c[1] * 1.08, c[2] * 0.85)
    turn = Matrix.Rotation(radians(item.get("sprig_turn", 62)), 3, "Z")
    bud_way = turn @ Vector((1, 0, 0))
    axis = bud_way.cross(Vector((0, 0, 1)))
    flat = [turn @ v for v in m.v]
    mid = sum(flat, Vector()) / len(flat)
    flat = [v - mid for v in flat]
    wide = max((v.x ** 2 + v.y ** 2) ** 0.5 for v in flat)
    shrink = min(1.0, 23.5 / wide)
    for step in range(120):                                     # tilt the bud end up, as a floating sprig hangs, until it is deep enough to reach the surface
        lift = Matrix.Rotation(step * 0.012, 3, axis)
        now = [lift @ v * shrink for v in flat]
        if max(v.z for v in now) - min(v.z for v in now) >= 15.0:
            break
    rise = level + 1.7 - max(v.z for v in now)                    # the tip of one leaf and the bud stand just out of it
    now = [v + Vector((0, 1.0, rise)) for v in now]
    m.v = now
    breaks = [(v.x, v.y) for v in now if abs(v.z - level) < 0.45]
    lying = bpy.data.objects.new("sprig", m.build("sprig", [wet]))
    bpy.context.collection.objects.link(lying)
    print("NOTE sprig scale", round(shrink, 2), "top", round(max(v.z for v in now), 1), "tea", level, "points at the surface", len(breaks),
          "closest to the wall", round(min(inner(v.z) - (v.x ** 2 + v.y ** 2) ** 0.5 for v in now), 2))
    liquor("liquor", [(0.01, 4.55), (19.05, 5.55), (25.3, 9.95), (28.3, 22.0), (wall - 0.05, level), (wall, level + 1.2)], wall - 0.04, level, breaks)
    rng = random.Random(5)
    for n in range(14):                                          # a few bits sunk to the bottom
        bit = leaf.Mesh()
        leaf.blade(bit, rng, 400 + n, Vector((0, 0, 0)), Vector((1, 0, 0)), rng.uniform(0.8, 2.2), rng.uniform(0.4, 1.0), rng.uniform(0, 1), 0.05, 0.1, shade=0.85)
        a, r = rng.uniform(0, 2 * pi), 15 * rng.random() ** 0.6
        leaf.settle(bit.build(f"bit {n}", [wet]), Matrix.Translation((r * cos(a) * leaf.MM, r * sin(a) * leaf.MM, 0)) @ Matrix.Rotation(rng.uniform(0, 6.3), 4, "Z"), floor=4.9)
    for thing in set(bpy.data.objects) - before:
        thing.matrix_world = Matrix.Translation((CUP[0] * leaf.MM, CUP[1] * leaf.MM, 0)) @ thing.matrix_world


def pilot_dry(item, plan):
    mats = leaf.dry_materials(studio)  # noqa: F821
    kinds = ["leaf", "leaf", "bundle", "silver", "leaf", "bundle", "leaf", "silver", "leaf", "leaf", "bundle", "leaf"]
    rng = random.Random(item.get("seed", 4))
    for n, kind in enumerate(kinds):
        m = leaf.Mesh()
        leaf.dry_piece(m, rng, 10 + n, kind)
        mesh = m.build(f"dry {n}", mats)
        x, y = -36 + 24 * (n % 4), 17 - 17 * (n // 4)
        centre = sum((v.co for v in mesh.vertices), start=mesh.vertices[0].co * 0) / len(mesh.vertices)
        leaf.settle(mesh, at(x, y) @ Matrix.Translation((-centre.x, -centre.y, 0)))
    m = leaf.Mesh()
    leaf.stalk_piece(m, rng, 3)
    leaf.settle(m.build("stalk", mats), at(40, -26))


def pilot_wet(item, plan):
    mat = leaf.wet_material(studio)  # noqa: F821
    for n, (x, y, turn) in enumerate(((-38, 6, -0.25), (8, -6, 0.45))):
        m = leaf.Mesh()
        leaf.sprig(m, 5 + 6 * n)
        leaf.settle(m.build(f"sprig {n}", [mat]), at(x, y, 0, turn))


def make(item, plan):
    if "only" in item:
        return {"dry": pilot_dry, "wet": pilot_wet}[item["only"]](item, plan)
    bpy.context.scene.cycles.transparent_max_bounces = 64
    bag(item, plan)
    heap(leaf.dry_materials(studio))  # noqa: F821
    cup(item, plan)
