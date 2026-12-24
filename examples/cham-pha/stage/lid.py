"""The lid of the bowl drawn as fired stoneware: one skin, satin glaze that thins on the lip and pools in the bend of the well, bare clay where it
touches the glass and on its foot. `studio` is handed over by the maker."""
from math import atan2, cos, exp, floor, pi, sin

from mathutils import Matrix, Vector, noise

import parts

RED, CREAM, CLAY = ("#c22b1a", "#c98a5c", "#96180d"), ("#f2e8d5", "#c0905f", "#eadcc0"), "#cfb08a"          # full glaze, thin glaze, pooled glaze


def fired(studio, name, tones, rough):
    """satin glaze: the skin says how thick it lies (0 thin, 0.5 even, 1 pooled); it is never quite even in tone, gloss or surface"""
    made = studio.material(name, colour=tones[0], rough=rough, coat=0.0, grain=0.10, grain_mm=0.9)
    nodes, links = made.node_tree.nodes, made.node_tree.links
    base = nodes["Principled BSDF"]
    base.inputs["Specular IOR Level"].default_value = 0.5
    thick, where, cloud, add, ramp = (nodes.new(f"ShaderNode{k}") for k in ("Attribute", "TexCoord", "TexNoise", "Math", "ValToRGB"))
    thick.attribute_name = "glaze"
    cloud.inputs["Scale"].default_value, cloud.inputs["Detail"].default_value = 1 / (11 * parts.MM), 5
    scale = nodes.new("ShaderNodeMapRange")
    scale.inputs["To Min"].default_value, scale.inputs["To Max"].default_value = -0.16, 0.16
    scale.inputs["From Min"].default_value, scale.inputs["From Max"].default_value = 0.3, 0.7
    links.new(where.outputs["Object"], cloud.inputs["Vector"])
    links.new(cloud.outputs["Fac"], scale.inputs["Value"])
    links.new(thick.outputs["Fac"], add.inputs[0])
    links.new(scale.outputs["Result"], add.inputs[1])
    marks = ramp.color_ramp.elements
    marks[0].position, marks[1].position = 0.0, 0.95
    middle = marks.new(0.30)
    for mark, tone in zip(ramp.color_ramp.elements, (tones[1], tones[0], tones[2])):
        mark.color = studio.linear(tone)
    middle.position = 0.30
    links.new(add.outputs[0], ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], base.inputs["Base Color"])
    slow, wave, fine = nodes.new("ShaderNodeTexNoise"), nodes.new("ShaderNodeBump"), next(n for n in nodes if n.type == "BUMP")
    slow.inputs["Scale"].default_value, slow.inputs["Detail"].default_value = 1 / (6.5 * parts.MM), 2
    wave.inputs["Strength"].default_value, wave.inputs["Distance"].default_value = 0.55, 0.35 * parts.MM
    links.new(where.outputs["Object"], slow.inputs["Vector"])
    links.new(slow.outputs["Fac"], wave.inputs["Height"])
    links.new(wave.outputs["Normal"], fine.inputs["Normal"])
    gloss = nodes.new("ShaderNodeMapRange")
    gloss.inputs["To Min"].default_value, gloss.inputs["To Max"].default_value = rough + 0.2, rough - 0.05
    links.new(add.outputs[0], gloss.inputs["Value"])
    links.new(gloss.outputs["Result"], base.inputs["Roughness"])
    return made


def bare(studio):
    """unglazed fired clay: dry, a little sandy"""
    made = parts.glaze(studio, "bare clay", CLAY, rough=0.92, coat=0.0, shine=0.15)
    nodes = made.node_tree.nodes
    bump = next(n for n in nodes if n.type == "BUMP")
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = 0.7, 0.09 * parts.MM
    return made


def uneven(k, steps, z):
    """what the hand and the fire leave: the lip is not quite level and the outline not quite true"""
    a = 2 * pi * k / steps
    p = Vector((cos(a) * 1.3, sin(a) * 1.3, 0))
    return 0.35 * noise.noise(p + Vector((0, 0, z / 30 + 4))) + 0.12 * noise.noise(p * 3.1 + Vector((0, 0, 9))), 0.42 * noise.noise(p + Vector((5, 1, 2)))


