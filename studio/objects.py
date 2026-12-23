"""Things a brand's objects are made of: turned glass, a label round it, loose grains. Used by the makers of each brand.

A maker is a small script in the brand folder with `make(item, plan)`. The studio gives it `studio`, the module `stage`.
All sizes are millimetres.
"""
import random
from math import cos, pi, sin

import bpy

MM = 0.01


def _object(name, points, faces, skin, smooth=True):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([tuple(v * MM for v in p) for p in points], [], faces)
    mesh.polygons.foreach_set("use_smooth", [smooth] * len(mesh.polygons))
    mesh.materials.append(skin)
    thing = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(thing)
    return thing


def turned(name, line, skin, steps=128):
    """A shape made on a wheel: `line` is a list of (radius, height), walked with the outside on the right."""
    points = [(r * cos(2 * pi * s / steps), r * sin(2 * pi * s / steps), z) for r, z in line for s in range(steps)]
    faces = [(i * steps + s, i * steps + (s + 1) % steps, (i + 1) * steps + (s + 1) % steps, (i + 1) * steps + s)
             for i in range(len(line) - 1) for s in range(steps)]
    thing = _object(name, points, faces, skin)
    thing.data.validate()
    return thing


def soft(line, reach=2.0, steps=6):
    """The same line with its corners rounded, `reach` mm from each corner."""
    out = [line[0]]
    for before, corner, after in zip(line, line[1:], line[2:]):
        ends = []
        for other in (before, after):
            long = ((other[0] - corner[0]) ** 2 + (other[1] - corner[1]) ** 2) ** 0.5
            k = min(reach, long * 0.45) / long if long else 0
            ends.append((corner[0] + (other[0] - corner[0]) * k, corner[1] + (other[1] - corner[1]) * k))
        for n in range(steps + 1):
            t = n / steps
            out.append(tuple((1 - t) ** 2 * a + 2 * t * (1 - t) * c + t * t * b for a, c, b in zip(ends[0], corner, ends[1])))
    return [*out, line[-1]]


def glass(name="glass", colour="#ffffff", rough=0.0):
    """Clear glass that lets the sun through to what is inside."""
    made = bpy.data.materials.new(name)
    made.use_nodes = True
    base = made.node_tree.nodes["Principled BSDF"].inputs
    base["Transmission Weight"].default_value, base["IOR"].default_value, base["Roughness"].default_value = 1.0, 1.5, rough
    base["Base Color"].default_value = tuple((int(colour[i:i + 2], 16) / 255) ** 2.2 for i in (1, 3, 5)) + (1,)
    nodes, links = made.node_tree.nodes, made.node_tree.links
    ray, clear, mix = nodes.new("ShaderNodeLightPath"), nodes.new("ShaderNodeBsdfTransparent"), nodes.new("ShaderNodeMixShader")
    clear.inputs["Color"].default_value = (0.88, 0.9, 0.9, 1)
    links.new(ray.outputs["Is Shadow Ray"], mix.inputs[0])
    links.new(nodes["Principled BSDF"].outputs[0], mix.inputs[1])
    links.new(clear.outputs[0], mix.inputs[2])
    links.new(mix.outputs[0], nodes["Material Output"].inputs["Surface"])
    return made


def label(name, art, cut, radius, low, skin, middle=-90.0, across=None, down=None, thick=0.08, steps=160):
    """A printed label round a jar, from its artwork page. `cut` is (left, top, wide, high) on the page; `middle` is where its middle looks."""
    page, (left, top, wide, high) = art["page"], cut
    turn = wide / radius
    points, faces, sheet = [], [], []
    for s in range(steps + 1):
        a = middle * pi / 180 + (s / steps - 0.5) * turn
        for z in (low, low + high):
            points.append(((radius + thick) * cos(a), (radius + thick) * sin(a), z))
            sheet.append(((left + wide * s / steps - page[0]) / page[2], 1 - (top + (0 if z > low else high) - page[1]) / page[3]))
    faces = [(2 * s, 2 * s + 2, 2 * s + 3, 2 * s + 1) for s in range(steps)]
    thing = _object(name, points, faces, skin)
    uv = thing.data.uv_layers.new(name="art")
    for loop in thing.data.loops:
        uv.data[loop.index].uv = sheet[loop.vertex_index]
    return thing


