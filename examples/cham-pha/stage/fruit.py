"""A long wedge of white guava for close pictures: green skin, wet flesh that lets light in, the soft middle with its seeds, and salt that sticks to it.

The wedge lies along x: the end that is dipped at 0, the stalk end at LONG. `studio` is the module stage, handed over by the maker.
"""
import random
from math import cos, pi, radians, sin

import bpy
from mathutils import Matrix, Vector, noise

import parts

LONG, WIDE, HALF = 62.0, 22.0, radians(36)          # length, radius of the fruit, half the angle of the wedge
STEPS, ACROSS, ROUND = 190, 84, 60


def girth(x):
    """radius of the fruit at x: fullest a little before the middle, closed at both ends"""
    u = min(1.0, max(0.0, x / LONG))
    t = (0.47 - u) / 0.47 if u < 0.47 else (u - 0.47) / 0.53
    return WIDE * (1 - t ** 2.5) ** 0.62


def station(i):
    """places along the wedge, closer together at its ends where it turns fast"""
    return LONG * (1 - cos(pi * i / STEPS)) / 2


def mixed(a, b, t):
    t = min(1.0, max(0.0, t))
    return tuple(p + (q - p) * t for p, q in zip(a, b))


def even(made):
    """light goes about as far in every colour; the studio's own setting is made for skin and turns white blue"""
    made.node_tree.nodes["Principled BSDF"].inputs["Subsurface Radius"].default_value = (1.0, 0.95, 0.85)
    return made


def wet(studio, name, rough, coat, deep, bump, bump_mm, **more):
    """a skin that carries its own colours, a film of juice on it and light inside it"""
    made = studio.material(name, colour="#ffffff", rough=rough, coat=coat, grain=bump, grain_mm=bump_mm, Subsurface_Weight=deep, Subsurface_Scale=0.035, **more)
    nodes, links = made.node_tree.nodes, made.node_tree.links
    base = nodes["Principled BSDF"]
    base.inputs["Coat Roughness"].default_value = 0.025
    base.inputs["Specular IOR Level"].default_value = 0.2
    # the juice is a film of its own with slow waves in it: it breaks the sun into small hard glints, where the flesh alone would only turn pale
    film, wave = nodes.new("ShaderNodeTexNoise"), nodes.new("ShaderNodeBump")
    film.inputs["Scale"].default_value, film.inputs["Detail"].default_value = 1 / (1.7 * parts.MM), 1.5
    wave.inputs["Strength"].default_value, wave.inputs["Distance"].default_value = 1.0, 0.4 * parts.MM
    base.inputs["Subsurface Radius"].default_value = (1.0, 0.95, 0.55)
    own = nodes.new("ShaderNodeVertexColor")
    own.layer_name = "tone"
    links.new(own.outputs["Color"], base.inputs["Base Color"])
    # juice does not lie evenly: some places shine, some are nearly dry
    where, cloud, ramp = nodes.new("ShaderNodeTexCoord"), nodes.new("ShaderNodeTexNoise"), nodes.new("ShaderNodeMapRange")
    cloud.inputs["Scale"].default_value, cloud.inputs["Detail"].default_value = 1 / (5.5 * parts.MM), 3
    ramp.inputs["From Min"].default_value, ramp.inputs["From Max"].default_value = 0.35, 0.65
    ramp.inputs["To Min"].default_value, ramp.inputs["To Max"].default_value = coat * 0.35, coat
    links.new(where.outputs["Object"], cloud.inputs["Vector"])
    links.new(where.outputs["Object"], film.inputs["Vector"])
    links.new(film.outputs["Fac"], wave.inputs["Height"])
    links.new(wave.outputs["Normal"], base.inputs["Coat Normal"])
    links.new(cloud.outputs["Fac"], ramp.inputs["Value"])
    links.new(ramp.outputs["Result"], base.inputs["Coat Weight"])
    return made


def painted(name, points, faces, mat, tones):
    out = parts.thing(name, points, faces, [mat], smooth=True)
    layer = out.data.color_attributes.new("tone", "FLOAT_COLOR", "POINT")
    for i, t in enumerate(tones):
        layer.data[i].color = (*t, 1)
    return out


def middle(x, r):
    """how deep a place lies in the soft middle: 1 inside, 0 in the firm flesh"""
    u, v = (x - LONG * 0.5) / (LONG * 0.33), r / (WIDE * 0.50)
    d = (u * u + v * v) ** 0.5 + 0.07 * noise.noise(Vector((x / 5, r / 5, 4.2)))
    return min(1.0, max(0.0, (1.0 - d) / 0.09))


