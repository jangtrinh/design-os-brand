"""Thả dây on the table: the closed envelope, and the card on the rim of a glass with one bend of its string let go."""
import random
import sys
from math import cos, hypot, pi, radians, sin
from pathlib import Path

import bpy
from mathutils import Matrix, Vector, noise

sys.dont_write_bytecode = True
sys.path[:0] = [str(Path(studio.__file__).parent), str(Path(__file__).parent)]  # noqa: F821  the studio puts itself here before it runs this file
import leaf  # noqa: E402
import objects  # noqa: E402
import ware  # noqa: E402

WIDE, HIGH, RIM, FAT = 82, 108, 7, 4.6              # envelope; the flat rim; how far each side stands out in the middle
BOARD = 0.5
SLOT, DROP, IN = 10.0, 35.0, 35.75                  # as in source/sachet.py: slot of the card, top of the bag under the rim, and in from it
HELD = {"right high": (17.6, 23), "right low": (17.6, 18.5), "left high": (-17.6, 16), "left low": (-17.6, 11.5), "pass": (8, 12)}
CORD = 1.0                                         # two plies of cotton twisted together
TALL = 49.0                                        # as in source/sachet.py; one bend let go leaves its point just out of the tea
ANGLES = (-150, -28, 88)


def envelope(item, plan):
    """Two printed sides, soft in the middle and flat at the rim. It leans on a plain block that stands behind it, out of sight."""
    sheet = ware.Sheet(item, plan, studio, objects, rough=0.42, coat=0.2)  # noqa: F821
    lean = radians(item.get("lean", 10))

    def out(u, v):
        a, b = (max(0.0, min(1.0, (w - RIM) / (size - 2 * RIM))) for w, size in ((u, WIDE), (v, HIGH)))
        wave = 0.22 * sin(u / 4.3 + v / 9) * sin(v / 6.1) * min(1, 6 * min(a, b, 1 - a, 1 - b) + 0.25)
        return FAT * (sin(pi * a) * sin(pi * b)) ** 0.62 + wave + 0.12

    def place(side):
        def spot(u, v):
            y = -side * out(u, v)
            return u, y * cos(lean) + v * sin(lean), v * cos(lean) - y * sin(lean)
        return spot
    us, vs = ware.spread(0, WIDE, 82), ware.spread(0, HIGH, 108)
    sheet.grid("front", us, vs, place(1), lambda u, v: (sheet.left + WIDE + u, sheet.top + HIGH - v))
    sheet.grid("back", us, vs, place(-1), lambda u, v: (sheet.left + WIDE - u, sheet.top + HIGH - v), back=True)
    block = studio.material("block", colour="#e6ebdf", rough=0.8)  # noqa: F821
    y = 66 * sin(lean) + 1.2
    objects._object("block", [(x, y + d, z) for z in (0, 62) for x, d in ((22, 0), (60, 0), (60, 26), (22, 26))],
                    [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], block, smooth=False)


def card(sheet, middle, foot):
    """The card from its own dieline, 0.5 mm thick. Its printed side looks towards -y."""
    ring = sheet.outline()
    xs, low = [x for x, _ in ring], max(y for _, y in ring)
    centre = (min(xs) + max(xs)) / 2
    around = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(ring, ring[1:] + ring[:1]))
    ring = ring if around < 0 else ring[::-1]
    points = lambda y: [(middle + x - centre, y, foot + low - z) for x, z in ring]
    count = len(ring)
    sheet.piece("card", points(-BOARD / 2), ring, [tuple(range(count))], smooth=False)
    plain = studio.material("card board", colour="#f3f1ec", rough=0.8, grain=0.25)  # noqa: F821
    objects._object("card back", points(-BOARD / 2 + 0.02) + points(BOARD / 2),
                    [tuple(range(count, 2 * count))[::-1], *((i, i + count, (i + 1) % count + count, (i + 1) % count) for i in range(count))], plain, smooth=False)


