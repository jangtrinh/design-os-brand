"""A long wedge of white guava for close pictures: mottled green skin, grainy flesh, a wet ring of pulp with small seeds half sunk in it, and salt that sticks.

The wedge lies along x: the end that is dipped at 0, the stalk end at LONG. `studio` is the module stage, handed over by the maker.
"""
import random
from math import cos, exp, pi, radians, sin

import bpy
from mathutils import Matrix, Vector, noise

import parts

LONG, WIDE, HALF = 62.0, 22.0, radians(36)          # length, radius of the fruit, half the angle of the wedge
STEPS, ACROSS, ROUND = 330, 132, 60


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
    made = studio.material(name, colour="#ffffff", rough=rough, coat=coat, grain=bump, grain_mm=bump_mm, Subsurface_Weight=deep, Subsurface_Scale=0.012, **more)
    nodes, links = made.node_tree.nodes, made.node_tree.links
    base = nodes["Principled BSDF"]
    base.inputs["Coat Roughness"].default_value = 0.10
    base.inputs["Specular IOR Level"].default_value = 0.2
    # the juice is a film of its own with slow waves in it: it breaks the sun into small hard glints, where the flesh alone would only turn pale
    film, wave = nodes.new("ShaderNodeTexNoise"), nodes.new("ShaderNodeBump")
    film.inputs["Scale"].default_value, film.inputs["Detail"].default_value = 1 / (1.7 * parts.MM), 1.5
    wave.inputs["Strength"].default_value, wave.inputs["Distance"].default_value = 1.0, 0.6 * parts.MM
    base.inputs["Subsurface Radius"].default_value = (1.0, 0.95, 0.55)
    own = nodes.new("ShaderNodeVertexColor")
    own.layer_name = "tone"
    links.new(own.outputs["Color"], base.inputs["Base Color"])
    # juice does not lie evenly: the pulp shines, the firm flesh is nearly dry
    where, cloud, ramp = nodes.new("ShaderNodeTexCoord"), nodes.new("ShaderNodeTexNoise"), nodes.new("ShaderNodeMapRange")
    cloud.inputs["Scale"].default_value, cloud.inputs["Detail"].default_value = 1 / (5.5 * parts.MM), 3
    ramp.inputs["From Min"].default_value, ramp.inputs["From Max"].default_value = 0.35, 0.65
    ramp.inputs["To Min"].default_value, ramp.inputs["To Max"].default_value = coat * 0.35, coat
    links.new(where.outputs["Object"], cloud.inputs["Vector"])
    links.new(where.outputs["Object"], film.inputs["Vector"])
    links.new(film.outputs["Fac"], wave.inputs["Height"])
    links.new(wave.outputs["Normal"], base.inputs["Coat Normal"])
    links.new(cloud.outputs["Fac"], ramp.inputs["Value"])
    share, much = nodes.new("ShaderNodeAttribute"), nodes.new("ShaderNodeMath")
    share.attribute_name, much.operation = "wet", "MULTIPLY"
    links.new(ramp.outputs["Result"], much.inputs[0])
    links.new(share.outputs["Fac"], much.inputs[1])
    links.new(much.outputs[0], base.inputs["Coat Weight"])
    return made


def dry(studio, name):
    """guava skin: matt, with fine pores and a faint bloom; it carries its own colours"""
    made = studio.material(name, colour="#ffffff", rough=0.62, coat=0.0, grain=1.0, grain_mm=0.42, Subsurface_Weight=0.05, Subsurface_Scale=0.01)
    nodes, links = made.node_tree.nodes, made.node_tree.links
    base, own = nodes["Principled BSDF"], nodes.new("ShaderNodeVertexColor")
    base.inputs["Specular IOR Level"].default_value = 0.28
    base.inputs["Sheen Weight"].default_value, base.inputs["Sheen Roughness"].default_value = 0.08, 0.6
    own.layer_name = "tone"
    where, pore, gate, mix = (nodes.new(f"ShaderNode{k}") for k in ("TexCoord", "TexVoronoi", "ValToRGB", "Mix"))
    pore.inputs["Scale"].default_value = 1 / (1.15 * parts.MM)
    low, high = gate.color_ramp.elements
    low.position, high.position, low.color, high.color = 0.08, 0.26, (1, 1, 1, 1), (0, 0, 0, 1)
    mix.data_type = "RGBA"
    mix.inputs[7].default_value = studio.linear("#b9cf7c")
    links.new(where.outputs["Object"], pore.inputs["Vector"])
    links.new(pore.outputs["Distance"], gate.inputs["Fac"])
    links.new(gate.outputs["Color"], mix.inputs[0])
    links.new(own.outputs["Color"], mix.inputs[6])
    links.new(mix.outputs[2], base.inputs["Base Color"])
    return made


