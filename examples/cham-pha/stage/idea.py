"""The idea outside the range on the table: a light snap tray under its band, one piece broken off and open, and a wedge of guava that stands in it."""
import json
import random
import sys
from math import cos, pi, radians, sin
from pathlib import Path

from mathutils import Matrix, Vector, noise
from mathutils.geometry import delaunay_2d_cdt

sys.path.insert(0, str(Path(__file__).parent))
import crushed  # noqa: E402
import fruit  # noqa: E402
import parts  # noqa: E402


def cloth(name, data, mats, move):
    """a sheet from rings, lines and inner points that carry their heights"""
    spots, edges = [], []
    for ring in [*data["rings"], *data["lines"]]:
        start = len(spots)
        spots += ring
        edges += [(start + i, start + (i + 1) % len(ring)) for i in range(len(ring))]
    spots += data["points"]
    flat, _, faces, origin, *_ = delaunay_2d_cdt([Vector(p[:2]) for p in spots], edges, [], 0, 1e-4)
    known = [(flat[n], spots[o[0]][2]) for n, o in enumerate(origin) if o]
    high = [spots[o[0]][2] if o else min(known, key=lambda k: (k[0] - flat[n]).length_squared)[1] for n, o in enumerate(origin)]          # where two lines cross: the height beside it
    outer, keep = [p[:2] for p in data["rings"][0]], []
    for f in faces:
        if parts.inside(sum((flat[i] for i in f), Vector((0, 0))) / len(f), outer):
            keep.append(list(f) if (flat[f[1]] - flat[f[0]]).cross(flat[f[2]] - flat[f[0]]) > 0 else list(f)[::-1])
    return parts.thing(name, [move(p.x, p.y, h) for p, h in zip(flat, high)], keep, mats, smooth=True)


def turned(centre, by, turn):
    spin = Matrix.Rotation(radians(turn), 2)

    def move(x, y, z):
        p = spin @ (Vector((x, y)) - centre) + centre + Vector(by)
        return (p.x, p.y, z)
    return move


def board():
    """pressed fibre: pale, dense and smooth, with a faint cloud in it as in thick paper"""
    made = parts.glaze(studio, "pressed fibre", "#f3ede0", rough=0.78, coat=0.0, shine=0.25)  # noqa: F821
    nodes = made.node_tree.nodes
    ramp = next(n for n in nodes if n.type == "VALTORGB").color_ramp.elements
    ramp[0].color, ramp[1].color = studio.linear("#ebe4d4"), studio.linear("#f5f0e4")  # noqa: F821
    bump, fine = next(n for n in nodes if n.type == "BUMP"), [n for n in nodes if n.type == "TEX_NOISE"]
    bump.inputs["Strength"].default_value = 0.35
    fine[0].inputs["Scale"].default_value = 1 / (0.7 * parts.MM)
    return made


def ink(shapes, high, coat=0.0):
    """print as a skin that lies on what it is printed on"""
    mats = {}
    for one in shapes:
        mat = mats.get(one["colour"]) or mats.setdefault(one["colour"], studio.material(f"ink {one['colour']}", colour=one["colour"], rough=0.6, coat=coat))  # noqa: F821
        flat, faces = parts.triangles(one["ring"], one["holes"])
        parts.thing("ink", [(x, y, high(x, y)) for x, y in flat], faces, [mat])