def face(studio, side, flesh):
    """one cut face, from the inner edge to the skin"""
    lin = lambda c: studio.linear(c)[:3]
    skin, under, firm, heart, pulp = (lin(c) for c in ("#76a033", "#b4cb68", "#d6dfa4", "#e5e2bd", "#e3d195"))
    points, tones = [], []
    a = HALF * side
    for i in range(STEPS + 1):
        x = station(i)
        full = girth(x)
        for j in range(ACROSS + 1):
            r = full * (0.05 + 0.95 * j / ACROSS)
            soft = middle(x, r)
            lift = 0.10 * noise.noise(Vector((x / 2.2, r / 2.2, side * 3.0))) + soft * 0.32 * noise.noise(Vector((x / 1.3, r / 1.3, side * 5.0))) - 0.35 * soft
            lift *= min(1.0, (full - r) / 1.2, (r - full * 0.05) / 1.5)
            points.append((x, r * sin(a) + lift * side * cos(a), -r * cos(a) + lift * sin(abs(a))))
            deep = full - r + 0.35 * noise.noise(Vector((x / 3, r / 9, 1.0)))
            tone = mixed(skin, under, deep / 1.3) if deep < 1.3 else mixed(under, firm, (deep - 1.3) / 2.6) if deep < 3.9 else mixed(firm, heart, (deep - 3.9) / 6)
            tone = mixed(tone, pulp, soft * (0.75 + 0.35 * noise.noise(Vector((x / 2, r / 2, 9.0)))))
            k = 1 + 0.07 * noise.noise(Vector((x / 1.1, r / 6, 2.0))) + 0.05 * noise.noise(Vector((x / 0.7, r / 0.7, 6.0)))          # fibres that run to the skin, and grit
            tones.append(tuple(min(1.0, c * k) for c in tone))
    n = ACROSS + 1
    faces = [(i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j) for i in range(STEPS) for j in range(ACROSS)]
    if side > 0:
        faces = [f[::-1] for f in faces]
    return painted("guava face", points, faces, flesh, tones)


def guava(studio, seed=5):
    """the parts of one wedge, all in the wedge's own place"""
    rng = random.Random(seed)
    lin = lambda c: studio.linear(c)[:3]
    flesh = wet(studio, "wet guava", 0.5, 1.0, 0.42, 0.55, 1.1)
    peel = wet(studio, "guava skin", 0.36, 0.55, 0.12, 0.8, 1.7)
    made = [face(studio, side, flesh) for side in (-1, 1)]
    # the narrow strip along the inner edge, where the knife met
    points, tones = [], []
    for i in range(STEPS + 1):
        x = station(i)
        for a in (-HALF, HALF):
            r = girth(x) * 0.05
            points.append((x, r * sin(a), -r * cos(a)))
            tones.append(lin("#f3ecc8"))
    made.append(painted("guava edge", points, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2)[::-1] for i in range(STEPS)], flesh, tones))
    points, tones = [], []
    deep, pale = lin("#6f9f33"), lin("#a5c75a")
    for i in range(STEPS + 1):
        x = station(i)
        for j in range(ROUND + 1):
            a = HALF * (2 * j / ROUND - 1)
            near = min(j, ROUND - j) / ROUND
            r = girth(x) + (0.55 * noise.noise(Vector((x / 7, a * 5, 0.5))) + 0.16 * noise.noise(Vector((x / 1.9, a * 16, 7.0)))) * min(1.0, near * 12)
            points.append((x, r * sin(a), -r * cos(a)))
            t = 0.5 + 0.7 * noise.noise(Vector((x / 11, a * 3, 3.3))) + 0.35 * noise.noise(Vector((x / 1.2, a * 22, 8.0)))
            tones.append(mixed(deep, pale, t))
    n = ROUND + 1
    made.append(painted("guava skin", points, [(i * n + j, (i + 1) * n + j, (i + 1) * n + j + 1, i * n + j + 1)[::-1] for i in range(STEPS) for j in range(ROUND)], peel, tones))
    # seeds sit in the soft middle, sunk to about half
    hard = even(studio.material("guava seed", colour="#ecd9a2", rough=0.3, coat=0.7, Subsurface_Weight=0.3, Subsurface_Scale=0.01))
    seeds = [_pip(rng, hard) for _ in range(6)]
    for side in (-1, 1):
        placed = []
        for _ in range(900):
            x, r = rng.uniform(LONG * 0.18, LONG * 0.82), rng.uniform(1.8, WIDE * 0.5)
            if middle(x, r) < 0.9 or any((x - u) ** 2 + (r - v) ** 2 < 2.75 ** 2 for u, v in placed):
                continue
            placed.append((x, r))
            if rng.random() < 0.25:
                continue
            a = HALF * side
            up = Vector((0, side * cos(a), sin(abs(a))))
            place = Vector((x, r * sin(a), -r * cos(a))) - up * rng.uniform(0.2, 0.75)
            made.append(_set(rng.choice(seeds), place, up, rng, rng.uniform(0.85, 1.15), lean=0.5))
    return made


def _pip(rng, mat):
    """one guava seed: a small hard bean with blunt corners"""
    long, wide, thick = rng.uniform(2.2, 2.7) / 2, rng.uniform(1.6, 1.9) / 2, rng.uniform(1.1, 1.4) / 2
    mesh = parts.thing("pip", [(long * sin(v) * cos(u) * (1 + 0.12 * cos(3 * u + 1)), wide * sin(v) * sin(u), thick * cos(v)) for v in (pi * k / 10 for k in range(11)) for u in (2 * pi * q / 16 for q in range(16))],
                       [(k * 16 + q, (k + 1) * 16 + q, (k + 1) * 16 + (q + 1) % 16, k * 16 + (q + 1) % 16) for k in range(10) for q in range(16)], [mat], smooth=True)
    data = mesh.data
    bpy.data.objects.remove(mesh)
    return data