def _chip(rng, size, flat):
    """One broken piece: a rough block with few corners, turned at random."""
    count = rng.choice((4, 5, 6))
    rim = sorted(rng.uniform(0, 2 * pi) for _ in range(count))
    rim = [2 * pi * i / count + rng.uniform(-0.35, 0.35) for i in range(count)] if rim else rim
    reach = [rng.uniform(0.6, 1.0) * size / 2 for _ in rim]
    body = [(r * cos(a), r * sin(a), side * flat * size / 2 * rng.uniform(0.7, 1)) for side in (-1, 1) for a, r in zip(rim, reach)]
    a, b, c = (rng.uniform(0, 2 * pi) for _ in range(3))
    out = []
    for x, y, z in body:
        y, z = y * cos(a) - z * sin(a), y * sin(a) + z * cos(a)
        x, z = x * cos(b) + z * sin(b), -x * sin(b) + z * cos(b)
        out.append((x * cos(c) - y * sin(c), x * sin(c) + y * cos(c), z))
    sides = [(i, (i + 1) % count, count + (i + 1) % count, count + i) for i in range(count)]
    return out, [tuple(range(count))[::-1], tuple(range(count, 2 * count)), *sides]


def grains(name, places, kinds, seed=1):
    """Loose pieces at the given places. `kinds` is a list of (share, smallest, largest, flatness, material)."""
    rng, total = random.Random(seed), sum(k[0] for k in kinds)
    heaps = [([], []) for _ in kinds]
    for place in places:
        pick, number = rng.uniform(0, total), 0
        while pick > kinds[number][0] and number < len(kinds) - 1:
            pick -= kinds[number][0]
            number += 1
        _, small, large, flat, _ = kinds[number]
        points, faces = _chip(rng, small + (large - small) * rng.random() ** 2, flat)
        spots, sides = heaps[number]
        start = len(spots)
        spots += [tuple(p + q for p, q in zip(point, place)) for point in points]
        sides += [tuple(start + i for i in face) for face in faces]
    return [_object(f"{name} {n}", spots, sides, kinds[n][4], smooth=False) for n, (spots, sides) in enumerate(heaps) if spots]


def in_jar(radius, low, high, count, deep=5.0, mound=2.0, seed=2):
    """Places for grains that can be seen: near the wall, and on top. The middle is left to a plain core."""
    rng, out = random.Random(seed), []
    wall = 2 * pi * radius * (high - low)
    top = pi * radius ** 2
    for _ in range(count):
        a = rng.uniform(0, 2 * pi)
        if rng.random() < wall / (wall + 1.6 * top):
            r = radius - deep * rng.random()
            out.append((r * cos(a), r * sin(a), rng.uniform(low, high)))
        else:
            r = radius * rng.random() ** 0.5
            out.append((r * cos(a), r * sin(a), high + mound * (1 - (r / radius) ** 2) * rng.random() - deep * 0.5 * rng.random()))
    return out


def strip(name, line, widths, thick, skin):
    """A thin flat strip: `line` holds its middle as (x, y, z), `widths` the width at each point. Its grain runs along it."""
    points, sheet = [], []
    for n, (here, wide) in enumerate(zip(line, widths)):
        before, after = line[max(n - 1, 0)], line[min(n + 1, len(line) - 1)]
        dx, dy = after[0] - before[0], after[1] - before[1]
        long = (dx * dx + dy * dy) ** 0.5
        side = (-dy / long * wide / 2, dx / long * wide / 2)
        for across, up in ((-1, 0), (1, 0), (1, 1), (-1, 1)):
            points.append((here[0] + across * side[0], here[1] + across * side[1], here[2] + (up - 0.5) * thick))
            sheet.append((n / (len(line) - 1), (across + 1) / 2 + up * 0.13))
    faces = [(4 * n + a, 4 * n + 4 + a, 4 * n + 4 + b, 4 * n + b) for n in range(len(line) - 1) for a, b in ((0, 1), (1, 2), (2, 3), (3, 0))]
    faces += [(0, 1, 2, 3), tuple(4 * len(line) - k for k in (1, 2, 3, 4))]
    thing = _object(name, points, faces, skin, smooth=False)
    uv = thing.data.uv_layers.new(name="grain")
    for loop in thing.data.loops:
        uv.data[loop.index].uv = sheet[loop.vertex_index]
    edge = thing.modifiers.new("edge", "BEVEL")
    edge.width, edge.segments, edge.limit_method = min(0.25, thick * 0.35) * MM, 2, "ANGLE"
    return thing


