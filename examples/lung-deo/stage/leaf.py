"""Lưng Đèo's tea leaf, dry and opened. tra.py and sachet.py both use it. Sizes are millimetres.

A leaf is a real blade: it has a width that runs from the stalk to a point, it is bent across that width (rolled tight when dry,
half open when wet) and carried along a curved, twisting middle line.
"""
import random
from math import cos, exp, pi, sin

import bpy
from mathutils import Matrix, Vector, noise

MM = 0.01


class Mesh:
    """Collects verts with one colour each, then becomes one Blender mesh."""

    def __init__(self):
        self.v, self.c, self.f, self.m = [], [], [], []

    def grid(self, rows, colours, mat=0, closed=False):
        start, wide = len(self.v), len(rows[0])
        for r, c in zip(rows, colours):
            self.v += r
            self.c += c
        for n in range(len(rows) - 1):
            for k in range(wide if closed else wide - 1):
                a, b = start + n * wide + k, start + n * wide + (k + 1) % wide
                self.f.append((a, b, b + wide, a + wide))
                self.m.append(mat)

    def tri(self, points, colour, mat=0):
        start = len(self.v)
        self.v += points
        self.c += [colour] * len(points)
        self.f.append(tuple(range(start, start + len(points))))
        self.m.append(mat)

    def build(self, name, mats):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata([tuple(p * MM) for p in self.v], [], self.f)
        mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
        tone = mesh.attributes.new("tone", "FLOAT_COLOR", "POINT")
        tone.data.foreach_set("color", [x for c in self.c for x in (*c, 1.0)])
        for mat in mats:
            mesh.materials.append(mat)
        mesh.polygons.foreach_set("material_index", self.m)
        mesh.update()
        return mesh


def lin(colour):
    return tuple(((int(colour[i:i + 2], 16) / 255 + 0.055) / 1.055) ** 2.4 for i in (1, 3, 5))


def mix(a, b, t):
    t = min(1.0, max(0.0, t))
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def nz(x, y, z):
    return noise.noise(Vector((x, y, z)))


def path(steps, long, bend, start=Vector((1, 0, 0))):
    """A middle line of length `long`. `bend(t)` gives the curving per mm about the two cross axes and the twist per mm.
    Returns (point, tangent, side, up) for each step."""
    here, t, n = Vector((0, 0, 0)), start.normalized(), start.orthogonal().normalized()
    out, ds = [], long / steps
    for i in range(steps + 1):
        b = t.cross(n)
        out.append((here.copy(), t.copy(), n.copy(), b.copy()))
        k1, k2, tw = bend(i / steps)
        turn = Matrix.Rotation(k1 * ds, 3, b) @ Matrix.Rotation(k2 * ds, 3, n)
        t = (turn @ t).normalized()
        n = turn @ (Matrix.Rotation(tw * ds, 3, t) @ n)
        n = (n - t * n.dot(t)).normalized()
        here = here + t * ds
    return out


def tube(m, line, radius, colour, mat=0, sides=7):
    """A stalk or a midrib: a round thread along a line."""
    rows, tones = [], []
    for i, (p, t, n, b) in enumerate(line):
        u = i / (len(line) - 1)
        rows.append([p + (n * cos(2 * pi * k / sides) + b * sin(2 * pi * k / sides)) * radius(u) for k in range(sides)])
        tones.append([colour(u)] * sides)
    m.grid(rows, tones, mat, closed=True)


def wiggle(rng, hook=True):
    """How a dry strip curves: a lazy wave, a second smaller one, and often a hook at one end."""
    a1, a2, a3 = rng.uniform(-0.22, 0.22), rng.uniform(-0.2, 0.2), rng.uniform(-0.12, 0.12)
    f1, f2 = rng.uniform(0.7, 2.2), rng.uniform(1.5, 3.5)
    p1, p2 = rng.uniform(0, 6.3), rng.uniform(0, 6.3)
    hk = rng.uniform(0.25, 0.65) * rng.choice((-1, 1)) if hook and rng.random() < 0.65 else 0.0
    twist = rng.uniform(0.15, 0.55) * rng.choice((-1, 1))

    def bend(t):
        k1 = 1.35 * (a1 + a2 * sin(2 * pi * f1 * t + p1)) + 1.5 * hk * max(0.0, (t - 0.62) / 0.38)
        k2 = 1.2 * (a3 + a2 * 0.7 * sin(2 * pi * f2 * t + p2))
        return (k1 + 0.42 * nz(t * 9, p1, 1.0), k2 + 0.36 * nz(t * 11, p2, 3.0), twist * (1 + nz(t * 4, p1, p2)))
    return bend