def gauze(studio):
    """Woven gauze: fine threads both ways with open squares between, and a denser folded edge."""
    made = studio.material("mesh", colour="#f3f4ea", rough=0.42, Alpha=0.2)
    nodes, links = made.node_tree.nodes, made.node_tree.links
    shader = nodes["Principled BSDF"]
    shader.inputs["Emission Color"].default_value, shader.inputs["Emission Strength"].default_value = (0.9, 0.93, 0.8, 1), 0.03

    def math(operation, a, b=None):
        node = nodes.new("ShaderNodeMath")
        node.operation = operation
        for socket, value in zip(node.inputs, (a, b) if b is not None else (a,)):
            if isinstance(value, (int, float)):
                socket.default_value = value
            else:
                links.new(value, socket)
        return node.outputs[0]
    uv = nodes.new("ShaderNodeUVMap")
    uv.uv_map = "weave"
    split = nodes.new("ShaderNodeSeparateXYZ")
    links.new(uv.outputs[0], split.inputs[0])
    thread = lambda axis: math("LESS_THAN", math("FRACT", math("MULTIPLY", split.outputs[axis], 1 / 1.1)), 0.17)
    woven = math("MAXIMUM", thread(0), thread(1))
    edge = nodes.new("ShaderNodeAttribute")
    edge.attribute_name = "edge"
    fold = math("MAXIMUM", math("SUBTRACT", 1.0, math("DIVIDE", edge.outputs["Fac"], 1.7)), 0.0)
    links.new(math("MINIMUM", math("ADD", math("ADD", 0.015, math("MULTIPLY", woven, 0.24)), math("MULTIPLY", fold, 0.5)), 0.9), shader.inputs["Alpha"])
    return made


def pyramid(top):
    """The apex and the three lower corners, in mm."""
    x, y, z = top
    return Vector(top), [Vector((29.5 * cos(radians(a)), 29.5 * sin(radians(a)), z - TALL)) for a in ANGLES]


def tea_bag(top, plan):
    """A pyramid of gauze: four soft triangles that meet in folded edges."""
    apex, (a, b, c) = pyramid(top)
    skin, parts = gauze(studio), 36  # noqa: F821
    middle = (apex + a + b + c) / 4
    for name, (p, q, r) in enumerate(((apex, a, b), (apex, b, c), (apex, c, a), (a, c, b))):
        normal = (q - p).cross(r - p).normalized()
        if normal.dot((p + q + r) / 3 - middle) < 0:
            normal = -normal
        along = (r - q).normalized()
        across = normal.cross(along)
        area = (q - p).cross(r - p).length
        reach = (area / (r - q).length, area / (p - r).length, area / (q - p).length)
        points, uvs, edges, index = [], [], [], {}
        for i in range(parts + 1):
            for j in range(parts + 1 - i):
                bary = (i / parts, j / parts, 1 - (i + j) / parts)
                point = p * bary[0] + q * bary[1] + r * bary[2]
                swell = max(0.0, 27 * bary[0] * bary[1] * bary[2])
                soft = noise.noise(point / 9 + Vector((name, 0, 0)))
                slack = min(1.0, 6 * min(bary))                                  # the fabric is free in the middle, held at the folds
                point = point + normal * (2.6 * swell ** 0.7 * (0.35 if name == 3 else 1) + 1.1 * soft * slack)
                index[i, j] = len(points)
                points.append(point)
                uvs.append(((point - q).dot(along), (point - q).dot(across)))
                edges.append(min(w * h for w, h in zip(bary, reach)))
        faces = []
        for i in range(parts):
            for j in range(parts - i):
                faces.append((index[i, j], index[i + 1, j], index[i, j + 1]))
                if i + j < parts - 1:
                    faces.append((index[i + 1, j], index[i + 1, j + 1], index[i, j + 1]))
        thing = objects._object(f"tea bag {name}", [tuple(v) for v in points], faces, skin)
        layer = thing.data.uv_layers.new(name="weave")
        for loop in thing.data.loops:
            layer.data[loop.index].uv = uvs[loop.vertex_index]
        held = thing.data.attributes.new("edge", "FLOAT", "POINT")
        held.data.foreach_set("value", edges)
    opened_leaves(top)