def sleeve(g):
    """the paper band: over the top, down both sides and under the tray"""
    rows, (wx, wy), top = g["band"]["rows"], g["band"]["way"], g["top"]
    face = studio.material("band", colour="#f6f4ef", rough=0.72, coat=0.0, grain=0.35)  # noqa: F821
    wave = lambda x, y: 0.10 * noise.noise(Vector((x / 22, y / 22, 3)))
    points, count, steps = [], 0, 30
    for a, b in rows:
        long = ((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2) ** 0.5
        line = [(-0.25 - 0.3 * sin(pi * z / top), z) for z in (0.2, top * 0.35, top * 0.7, top - 2.6)]          # up the side; it stands a little off the skirt
        line += [(2.4 - 2.6 * cos(radians(v)), top - 2.4 + 2.9 * sin(radians(v))) for v in (20, 40, 60, 80)]
        half = [(long - v, z) for v, z in line][::-1]
        line += [(4 + (long - 8) * n / steps, top + 0.5) for n in range(steps + 1)]
        for v, z in line + half:
            x, y = a[0] + wx * v, a[1] + wy * v
            points.append((x, y, z + (wave(x, y) if 6 < v < long - 6 else 0)))
        count = len(line) + len(half)
    faces = [(k * count + n, (k + 1) * count + n, (k + 1) * count + n + 1, k * count + n + 1) for k in range(len(rows) - 1) for n in range(count - 1)]
    made = parts.thing("band", points, faces, [face], smooth=True)
    if made.data.polygons[len(made.data.polygons) // 2].normal.z < 0:
        made.data.flip_normals()
    parts.thicken(made, 0.22, -1.0)
    ink(g["band"]["print"], lambda x, y: top + 0.80 + wave(x, y))


def level(salt, ring, low, high, move):
    """loose salt in a well, shaken nearly level"""
    xs, ys = [p[0] for p in ring], [p[1] for p in ring]
    surface = lambda x, y: high + 0.7 * noise.noise(Vector((x / 7, y / 7, 0.4))) + 0.4 * noise.noise(Vector((x / 2.4, y / 2.4, 3.1)))
    ground = lambda x, y: low if parts.inside((x, y), ring) else surface(x, y) + 0.2
    salt.mound(move, ground, surface, (min(xs), min(ys), max(xs), max(ys)), skirt=0.1)


def make(item, plan):
    g = json.loads((Path(plan["brand"]) / item["geometry"]).read_text(encoding="utf-8"))
    top, loose, opened = g["top"], g["loose"], item["open"]
    salt, stuff = crushed.Salt(studio, 0.24, seed=17), board()  # noqa: F821
    window = parts.clear("clear lid", sheen=0.7, rough=0.22, wrinkle=0.30, wrinkle_mm=19, haze=0.015)
    weld = parts.clear("sealed rim", sheen=2.0, rough=0.28, wrinkle=0.2, wrinkle_mm=5, haze=0.34)
    red = studio.material("red lid", colour="#d8301f", rough=0.6, coat=0.0, grain=0.05)  # noqa: F821
    ring = g["piece"]["rings"][0]
    centre = Vector((sum(p[0] for p in ring) / len(ring), sum(p[1] for p in ring) / len(ring)))
    still, away = lambda x, y, z: (x, y, z), turned(centre, opened["by"], opened["turn"])
    for name, move in (("main", still), ("piece", away)):
        parts.thicken(cloth(name, g[name], [stuff], move), g["sheet"], -1.0)
    for i, (lid, well, deep) in enumerate(zip(g["lids"], g["wells"], g["deeps"])):
        if i not in g["reds"]:
            level(salt, well, top - deep, top - deep * (0.27 if i == loose else 0.13), away if i == loose else still)
        if i == loose:          # its lid has been pulled off
            continue
        solid, pane = i in g["reds"], parts.inset(lid, 2.4)
        flat, faces = parts.triangles(lid) if solid else parts.triangles(lid, lines=[pane], step=3)
        index = None if solid else [int(not parts.inside([sum(flat[k][a] for k in f) / len(f) for a in (0, 1)], pane)) for f in faces]
        parts.thing("lid", [(x, y, top + 0.28) for x, y in flat], faces, [red] if solid else [window, weld], index=index)
    ink(g["number"], lambda *_: top + 0.34)
    sleeve(g)
    guava(item["fruit"], salt, Vector(away(centre.x, centre.y, 0)[:2]), top)


def guava(wedges, salt, middle, top):
    """wedges on the table, each lying on a cut face; the one with "into" has its end in the open piece and leans on the rim"""
    for n, w in enumerate(wedges):
        made = fruit.guava(studio, seed=5 + n)  # noqa: F821
        if "into" in w:
            tip = Vector((middle.x + w["into"][0], middle.y + w["into"][1], w["into"][2]))
            stand = Matrix.Rotation(radians(w["way"]), 4, "Z") @ Matrix.Rotation(-radians(w["rise"]), 4, "Y") @ Matrix.Rotation(radians(w["roll"]), 4, "X")
            over = lambda q, stand=stand, tip=tip, w=w: (stand @ q + tip).z - (top - w["low"]) if q.x < w["reach"] else 99
            made += fruit.dipped(salt, over, random.Random(12), w["dipped"], per_mm2=5.0)
            place = Matrix.Translation(tip * parts.MM) @ stand
        else:          # it lies on one cut face and the other looks up
            place = Matrix.Translation(Vector((*w["at"], 0.2)) * parts.MM) @ Matrix.Rotation(radians(w["way"]), 4, "Z") @ Matrix.Rotation(pi / 2 + fruit.HALF, 4, "X") @ Matrix.Rotation(pi, 4, "Z")
        for one in made:
            one.matrix_world = place @ one.matrix_world