def strand(m, line, radius, seed, colour, cross=34, blunt=False, smooth=1.0):
    """A blade rolled tight and dried: a dense twisted cord. Its folds are deep grooves that wind round it, it is pinched and
    swollen unevenly, and here and there the edge of the leaf stands out as a torn flap."""
    rng = random.Random(seed)
    rows, tones, steps = [], [], len(line) - 1
    long = line_length(line)
    folds, spin = rng.choice((3, 3, 4, 5)), rng.uniform(0.15, 0.6) * rng.choice((-1, 1))
    flap_at, flap, flat = rng.uniform(0, 2 * pi), rng.uniform(0.3, 1.5), rng.uniform(0.55, 0.9)
    for i, (p, t, n, b) in enumerate(line):
        u = i / steps
        s = u * long
        shape = (1.0 if blunt else max(0.12, sin(pi * (0.07 + 0.88 * u)) ** 0.55)) * (1 + 0.3 * nz(s / 3.0, seed, 0.5) + 0.16 * nz(s / 1.1, seed, 2.5))
        r0 = radius * shape
        squash = flat + 0.15 * nz(s / 5, seed, 6.0)
        wing = max(0.0, nz(s / 4.5, seed + 4.0, 1.5) * 2.2) * flap
        row, tone = [], []
        for k in range(cross):
            a = 2 * pi * k / cross
            phase = a - spin * s + 2.2 * nz(s / 2.8, a * 0.8, seed + 2.0)
            groove = abs(sin(folds * phase / 2)) ** 0.3                              # 0 at the bottom of a fold
            fold = nz(s / 2.2 + cos(a), sin(a) * 1.6, seed + 7.0)
            fine = nz(s / 0.55 + cos(a) * 2, sin(a) * 3.2, seed + 3.0)
            away = (a - spin * s - flap_at + pi) % (2 * pi) - pi
            lip = max(0.0, 1 - abs(away) / 0.45) * wing
            deep = max(0.08, min(1.0, 0.5 + 1.5 * nz(s / 2.6, a * 0.7, seed + 11.0)))        # some folds are shut, some gape
            groove = 1 - (1 - groove) * deep * 1.5 * smooth
            r = r0 * (0.58 + 0.5 * groove + smooth * (0.34 * fold + 0.2 * fine) + lip * smooth)
            row.append(p + (n * cos(a) + b * sin(a) * squash) * max(0.06, r) + t * 0.18 * fine)
            tone.append(colour(u, lip, (groove - 0.8) * 1.3 + fold * 0.6, fine))
        rows.append(row)
        tones.append(tone)
    m.grid(rows, tones, closed=True)
    for end in (0, -1):                                                            # close the two broken ends
        for k in range(cross):
            m.tri([rows[end][k], rows[end][(k + 1) % cross], line[end][0]], tones[end][k])


def line_length(line):
    return (line[1][0] - line[0][0]).length * (len(line) - 1)


def hairs(m, line, radius, rng, count, colour, long=(0.25, 0.7)):
    """The down on a young tip: many short fine blades lying along it."""
    for _ in range(count):
        u = rng.random() ** 0.8
        p, t, n, b = line[int(u * (len(line) - 1))]
        a = rng.uniform(0, 2 * pi)
        out = n * cos(a) + b * sin(a)
        foot = p + out * radius * sin(pi * (0.06 + 0.88 * u)) ** 0.7 * rng.uniform(0.9, 1.15)
        tip = foot + (t * rng.uniform(0.6, 1.0) + out * rng.uniform(0.15, 0.6)).normalized() * rng.uniform(*long)
        side = t.cross(out).normalized() * 0.035
        m.tri([foot - side, foot + side, tip], colour)


TINTS = (("#17382e", 30), ("#24421f", 22), ("#4c5717", 28), ("#808a26", 15), ("#232a17", 5))   # blue-green, green, warm olive, yellow-green, near black
GAUGE = ((0.52, 30), (0.82, 45), (1.22, 25))                                                  # thin, middle and thick pieces


def tint(rng):
    pick = lambda table: rng.choices([t[0] for t in table], [t[1] for t in table])[0]
    return mix(lin(pick(TINTS)), lin(pick(TINTS)), rng.random() * 0.25)