def opened_leaves(top):
    """What three grams become after two minutes: they fill two thirds of the bag, separate leaves, unrolled, some pressed to the gauze."""
    wet = leaf.wet_material(studio, "wet leaf", through=0.62, glow=0.14)  # noqa: F821
    apex, corners = pyramid(top)
    floor = apex.z - TALL

    def inside(p, out=0.97):
        t = (apex.z - p.z) / TALL
        if not 0.02 < t < 0.975:
            return False
        ring = [(apex.x * (1 - t) + c.x * t * out, apex.y * (1 - t) + c.y * t * out) for c in corners]
        return all((bx - ax) * (p.y - ay) - (by - ay) * (p.x - ax) > 0 for (ax, ay), (bx, by) in zip(ring, ring[1:] + ring[:1]))

    rng = random.Random(7)
    shapes = []
    for n in range(22):
        m = leaf.Mesh()
        long = rng.uniform(11, 20)
        leaf.blade(m, rng, 200 + n, Vector((0, 0, 0)), Vector((1, 0, 0)), long, long * rng.uniform(0.34, 0.52), rng.uniform(0.2, 1.9),
                   rng.uniform(-0.035, 0.035), rng.uniform(-0.16, 0.16), shade=rng.uniform(0, 0.25))
        shapes.append(m)
    greens = ((1.7, 1.7, 0.9), (2.2, 2.0, 0.8), (1.2, 1.4, 1.0), (2.6, 2.3, 1.0))
    walls = []                                                       # the three sides and the floor, each with its way in
    middle_of_bag = (apex + sum(corners, Vector())) / 4
    for p, q, r in ((apex, corners[0], corners[1]), (apex, corners[1], corners[2]), (apex, corners[2], corners[0]), tuple(corners)):
        normal = (q - p).cross(r - p).normalized()
        walls.append((p, normal if normal.dot(middle_of_bag - p) > 0 else -normal))

    def bend(points):
        """A wet leaf that meets the gauze bends along it: push what is outside back onto the wall."""
        moved, pushed = [v.copy() for v in points], set()
        for _ in range(3):
            for p, normal in walls:
                for i, v in enumerate(moved):
                    d = (v - p).dot(normal)
                    if d < 0.7:
                        moved[i] = v + normal * (0.7 - d)
                        pushed.add(i)
        return moved, len(pushed) / len(moved)

    placed, wanted = 0, 68
    for n in range(wanted * 6):
        if placed >= wanted:
            break
        m = shapes[n % len(shapes)]
        middle = sum(m.v, Vector()) / len(m.v)
        size = rng.uniform(0.6, 0.85)
        low = floor + 0.9 + 22.0 * (placed / wanted) ** 1.5
        turn = Matrix.Rotation(rng.uniform(0, 2 * pi), 3, "Z") @ Matrix.Rotation(rng.gauss(0, 0.35), 3, "Y") @ Matrix.Rotation(rng.gauss(0, 0.6), 3, "X")
        moved = [turn @ (v - middle) * size for v in m.v]
        t = min(0.95, (apex.z - low - 1.0) / TALL)
        share = [rng.expovariate(1.0) for _ in corners]
        here = Vector((apex.x * (1 - t), apex.y * (1 - t), low - min(v.z for v in moved)))
        here += Vector((*(sum(w * c[i] for w, c in zip(share, corners)) / sum(share) * t * 0.98 for i in (0, 1)), 0))
        moved, share_pushed = bend([v + here for v in moved])
        if share_pushed > 0.35:
            continue
        hue, light = greens[rng.choices((0, 1, 2, 3), (45, 25, 20, 10))[0]], rng.uniform(0.75, 1.2)
        out = leaf.Mesh()
        out.v, out.c, out.f, out.m = moved, [tuple(min(0.46, k * h * light) for k, h in zip(c, hue)) for c in m.c], m.f, m.m
        bpy.context.collection.objects.link(bpy.data.objects.new("opened", out.build(f"opened {n}", [wet])))
        placed += 1
    print("NOTE opened leaves in the bag", placed)
    pressed = 0
    for n in range(400):                                             # and some drift against the gauze and stay there, flat
        if pressed >= 30:
            break
        first, second = ((corners[0], corners[1]), (corners[1], corners[2]), (corners[2], corners[0]))[pressed % 3]
        normal = (first - apex).cross(second - apex).normalized()
        if normal.dot(first - Vector((0, 0, first.z))) < 0:
            normal = -normal
        down = 0.34 + 0.62 * rng.random() ** 0.8
        along = rng.uniform(0.08, 0.92)
        spot = apex * (1 - down) + (first * (1 - along) + second * along) * down - normal * 1.1
        right = (second - first).normalized()
        frame = Matrix((right, normal.cross(right), normal)).transposed()
        m = shapes[n % len(shapes)]
        middle = sum(m.v, Vector()) / len(m.v)
        spin, size = Matrix.Rotation(rng.uniform(0, 2 * pi), 3, "Z"), rng.uniform(0.55, 0.8)
        moved = []
        for v in m.v:
            flat = spin @ (v - middle) * size
            moved.append(spot + frame @ Vector((flat.x, flat.y, max(-0.9, min(0.9, flat.z * 0.3)))))
        if not all(inside(v, 1.04) and v.z > floor + 0.8 for v in moved):
            continue
        hue, light = greens[rng.choices((0, 1, 2, 3), (40, 30, 15, 15))[0]], rng.uniform(0.85, 1.25)
        out = leaf.Mesh()
        out.v, out.c, out.f, out.m = moved, [tuple(min(0.46, k * h * light) for k, h in zip(c, hue)) for c in m.c], m.f, m.m
        bpy.context.collection.objects.link(bpy.data.objects.new("pressed", out.build(f"pressed {n}", [wet])))
        pressed += 1
    print("NOTE leaves against the gauze", pressed)