def piece(studio, g):
    """the lid, standing on its foot with the middle of the glass's mouth at 0, 0: cream in the well, red outside, bare clay on the ledge and the foot"""
    steps, top, ledge = len(g["lip"]), g["top"], g["ledge"]
    mats = [fired(studio, "red glaze", RED, 0.21), fired(studio, "cream glaze", CREAM, 0.2), bare(studio)]
    rows = []          # height, radii, thickness of the glaze, material

    def lay(z, radii, thick, mat):
        rows.append((z, radii, thick, mat))
    foot = g["foot"]
    for z, r in ((g["hollow"], 1.0), (g["hollow"], foot - 5.2), (g["hollow"] - 0.5, foot - 4.2), (0.35, foot - 3.7), (0.0, foot - 3.2), (0.0, foot - 0.9), (0.3, foot - 0.25)):
        lay(z, [r] * steps, 0.5, 2)
    for z, radii in g["outer"][::-1]:          # up the body, out under the ledge, up the lip
        on_ledge = abs(z - ledge) < 0.5
        low = z < 4.2
        lay(z, radii, 0.12 if abs(z - ledge) < 1.0 or low else 0.45, 2 if on_ledge or low else 0)
    lip, wall, high = g["lip"], g["wall"], top - 1.4
    for n in range(1, 12):          # the lip is a soft half round, thinnest in glaze on its crown
        a = pi * n / 12
        lay(high + 1.4 * sin(a), [r - wall / 2 + (wall / 2) * cos(a) for r in lip], 0.06 + 0.40 * abs(cos(a)) ** 1.2, 0 if n < 8 else 1)
    count = len(g["inner"])
    for n, (z, radii) in enumerate(g["inner"]):
        s = 1 - n / (count - 1)
        lay(z, radii, 0.46 + 0.42 * exp(-((s - 0.42) / 0.13) ** 2) - 0.20 * exp(-(n / 1.2) ** 2), 1)
    points, thick = [], []
    for z, radii, t, _ in rows:
        for k, r in enumerate(radii):
            out, up = uneven(k, steps, z)
            a, rise = 2 * pi * k / steps, max(0.0, (z - ledge) / (top - ledge))
            points.append(((r + out) * cos(a), (r + out) * sin(a), z + up * rise))
            thick.append(t)
    faces, index = [], []
    for n in range(len(rows) - 1):
        for k in range(steps):
            faces.append((n * steps + k, n * steps + (k + 1) % steps, (n + 1) * steps + (k + 1) % steps, (n + 1) * steps + k))
            mat = rows[n + 1][3]
            z = (rows[n][0] + rows[n + 1][0]) / 2
            if mat == 0 and ledge < z < ledge + 2.6:          # where the brush stopped: a line that wanders a little over the ledge
                mat = 2 if z < ledge + 1.0 + 0.55 * noise.noise(Vector((cos(2 * pi * k / steps) * 3, sin(2 * pi * k / steps) * 3, 1))) else 0
            index.append(mat)
    faces += [tuple(range(steps))[::-1], tuple(range((len(rows) - 1) * steps, len(rows) * steps))]
    index += [2, 1]
    made = parts.thing("lid", points, faces, mats, index=index, smooth=True)
    made.data.attributes.new("glaze", "FLOAT", "POINT").data.foreach_set("value", thick)
    return made


def ground(g):
    """height of the well at a place, in the lid's own place"""
    rows, steps = sorted((sum(r) / len(r), z, r) for z, r in g["inner"]), len(g["lip"])

    def at(x, y):
        far, k = (x * x + y * y) ** 0.5, floor(atan2(y, x) / (2 * pi) * steps) % steps
        before = (0.0, g["floor"])
        for _, z, radii in rows:
            if far <= radii[k]:
                r, low = before
                return low + (z - low) * (far - r) / max(1e-6, radii[k] - r)
            before = (radii[k], z)
        return g["top"]
    return at


def helping(salt, low, floor, size, move, at=(0, 0), dip=None):
    """a loose heap of salt on a glazed ground: `low` is the ground as a height, `floor` its level under the heap, `size` how high and how wide it is. Returns its surface"""
    h, wide = size

    def high(x, y):
        u, v = x - at[0], y - at[1]
        r = (u * u + v * v) ** 0.5 / (1 + 0.24 * noise.noise(Vector((u / 24, v / 24, 6.1))) + 0.10 * noise.noise(Vector((u / 7, v / 7, 2.6))))
        hill = h * max(0.0, 1 - (r / (wide * 1.12)) ** 2) ** 1.25 if r < wide * 1.12 else -2.0
        z = floor + hill + 0.85 * noise.noise(Vector((x / 6.5, y / 6.5, 0.4))) + 0.45 * noise.noise(Vector((x / 2.3, y / 2.3, 3.1)))
        return z + dip(x, y) if dip else z
    reach = wide * 1.25
    salt.mound(move, low, high, (at[0] - reach, at[1] - reach, at[0] + reach, at[1] + reach))
    return high


def serve(salt, g, move, part=1.0, at=(0, 0), dip=None):
    """a helping of salt in the well; `part` of the 15 g, `at` where its middle lies. Returns its surface"""
    h, wide = g["mound"]
    return helping(salt, ground(g), g["floor"], (h * part ** 0.45, wide * part ** 0.28), move, at, dip)


def seat(g, height):
    """the lid on the glass"""
    return Matrix.Translation(Vector((*g["at"], height - g["ledge"] + 0.05)) * parts.MM)
