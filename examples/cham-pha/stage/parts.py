"""Shared Blender parts for this brand: cut sheets, walls, films. Millimetres."""
from math import cos, pi, sin

import bpy
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt, intersect_point_line

MM = 0.01


def inside(p, ring):
    x, y, hit = p[0], p[1], False
    for (ax, ay), (bx, by) in zip(ring, ring[1:] + ring[:1]):
        if (ay > y) != (by > y) and x < ax + (y - ay) * (bx - ax) / (by - ay):
            hit = not hit
    return hit


def edge_gap(p, ring):
    out, v = 1e9, Vector((p[0], p[1], 0))
    for a, b in zip(ring, ring[1:] + ring[:1]):
        a, b = Vector((*a, 0)), Vector((*b, 0))
        _, t = intersect_point_line(v, a, b)
        out = min(out, (v - a.lerp(b, max(0.0, min(1.0, t)))).length)
    return out


def inset(ring, by):
    """the outline moved in by `by` mm, square to every side; outwards when negative"""
    area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(ring, ring[1:] + ring[:1]))
    ring = [Vector(p) for i, p in enumerate(ring) if (Vector(p) - Vector(ring[i - 1])).length > 1e-4]
    out = []
    for i, p in enumerate(ring):
        u, v = (p - ring[i - 1]).normalized(), (ring[(i + 1) % len(ring)] - p).normalized()
        n = (Vector((-u.y, u.x)) + Vector((-v.y, v.x))).normalized() * (1 if area > 0 else -1)
        out.append(tuple(p + n * by / max(0.5, abs(n.dot(Vector((-u.y, u.x)))))))
    return out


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


def triangles(outline, holes=(), step=0.0, lines=()):
    """points and faces of a flat outline with holes, faces looking up; `step` adds a grid inside, for sheets that bend;
    `lines` are rings that the faces keep to without a hole, so one sheet can change its material there"""
    points, edges = [], []
    for ring in [outline, *holes, *lines]:
        start = len(points)
        dense = []
        for a, b in zip(ring, ring[1:] + ring[:1]):
            n = max(1, int((Vector(b) - Vector(a)).length / step)) if step else 1
            dense += [Vector(a).lerp(Vector(b), k / n) for k in range(n)]
        points += dense
        edges += [(start + i, start + (i + 1) % len(dense)) for i in range(len(dense))]
    if step:
        xs, ys = [p[0] for p in outline], [p[1] for p in outline]
        row, y = 0, min(ys)
        while y < max(ys):
            x = min(xs) + (step / 2 if row % 2 else 0)
            while x < max(xs):
                if inside((x, y), outline) and edge_gap((x, y), outline) > step * 0.45 and all(
                        not inside((x, y), h) and edge_gap((x, y), h) > step * 0.45 for h in holes) and all(edge_gap((x, y), h) > step * 0.45 for h in lines):
                    points.append(Vector((x, y)))
                x += step
            y, row = y + step * 0.87, row + 1
    flat, _, faces, *_ = delaunay_2d_cdt(points, edges, [], 1, 1e-4)
    keep = []
    for f in faces:
        c = sum((flat[i] for i in f), Vector((0, 0))) / len(f)
        if inside(c, outline) and not any(inside(c, h) for h in holes):
            f = list(f)
            up = (flat[f[1]] - flat[f[0]]).cross(flat[f[2]] - flat[f[0]]) > 0
            keep.append(f if up else f[::-1])
    return [(v.x, v.y) for v in flat], keep


def thing(name, points, faces, mats, index=None, uvs=None, smooth=False):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([tuple(c * MM for c in p) for p in points], [], faces)
    for m in mats:
        mesh.materials.append(m)
    if index:
        mesh.polygons.foreach_set("material_index", index)
    if smooth:
        mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    if uvs:
        layer = mesh.uv_layers.new(name="art")
        for loop in mesh.loops:
            layer.data[loop.index].uv = uvs[loop.vertex_index]
    out = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(out)
    return out