def twisted(name, points, skin):
    """A thin cotton thread: two plies wound round each other along a smooth line through the points."""
    pts = [Vector(p) for p in points]
    ends = [pts[0] * 2 - pts[1], *pts, pts[-1] * 2 - pts[-2]]
    line = []
    for p0, p1, p2, p3 in zip(ends, ends[1:], ends[2:], ends[3:]):
        steps = max(2, int((p2 - p1).length / 0.3))
        for k in range(steps):
            t = k / steps
            line.append(0.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3))
    line.append(pts[-1])
    plies, run = ([], []), 0.0
    for i, p in enumerate(line):
        run += (p - line[i - 1]).length if i else 0.0
        way = (line[min(i + 1, len(line) - 1)] - line[max(i - 1, 0)]).normalized()
        a = way.orthogonal().normalized() if i == 0 else (a - way * a.dot(way)).normalized()
        b = way.cross(a)
        turn = 2 * pi * run / 2.8
        fuzz = 1 + 0.16 * noise.noise(p / 1.7)
        for ply, half in enumerate(plies):
            half.append(tuple(p + (a * cos(turn + pi * ply) + b * sin(turn + pi * ply)) * CORD * 0.23 * fuzz))
    for ply, half in enumerate(plies):
        objects.cord(f"{name} ply {ply}", half, CORD * 0.56, skin)


def in_glass(item, plan):
    bpy.context.scene.cycles.transparent_max_bounces = 64
    ware.glass(studio, objects)  # noqa: F821
    sheet = ware.Sheet(item, plan, studio, objects)  # noqa: F821
    middle, foot = ware.TOP - ware.WALL / 2, ware.HIGH - SLOT
    card(sheet, middle, foot)
    cotton = studio.material("string", colour="#f1ede0", rough=0.85, grain=0.6, grain_mm=0.25)  # noqa: F821
    at = lambda name, y: (middle + HELD[name][0], y, foot + HELD[name][1])
    front, behind = -BOARD / 2 - CORD * 0.45, BOARD / 2 + CORD * 0.45
    lay = lambda name, *points: twisted(name, points, cotton)

    def span(name, a, b, y, past=0.6):
        """A stretch between two slits, that dips through the card at both ends."""
        p, q = at(a, y), at(b, y)
        d = [(v - u) / hypot(q[0] - p[0], q[2] - p[2]) for u, v in zip(p, q)]
        mid = tuple((u + v) / 2 + w for u, v, w in zip(p, q, (0, -0.15, -0.35)))
        lay(name, tuple(u - past * v for u, v in zip(at(a, 0), d)), p, tuple(u + 1.2 * v for u, v in zip(p, d)), mid, tuple(u - 1.2 * v for u, v in zip(q, d)), q,
            tuple(u + past * v for u, v in zip(at(b, 0), d)))
    span("string 1", "right low", "left high", front)
    span("string 2", "left low", "pass", front)
    span("string behind 1", "right high", "right low", behind)
    span("string behind 2", "left high", "left low", behind)
    top = (middle - IN, 0.0, ware.HIGH - DROP)
    knee = (middle - 2.4, front - 0.3, ware.HIGH + 1.1)
    start = at("right high", front)

    def slack(t, sag, sway):
        p = [u + (v - u) * t for u, v in zip(knee, top)]
        return (p[0] + sag, p[1] - sway, p[2] - sag * 0.6)
    wet_line = (knee[2] - ware.WATER) / (knee[2] - top[2])                    # where the thread meets the tea, it bends
    lay("string free", at("right high", 0), start, *(tuple(u + (v - u) * t for u, v in zip(start, knee)) for t in (0.35, 0.75)), knee,
        slack(0.07, -1.4, 0.2), slack(0.3, -3.6, 1.2), slack(0.56, -3.0, 1.8), slack(wet_line, 0.0, 1.0), slack((wet_line + 1) / 2, -0.4, 0.2), top)
    tea_bag(top, plan)


def make(item, plan):
    (envelope if item["label"] == "sachet-bag" else in_glass)(item, plan)