def _set(mesh, place, up, rng, size, lean=0.3):
    """an object with its flat side on a surface that looks along `up`"""
    out = bpy.data.objects.new(mesh.name, mesh)
    bpy.context.collection.objects.link(out)
    turn = Vector((0, 0, 1)).rotation_difference(up).to_matrix().to_4x4()
    own = Matrix.Rotation(rng.uniform(0, 2 * pi), 4, "Z") @ Matrix.Rotation(rng.uniform(-lean, lean), 4, "X")
    out.matrix_world = Matrix.Translation(Vector(place) * parts.MM) @ turn @ own @ Matrix.Scale(size, 4)
    return out


def surfaces():
    """(place, way it looks) of a random spot on the wedge: used for salt and for beads of juice"""
    def cut(x, share, side):
        a, r = HALF * side, girth(x) * (0.05 + 0.95 * share)
        return Vector((x, r * sin(a), -r * cos(a))), Vector((0, side * cos(a), sin(abs(a))))

    def skin(x, share):
        a, r = HALF * (2 * share - 1), girth(x)
        slope = (girth(x + 0.3) - girth(x - 0.3)) / 0.6
        return Vector((x, r * sin(a), -r * cos(a))), Vector((-slope, sin(a), -cos(a))).normalized()
    return cut, skin


def spots():
    """places on the skin and along both of its edges, to see where the wedge touches something"""
    _, skin = surfaces()
    return [skin(LONG * i / 60, j / 12)[0] for i in range(1, 60) for j in range(13)] + [Vector((LONG * i / 30, 0, 0)) for i in range(31)]


def dipped(salt, over, rng, reach, per_mm2=1.6):
    """salt held by the wet end. `over` tells how far a place of the wedge stands above the salt: thick at the foot, single grains at the end of `reach`"""
    cut, skin = surfaces()
    made = []
    for kind in (-1, 1, 0):
        wide = 2 * HALF * WIDE if kind == 0 else WIDE
        for _ in range(int(LONG * wide * per_mm2 * 1.5)):
            x, share = LONG * rng.random(), rng.random()
            place, up = skin(x, share) if kind == 0 else cut(x, share, kind)
            high = over(place)
            if high < -2.5 or rng.random() > girth(x) / WIDE:
                continue
            edge = reach * (0.8 + 0.75 * noise.noise(Vector((place.x / 7, place.z / 7, kind * 3.0))))
            keep = 1.0 if high < edge * 0.35 else max(0.0, 1 - (high - edge * 0.35) / (edge * 0.8)) ** 2
            if rng.random() > keep:
                continue
            fine = rng.random() < 0.35 + high / reach * 0.5
            made.append(salt.stick(place + up * rng.uniform(0.05, 0.35 if fine else 0.7), up, fine or high > reach * 0.25, plain=high > reach * 0.45))
            if keep > 0.8 and rng.random() < 0.5:          # near the salt the grains lie on each other
                made.append(salt.stick(place + up * rng.uniform(0.7, 1.4), up, fine))
    return made


def beads(studio, count, rng, low, sides=(-1, 1)):
    """small beads of juice on the cut faces, above the salt: clear drops that let the sun through to the flesh and carry its glint"""
    juice = studio.material("juice", colour="#ffffff", rough=0.0, Transmission_Weight=1.0, IOR=1.33)
    nodes, links = juice.node_tree.nodes, juice.node_tree.links
    ray, clear, mix = (nodes.new(f"ShaderNode{k}") for k in ("LightPath", "BsdfTransparent", "MixShader"))
    links.new(ray.outputs["Is Shadow Ray"], mix.inputs[0])
    links.new(nodes["Principled BSDF"].outputs[0], mix.inputs[1])
    links.new(clear.outputs[0], mix.inputs[2])
    links.new(mix.outputs[0], nodes["Material Output"].inputs["Surface"])
    n, m = 20, 7
    points = [(sin(pi / 2 * k / m) * cos(2 * pi * q / n), sin(pi / 2 * k / m) * sin(2 * pi * q / n), 0.5 * cos(pi / 2 * k / m)) for k in range(1, m + 1) for q in range(n)] + [(0, 0, 0.5)]
    faces = [(k * n + q, (k + 1) * n + q, (k + 1) * n + (q + 1) % n, k * n + (q + 1) % n) for k in range(m - 1) for q in range(n)] + [(m * n, q, (q + 1) % n) for q in range(n)]
    one = parts.thing("bead", points, faces, [juice], smooth=True)
    mesh = one.data
    bpy.data.objects.remove(one)
    cut, _ = surfaces()
    made = []
    for _ in range(count):
        place, up = cut(rng.uniform(low, LONG * 0.95), rng.uniform(0.35, 0.8), rng.choice(sides))
        made.append(_set(mesh, place - up * 0.12, up, rng, rng.uniform(0.3, 1.0) ** 1.6 * 1.15, lean=0))
    return made