def walls(name, rings, mat, smooth=False):
    """a skin through rings of equal length, each a list of 3D points"""
    n, points = len(rings[0]), [p for r in rings for p in r]
    faces = [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for k in range(len(rings) - 1) for i in range(n)]
    return thing(name, points, faces, [mat], smooth=smooth)


def thicken(obj, mm, offset=0.0):
    m = obj.modifiers.new("thick", "SOLIDIFY")
    m.thickness, m.offset = mm * MM, offset
    return obj


def sheet_uv(art, x0, y0, mirrored=False):
    """design mm to a place on the artwork page"""
    px, py, pw, ph = art["page"]
    return lambda x, y: (((-x if mirrored else x) + x0 - px) / pw, 1 - (y0 - y - py) / ph)


def printed(studio, name, art, rough=0.35, coat=0.25, back="#eeece8", grain=0.12):
    """artwork on the face, plain white on the back"""
    made = studio.material(name, image=art["file"], rough=rough, coat=coat, grain=grain)
    nodes, links = made.node_tree.nodes, made.node_tree.links
    base = nodes["Principled BSDF"]
    picture = next(n for n in nodes if n.type == "TEX_IMAGE")
    mix, side = nodes.new("ShaderNodeMix"), nodes.new("ShaderNodeNewGeometry")
    mix.data_type = "RGBA"
    mix.inputs[7].default_value = studio.linear(back)
    links.new(side.outputs["Backfacing"], mix.inputs[0])
    links.new(picture.outputs["Color"], mix.inputs[6])
    links.new(mix.outputs[2], base.inputs["Base Color"])
    return made


def clear(name, tint=(0.97, 0.98, 0.98), rough=0.08, sheen=1.0, wrinkle=0.35, wrinkle_mm=9.0, haze=0.0):
    """a thin clear film: what is behind shows straight through, with the glint of its surface"""
    made = bpy.data.materials.new(name)
    made.use_nodes = True
    nodes, links = made.node_tree.nodes, made.node_tree.links
    nodes.remove(nodes["Principled BSDF"])
    through, shine, mix, fres = (nodes.new(f"ShaderNode{k}") for k in ("BsdfTransparent", "BsdfGlossy", "MixShader", "Fresnel"))
    through.inputs["Color"].default_value, shine.inputs["Roughness"].default_value, fres.inputs["IOR"].default_value = (*tint, 1), rough, 1.45
    where, noise, bump = nodes.new("ShaderNodeTexCoord"), nodes.new("ShaderNodeTexNoise"), nodes.new("ShaderNodeBump")
    noise.inputs["Scale"].default_value, noise.inputs["Detail"].default_value = 1 / (wrinkle_mm * MM), 2
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = wrinkle, 1.2 * MM
    links.new(where.outputs["Object"], noise.inputs["Vector"])
    links.new(noise.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], shine.inputs["Normal"])
    links.new(bump.outputs["Normal"], fres.inputs["Normal"])
    gain = nodes.new("ShaderNodeMath")
    gain.operation, gain.inputs[1].default_value, gain.use_clamp = "MULTIPLY", sheen, True
    links.new(fres.outputs[0], gain.inputs[0])
    # only the face towards the air glints: seen from inside, a thin film must not turn into a mirror, and it throws no shadow
    side, ray, either, only = nodes.new("ShaderNodeNewGeometry"), nodes.new("ShaderNodeLightPath"), nodes.new("ShaderNodeMath"), nodes.new("ShaderNodeMath")
    either.operation, only.operation = "MAXIMUM", "MULTIPLY"
    links.new(side.outputs["Backfacing"], either.inputs[0])
    links.new(ray.outputs["Is Shadow Ray"], either.inputs[1])
    keep = nodes.new("ShaderNodeMath")
    keep.operation, keep.inputs[0].default_value = "SUBTRACT", 1.0
    links.new(either.outputs[0], keep.inputs[1])
    links.new(gain.outputs[0], only.inputs[0])
    links.new(keep.outputs[0], only.inputs[1])
    links.new(only.outputs[0], mix.inputs[0])
    links.new(through.outputs[0], mix.inputs[1])
    links.new(shine.outputs[0], mix.inputs[2])
    last = mix.outputs[0]
    if haze:          # a formed tray is not quite clear: a little milk shows where its walls are
        milk, more = nodes.new("ShaderNodeBsdfDiffuse"), nodes.new("ShaderNodeMixShader")
        milk.inputs["Color"].default_value, more.inputs[0].default_value = (0.85, 0.88, 0.88, 1), haze
        links.new(last, more.inputs[1])
        links.new(milk.outputs[0], more.inputs[2])
        last = more.outputs[0]
    links.new(last, nodes["Material Output"].inputs["Surface"])
    return made