def wood(name, pale, dark, rough=0.5, lines=(1.5, 26.0)):
    """Wood or bamboo with its grain along the strip. `lines` is how fast the grain changes along and across."""
    made = bpy.data.materials.new(name)
    made.use_nodes = True
    nodes, links = made.node_tree.nodes, made.node_tree.links
    where, size, noise, ramp = (nodes.new(f"ShaderNode{n}") for n in ("TexCoord", "Mapping", "TexNoise", "ValToRGB"))
    own = nodes.new("ShaderNodeObjectInfo")
    size.inputs["Scale"].default_value = (*lines, 1)
    noise.inputs["Detail"].default_value, noise.inputs["Scale"].default_value = 5, 1
    ramp.color_ramp.elements[0].color, ramp.color_ramp.elements[1].color = (tuple((int(c[i:i + 2], 16) / 255) ** 2.2 for i in (1, 3, 5)) + (1,) for c in (dark, pale))
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = 0.28, 0.62
    links.new(where.outputs["UV"], size.inputs["Vector"])
    links.new(own.outputs["Random"], size.inputs["Location"])
    links.new(size.outputs["Vector"], noise.inputs["Vector"])
    links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    base = nodes["Principled BSDF"].inputs
    links.new(ramp.outputs["Color"], base["Base Color"])
    base["Roughness"].default_value = rough
    return made


def cord(name, points, thick, skin):
    """A round cord through the given points."""
    curve = bpy.data.curves.new(name, "CURVE")
    curve.dimensions, curve.bevel_depth, curve.bevel_resolution = "3D", thick / 2 * MM, 4
    line = curve.splines.new("NURBS")
    line.points.add(len(points) - 1)
    for spot, p in zip(line.points, points):
        spot.co = (*(v * MM for v in p), 1)
    line.use_endpoint_u, line.order_u = True, min(4, len(points))
    curve.materials.append(skin)
    thing = bpy.data.objects.new(name, curve)
    bpy.context.collection.objects.link(thing)
    return thing


def pouch(name, size, skin, seal=12.0, fold=14.0, soft_mm=3.0):
    """A filled paper pouch with a flat seal on top. `size` is (wide, deep, high) up to the seal; it stands on the ground, middle at 0, 0."""
    (wide, deep, high), rows, points = size, [], []
    ring = 48
    levels = [(0.0, 0.94), (4.0, 1.0), (high - fold, 1.0)] + [(high - fold + fold * k / 8, (1 - k / 8) ** 0.8) for k in range(1, 9)] + [(high + seal, 0.0)]
    for z, thick in levels:
        half, rows_at = max(deep / 2 * thick, 0.12), []
        for n in range(ring):
            a = 2 * pi * n / ring
            x = wide / 2 * max(-1, min(1, 1.35 * cos(a)))
            y = half * max(-1, min(1, 1.35 * sin(a)))
            belly = 1 + 0.05 * thick * cos(x / wide * pi) * sin(pi * min(z / high, 1))
            rows_at.append(len(points))
            points.append((x, y * belly, z))
        rows.append(rows_at)
    faces = [(low[n], low[(n + 1) % ring], up[(n + 1) % ring], up[n]) for low, up in zip(rows, rows[1:]) for n in range(ring)]
    thing = _object(name, points, [*faces, rows[0][::-1], rows[-1]], skin)
    thing.data.validate()
    edge = thing.modifiers.new("edge", "BEVEL")
    edge.width, edge.segments, edge.limit_method = 0.3 * soft_mm * MM, 3, "ANGLE"
    return thing