def leaf_tone(base, seed):
    black, edge = lin("#08120c"), mix(base, lin("#8d9a4e"), 0.45)

    def tone(u, lip, fold, fine):
        c = mix(base, black, max(0.0, -fold) * 1.8)
        dust = max(0.0, nz(u * 9, lip * 4, seed + 21.0) + 0.6 * nz(u * 31, lip * 11, seed + 4.0))
        c = mix(c, edge, max(0.0, fold - 0.1) * 1.5 + max(0.0, fine - 0.3) * 0.6 + dust * 0.25)
        tip = max(0.0, abs(u - 0.5) * 2 - 0.82) * 5 * max(0.0, nz(seed * 0.7, u > 0.5, 3.0) * 2.5)      # some ends dried pale
        worn = max(0.0, fold - 0.28) * max(0.0, nz(u * 17, lip * 9, seed + 8.0)) * 6                    # ridges rubbed pale
        return mix(c, lin("#a3a468"), min(0.85, tip + worn))
    return tone


def dry_piece(m, rng, seed, kind):
    """One piece of made tea. kinds: 'leaf' a rolled leaf, 'silver' a young tip under its down, 'bundle' leaf and stalk twisted together."""
    base = tint(rng)
    if kind == "silver":
        long = rng.uniform(13, 21)
        pale, green = lin("#a9b08c"), lin("#56613a")
        line = path(70, long, wiggle(rng))
        strand(m, line, rng.uniform(0.55, 0.75), seed, lambda u, lip, fold, fine: mix(green, pale, 0.55 + 0.5 * nz(u * 7, seed, 2.0) + 0.6 * (u - 0.5)),
               cross=22, smooth=0.3)
        hairs(m, line, 0.62, rng, 90, lin("#c3c9a6"), long=(0.15, 0.35))
        return
    long = rng.uniform(13, 28)
    line = path(int(long * 5), long, wiggle(rng))
    thick = rng.choices([g[0] for g in GAUGE], [g[1] for g in GAUGE])[0] * rng.uniform(0.85, 1.12)
    strand(m, line, thick, seed, leaf_tone(base, seed))
    if kind == "bundle":
        turn0, turns, low = rng.uniform(0, 6.3), rng.uniform(0.6, 1.2) * rng.choice((-1, 1)), rng.uniform(0.0, 0.35)
        span = line[int(low * (len(line) - 1)):]
        wound = []
        for i, (p, t, n, b) in enumerate(span):
            u = i / (len(span) - 1)
            a = turn0 + turns * 2 * pi * u
            wound.append((p + (n * cos(a) + b * sin(a)) * (thick * 0.8 + max(0.0, u - 0.8) * 3), t, n, b))
        if rng.random() < 0.5:
            stalk = mix(lin("#4c5420"), lin("#8a8a45"), rng.random())
            tube(m, wound[: int(len(wound) * 0.85)], lambda u: 0.42 * (1 - 0.6 * u), lambda u: mix(base, stalk, 1.3 - u), sides=8)
        else:
            strand(m, wound, thick * 0.55, seed + 31, leaf_tone(tint(rng), seed + 31), cross=18)


def crumb_piece(m, rng, seed):
    """A bit broken out of the middle of a rolled leaf, both ends blunt, the same colours as the leaf it came from."""
    long = rng.uniform(1.4, 6.5)
    strand(m, path(14, long, wiggle(rng, False)), rng.uniform(0.3, 0.85), seed, leaf_tone(tint(rng), seed), cross=14, blunt=True)


def stalk_piece(m, rng, seed):
    long = rng.uniform(6, 14)
    line = path(24, long, wiggle(rng, hook=False))
    colour = mix(lin("#5c6426"), lin("#918d4c"), rng.random())
    tube(m, line, lambda u: rng.uniform(0.38, 0.42) * (1.1 - 0.45 * u) + 0.06 * nz(u * 9, seed, 0), lambda u: mix(colour, lin("#2c361f"), nz(u * 4, seed, 2) * 2), sides=7)