def painted(name, points, faces, mat, tones, wet=None):
    out = parts.thing(name, points, faces, [mat], smooth=True)
    out.data.attributes.new("wet", "FLOAT", "POINT").data.foreach_set("value", wet or [0.4] * len(points))
    layer = out.data.color_attributes.new("tone", "FLOAT_COLOR", "POINT")
    for i, t in enumerate(tones):
        layer.data[i].color = (*t, 1)
    return out


def bell(t):
    return exp(-t * t)


def middle(x, r):
    """how far a place lies from the centre of the soft part: 0 there, 1 where the firm flesh begins"""
    u, v = (x - LONG * 0.5) / (LONG * 0.36), r / (WIDE * 0.56)
    return (u * u + v * v) ** 0.5 + 0.09 * noise.noise(Vector((x / 6, r / 6, 4.2))) + 0.03 * noise.noise(Vector((x / 1.6, r / 1.6, 1.2)))


def ringed(d):
    """how much of a place is wet pulp: a ring with a firmer heart inside it"""
    ease = lambda t: (lambda k: k * k * (3 - 2 * k))(min(1.0, max(0.0, t)))
    return ease((1.02 - d) / 0.16) * (0.35 + 0.65 * ease((d - 0.30) / 0.22))


def sown(rng):
    """where the seeds of one cut face lie, how big each is and how deep it sits: crowded in some places, missing in others"""
    out = []
    for _ in range(2600):
        x, r = rng.uniform(LONG * 0.12, LONG * 0.88), rng.uniform(1.6, WIDE * 0.62)
        d = middle(x, r)
        crowd = 0.5 + 1.1 * noise.noise(Vector((x / 5.5, r / 5.5, 7.7)))
        if not 0.40 < d < 0.93 or rng.random() > crowd * (1 - abs(d - 0.70) / 0.32):
            continue
        size = 0.40 + 0.42 * rng.random() ** 1.7
        if any((x - u) ** 2 + (r - v) ** 2 < ((0.85 + 0.5 * rng.random()) * (size + s)) ** 2 for u, v, s, _ in out):
            continue
        out.append((x, r, size, rng.uniform(-0.10, 0.32)))
    return out