def block(name, ring, z0, z1, mat, bevel=0.0, holes=(), segments=3):
    """a solid of constant thickness with its edges rounded"""
    flat, faces = triangles(ring, holes)
    n = len(flat)
    points = [(x, y, z0) for x, y in flat] + [(x, y, z1) for x, y in flat]
    full = [f[::-1] for f in faces] + [[i + n for i in f] for f in faces]
    once = {}
    for f in faces:
        for a, b in zip(f, f[1:] + f[:1]):
            once[(a, b)] = once.get((a, b), 0) + 1
    full += [(a, b, b + n, a + n) for (a, b) in once if (b, a) not in once]
    out = thing(name, points, full, [mat])
    if bevel:
        m = out.modifiers.new("soft", "BEVEL")
        m.width, m.segments, m.limit_method = bevel * MM, segments, "ANGLE"
        out.data.polygons.foreach_set("use_smooth", [True] * len(out.data.polygons))
        out.modifiers.new("normals", "WEIGHTED_NORMAL")
    return out


def glaze(studio, name, colour, rough=0.1, speck=None, coat=0.6, shine=0.5):
    """fired glaze: glossy, a little uneven in tone and surface. The one white sky of the studio veils a deep colour; less `coat` and `shine` take the veil off"""
    made = studio.material(name, colour=colour, rough=rough, coat=coat, grain=0.18, grain_mm=3.0)
    nodes, links = made.node_tree.nodes, made.node_tree.links
    base = nodes["Principled BSDF"]
    base.inputs["Specular IOR Level"].default_value = shine
    where, noise, ramp = (nodes.new(f"ShaderNode{k}") for k in ("TexCoord", "TexNoise", "ValToRGB"))
    noise.inputs["Scale"].default_value, noise.inputs["Detail"].default_value = 1 / (14 * MM), 4
    tone, (dark, light) = studio.linear(colour), ramp.color_ramp.elements
    dark.position, light.position, dark.color, light.color = 0.3, 0.7, tuple(c * 0.86 for c in tone[:3]) + (1,), tone
    links.new(where.outputs["Object"], noise.inputs["Vector"])
    links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], base.inputs["Base Color"])
    if speck:
        fine, gate, mix = (nodes.new(f"ShaderNode{k}") for k in ("TexNoise", "ValToRGB", "Mix"))
        fine.inputs["Scale"].default_value, mix.data_type = 1 / (1.1 * MM), "RGBA"
        gate.color_ramp.elements[0].position, gate.color_ramp.elements[1].position = 0.68, 0.73
        mix.inputs[7].default_value = studio.linear(speck)
        links.new(where.outputs["Object"], fine.inputs["Vector"])
        links.new(fine.outputs["Fac"], gate.inputs["Fac"])
        links.new(gate.outputs["Color"], mix.inputs[0])
        links.new(ramp.outputs["Color"], mix.inputs[6])
        links.new(mix.outputs[2], base.inputs["Base Color"])
    return made


def sky_through(made):
    """glass that also lets the light of the sky reach what lies in it; without this the salt behind it turns grey"""
    nodes, links = made.node_tree.nodes, made.node_tree.links
    mix = next(n for n in nodes if n.type == "MIX_SHADER")
    ray = next(n for n in nodes if n.type == "LIGHT_PATH")
    either = nodes.new("ShaderNodeMath")
    either.operation = "MAXIMUM"
    links.new(ray.outputs["Is Shadow Ray"], either.inputs[0])
    links.new(ray.outputs["Is Diffuse Ray"], either.inputs[1])
    links.new(either.outputs[0], mix.inputs[0])
    return made