def dry_materials(studio):
    made = studio.material("dry leaf", rough=0.7, grain=1.5, grain_mm=0.3)
    nodes, links = made.node_tree.nodes, made.node_tree.links
    tone = nodes.new("ShaderNodeAttribute")
    tone.attribute_name = "tone"
    links.new(tone.outputs["Color"], nodes["Principled BSDF"].inputs["Base Color"])
    for node in nodes:
        if node.type == "BUMP":
            node.inputs["Distance"].default_value = 0.2 * MM
    where, patchy, spread = nodes.new("ShaderNodeTexCoord"), nodes.new("ShaderNodeTexNoise"), nodes.new("ShaderNodeMapRange")
    patchy.inputs["Scale"].default_value = 1 / (0.9 * MM)                           # dry skin: the highlight breaks into small patches
    spread.inputs["From Min"].default_value, spread.inputs["From Max"].default_value = 0.35, 0.65
    spread.inputs["To Min"].default_value, spread.inputs["To Max"].default_value = 0.5, 0.95
    links.new(where.outputs["Object"], patchy.inputs["Vector"])
    links.new(patchy.outputs["Fac"], spread.inputs["Value"])
    links.new(spread.outputs["Result"], nodes["Principled BSDF"].inputs["Roughness"])
    return [made]


def wet_material(studio, name="wet leaf", through=0.34, glow=0.0):
    """Wet leaf skin: smooth and a little glossy, and the light comes through the blade."""
    made = studio.material(name, rough=0.3, coat=0.2, grain=0.5, grain_mm=0.45)
    nodes, links = made.node_tree.nodes, made.node_tree.links
    tone, far, both = nodes.new("ShaderNodeAttribute"), nodes.new("ShaderNodeBsdfTranslucent"), nodes.new("ShaderNodeMixShader")
    tone.attribute_name = "tone"
    links.new(tone.outputs["Color"], nodes["Principled BSDF"].inputs["Base Color"])
    links.new(tone.outputs["Color"], far.inputs["Color"])
    if glow:
        links.new(tone.outputs["Color"], nodes["Principled BSDF"].inputs["Emission Color"])
        nodes["Principled BSDF"].inputs["Emission Strength"].default_value = glow
    both.inputs[0].default_value = through
    links.new(nodes["Principled BSDF"].outputs[0], both.inputs[1])
    links.new(far.outputs[0], both.inputs[2])
    links.new(both.outputs[0], nodes["Material Output"].inputs["Surface"])
    return made


def blade(m, rng, seed, base, way, long, wide, curl, arch, twist, shade=0.0):
    """An opened tea leaf. It starts at `base`, heads `way`; `curl` is how far it is still rolled (radians across the blade),
    `arch` bends it along its length (per mm), `twist` turns it (per mm). Midrib, side veins and a finely toothed edge."""
    wob = rng.uniform(0, 6.3)

    def bend(t):
        return (arch * (0.6 + 0.8 * t) + 0.09 * nz(t * 4, seed, 1.5), 0.05 * sin(5 * t + wob * 2) + 0.09 * nz(t * 5, seed, 4.5), twist + 0.1 * nz(t * 3, seed, 8.0))
    steps, cross = 110, 36
    line = [(base + p, t, n, b) for p, t, n, b in path(steps, long, bend, way)]
    body, pale, dark, rib = lin("#55671f"), lin("#8e963a"), lin("#2f4016"), lin("#a5ad62")
    body = mix(mix(body, pale, rng.random() * 0.45), dark, shade)
    rows, tones = [], []
    for i, (p, t, n, b) in enumerate(line):
        u = i / steps
        shape = (sin(pi * min(1.0, u ** 0.82 * 0.97 + 0.015))) ** 0.85 * (1 - 0.25 * u * u)
        tooth = 1 + 0.028 * (((u * long / 1.3) % 1.0) - 0.5) * (0.15 < u < 0.93) + 0.07 * nz(u * 7, seed, 6.0)
        half = max(0.12, wide / 2 * shape * tooth)
        row, tone = [], []
        for k in range(cross + 1):
            v = 2 * k / cross - 1
            angle = curl * abs(v) * (1 + 0.4 * nz(u * 4, v, seed))
            if angle > 0.05:
                rad = half / angle
                across, up = rad * sin(angle * abs(v)) if angle < 9 else 0, rad * (1 - cos(angle * abs(v)))
                # an arc for each half; past a full turn it keeps winding, a little tighter
                across, up = rad * sin(angle * abs(v)), rad * (1 - cos(angle * abs(v)))
                if v < 0:
                    across, up = -across, up * 0.86
                else:
                    across = across
            else:
                across, up = v * half, 0.0
            if v < 0 and angle > 0.05:
                pass
            wave = 1.9 * nz(u * long / 7.0, v * 1.6, seed + 5) + 0.7 * nz(u * long / 2.6, v * 3.5, seed + 9) + 0.22 * nz(u * long / 0.9, v * 9, seed + 19)
            crease = max(0.0, 1 - abs(nz(u * long / 8.0, v * 1.8, seed + 33)) * 7)         # sharp lines left by the rolling
            wave -= 0.55 * crease
            vein = (u * long / 4.2 - abs(v) ** 1.4 * 1.25 + 0.37 * (v > 0) + 0.3 * nz(u * 5, v, seed)) % 1.0
            vein_hit = max(0.0, 1 - abs(vein - 0.5) / 0.13) * (abs(v) < 0.82) * (0.08 < u < 0.9)
            midrib = exp(-(v / 0.075) ** 2)
            lift = up + wave * (0.3 + 0.7 * abs(v)) + 0.18 * midrib - 0.12 * vein_hit + 0.28 * abs(v) * wide / 12
            row.append(p + n * across + b * lift)
            c = mix(body, dark, max(0.0, nz(u * long / 3, v * 2, seed + 2)) * 1.3)
            c = mix(c, pale, max(0.0, nz(u * long / 5, v * 3, seed + 12) - 0.1) * 1.2 + abs(v) ** 6 * 0.25)
            c = mix(c, dark, crease * 0.45)
            c = mix(c, rib, vein_hit * 0.28 + midrib * 0.6)
            tone.append(c)
        rows.append(row)
        tones.append(tone)
    m.grid(rows, tones)
    keel = [(p - b * 0.12, t, n, b) for p, t, n, b in line[: int(steps * 0.86)]]
    tube(m, keel, lambda u: 0.34 * (1 - 0.82 * u) + 0.03, lambda u: mix(rib, body, u * 0.7), sides=8)