def face(studio, side, flesh, seeds):
    """one cut face, from the inner edge to the skin; the pulp stands up a little round every seed"""
    lin = lambda c: studio.linear(c)[:3]
    line, under, firm, heart, pulp, juice = (lin(c) for c in ("#54752c", "#c3cf92", "#e3e0bf", "#e6dfbd", "#d6c084", "#b79a57"))
    points, tones, wetness = [], [], []
    a = HALF * side
    near = {}
    for seed in seeds:
        for i in (-1, 0, 1):
            for k in (-1, 0, 1):
                near.setdefault((int(seed[0] // 3) + i, int(seed[1] // 3) + k), []).append(seed)
    for i in range(STEPS + 1):
        x = station(i)
        full = girth(x)
        for j in range(ACROSS + 1):
            r = full * (0.05 + 0.95 * j / ACROSS)
            soft = ringed(middle(x, r))
            lift = 0.42 * noise.noise(Vector((x / 9.5, r / 15, side * 3.0))) + 0.16 * noise.noise(Vector((x / 3.4, r / 9, side * 7.0)))          # the knife was pulled by hand
            lift += (0.05 + 0.03 * soft) * noise.noise(Vector((x / 0.75, r / 0.75, side * 5.0))) + soft * (0.26 * noise.noise(Vector((x / 1.9, r / 1.9, side * 5.0))) - 0.42)
            halo = 0.0
            for u, v, size, deep_ in near.get((int(x // 3), int(r // 3)), ()):
                gap = ((x - u) ** 2 + (r - v) ** 2) ** 0.5 - 1.05 * size
                lift += 0.26 * size * bell(gap / 0.40)
                halo = max(halo, bell(gap / 0.38) if gap > 0 else 1.0)
            lift *= min(1.0, (full - r) / 1.2, (r - full * 0.05) / 1.5)
            points.append((x, r * sin(a) + lift * side * cos(a), -r * cos(a) + lift * sin(abs(a))))
            deep = full - r + 0.22 * noise.noise(Vector((x / 2.2, r / 9, 1.0)))
            tone = line if deep < 0.30 else mixed(line, under, (deep - 0.30) / 0.45) if deep < 0.75 else mixed(under, firm, (deep - 0.75) / 3.4) if deep < 4.15 else mixed(firm, heart, (deep - 4.15) / 6)
            tone = mixed(tone, pulp, soft * (0.62 + 0.5 * noise.noise(Vector((x / 2, r / 2, 9.0)))))
            tone = mixed(tone, juice, halo * 0.50)
            k = 1 + 0.09 * noise.noise(Vector((x / 1.1, r / 6, 2.0))) + 0.15 * noise.noise(Vector((x / 0.55, r / 0.55, 6.0)))          # fibres that run to the skin, and grit
            tones.append(tuple(min(1.0, c * k) for c in tone))
            wetness.append(min(1.0, 0.16 + 0.6 * soft + 0.4 * halo))
    n = ACROSS + 1
    faces = [(i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j) for i in range(STEPS) for j in range(ACROSS)]
    if side > 0:
        faces = [f[::-1] for f in faces]
    return painted("guava face", points, faces, flesh, tones, wetness)


def guava(studio, seed=5):
    """the parts of one wedge, all in the wedge's own place"""
    rng = random.Random(seed)
    lin = lambda c: studio.linear(c)[:3]
    flesh = wet(studio, "wet guava", 0.62, 1.0, 0.10, 1.0, 0.45)
    peel = dry(studio, "guava skin")
    beds = {side: sown(rng) for side in (-1, 1)}
    made = [face(studio, side, flesh, beds[side]) for side in (-1, 1)]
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
    deep, pale = lin("#6c8c39"), lin("#aebf70")
    for i in range(STEPS + 1):
        x = station(i)
        for j in range(ROUND + 1):
            a = HALF * (2 * j / ROUND - 1)
            near = min(j, ROUND - j) / ROUND
            r = girth(x) + (0.55 * noise.noise(Vector((x / 7, a * 5, 0.5))) + 0.16 * noise.noise(Vector((x / 1.9, a * 16, 7.0)))) * min(1.0, near * 12)
            points.append((x, r * sin(a), -r * cos(a)))
            t = 0.5 + 0.6 * noise.noise(Vector((x / 11, a * 3, 3.3))) + 0.45 * noise.noise(Vector((x / 2.6, a * 9, 5.1))) + 0.55 * noise.noise(Vector((x / 0.9, a * 26, 8.0)))
            tones.append(mixed(deep, pale, t))
    n = ROUND + 1
    made.append(painted("guava skin", points, [(i * n + j, (i + 1) * n + j, (i + 1) * n + j + 1, i * n + j + 1)[::-1] for i in range(STEPS) for j in range(ROUND)], peel, tones))
    # each seed sits in its own bed in the pulp, sunk to about half
    hard = [even(studio.material(f"guava seed {c}", colour=c, rough=0.42, coat=0.35, Subsurface_Weight=0.2, Subsurface_Scale=0.008)) for c in ("#d8c08a", "#c9ab6c", "#b8965a")]
    seeds = [_pip(rng, hard[n % 3]) for n in range(9)]
    for side, bed in beds.items():
        a = HALF * side
        up = Vector((0, side * cos(a), sin(abs(a))))
        for x, r, size, sunk in bed:
            made.append(_set(rng.choice(seeds), Vector((x, r * sin(a), -r * cos(a))) - up * (0.42 + sunk * size), up, rng, size, lean=0.5))
    return made


def _pip(rng, mat):
    """one guava seed: a small hard bean with blunt corners"""
    long, wide, thick = rng.uniform(2.2, 2.8) / 2, rng.uniform(1.3, 1.8) / 2, rng.uniform(1.1, 1.4) / 2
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