def bud(m, rng, seed, base, way, long=19.0):
    """The closed young tip: a slim spear of leaves rolled on each other, pale with down."""
    def bend(t):
        return (0.028, 0.012 * sin(5 * t), 0.12)
    line = [(base + p, t, n, b) for p, t, n, b in path(60, long, bend, way)]
    light, green = lin("#b9c47a"), lin("#72883a")

    def tone(u, w, fold, fine):
        return mix(green, light, 0.45 + fine + 0.6 * (w - 0.6))
    rows, tones, cross = [], [], 30
    for i, (p, t, n, b) in enumerate(line):
        u = i / 60
        r0 = 1.55 * max(0.03, sin(pi * (0.16 + 0.84 * u))) ** 0.8 * (1 - 0.3 * u)
        row, col, angle = [], [], seed + 2.2 * u
        for k in range(cross + 1):
            w = k / cross
            r = r0 * (0.6 + 0.45 * w)
            row.append(p + (n * cos(angle) + b * sin(angle)) * r * (1 + 0.08 * nz(u * 6, w * 6, seed)))
            col.append(tone(u, w, 0.0, 0.3 * nz(u * 14, w * 8, seed)))
            angle += 2 * pi * 1.45 / cross
        rows.append(row)
        tones.append(col)
    m.grid(rows, tones)
    hairs(m, line, 1.25, rng, 420, lin("#d9dfbd"), long=(0.3, 0.8))


def sprig(m, seed, spread=1.0, lift=0.0, curls=(2.3, 1.05), widths=(9.0, 12.5)):
    """One bud and two leaves on their stalk. The stalk's cut end is at 0, 0, 0; the bud points along +x."""
    rng = random.Random(seed)
    stem = path(30, 11.0, lambda t: (0.02, 0.01, 0), Vector((1, 0.05, 0.02)))
    tube(m, stem, lambda u: 0.85 - 0.3 * u, lambda u: mix(lin("#8f9a4a"), lin("#a3b25a"), u), sides=10)
    top, mid = stem[-1][0], stem[13][0]
    bud(m, rng, seed, top, Vector((1, 0.0, 0.08 + lift)), 18.0)
    blade(m, rng, seed + 1, top - Vector((0.8, 0, 0)), Vector((0.8, 0.62 * spread, 0.1 + lift)), 27.0, widths[0], curls[0], 0.028, 0.06)
    blade(m, rng, seed + 2, mid, Vector((0.55, -0.85 * spread, 0.05 + lift)), 33.0, widths[1], curls[1], 0.012, -0.03, shade=0.05)


def settle(mesh, matrix, floor=0.0):
    """Put a mesh into the scene and let its lowest point rest at `floor` (mm)."""
    thing = bpy.data.objects.new(mesh.name, mesh)
    bpy.context.collection.objects.link(thing)
    low = min((matrix @ v.co).z for v in mesh.vertices)
    thing.matrix_world = Matrix.Translation((0, 0, floor * MM - low)) @ matrix
    return thing
