"""Pounded chilli salt. The chilli stains the salt: crystals from pale pink to brick, dust between them, crumbs that hold together, torn skin in
several reds, a few pale seeds. There is no white grain in it: white salt with even red specks reads as a cleaning powder."""
import random
from math import cos, exp, pi, sin

import bmesh
import bpy
from mathutils import Matrix, Vector, noise

import parts

MOIST = True          # fresh chilli: darker damp places and crumbs that hold; False is the same salt after toasting dry
STAIN = ((0.0, "#f8cfae"), (0.16, "#f2a46a"), (0.45, "#e87634"), (0.75, "#d5501f"), (1.0, "#ab3813"))
SKIN = ("#e03010", "#c4230c", "#e34d14", "#a8200c", "#8c2a12")
TOASTED = ("#6b2d18", "#7a3a1e")


def stain(studio, name, share, moist, bed=False, through=0.36, cloudy=1.5):
    """one colour rule for every grain: its own tone, moved by broad patches in the salt, redder with more chilli, darker and smoother where it is damp.
    A grain that lies alone (index 1) is a pale one: dark red specks on a pale table read as drops"""
    made = studio.material(name, colour="#d97f45", rough=0.55)
    nodes, links = made.node_tree.nodes, made.node_tree.links
    base = nodes["Principled BSDF"]

    def node(kind, **values):
        out = nodes.new("ShaderNode" + kind)
        for key, value in values.items():
            setattr(out, key, value)
        return out

    def sums(op, a, b, clamp=False):
        out = node("Math", operation=op, use_clamp=clamp)
        for slot, value in zip(out.inputs, (a, b)):
            if isinstance(value, (int, float)):
                slot.default_value = value
            else:
                links.new(value, slot)
        return out.outputs[0]

    def cloud(mm, detail=2.0):
        out = node("TexNoise")
        out.inputs["Scale"].default_value, out.inputs["Detail"].default_value = 1 / (mm * parts.MM), detail
        links.new(where.outputs["Position"], out.inputs["Vector"])
        return out.outputs["Fac"]
    where = node("NewGeometry")
    if bed:          # the dust has no grains of its own: cells stand for them
        cells = node("TexVoronoi")
        cells.inputs["Scale"].default_value = 1 / (0.75 * parts.MM)
        links.new(where.outputs["Position"], cells.inputs["Vector"])
        split, bump = node("SeparateColor"), node("Bump")
        links.new(cells.outputs["Color"], split.inputs[0])
        links.new(cells.outputs["Distance"], bump.inputs["Height"])
        bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value, bump.invert = 0.9, 0.35 * parts.MM, True
        links.new(bump.outputs["Normal"], base.inputs["Normal"])
        own = split.outputs[0]
    else:
        each, tone = node("ObjectInfo"), node("VertexColor", layer_name="tone")
        split = node("SeparateColor")
        links.new(tone.outputs["Color"], split.inputs[0])
        own = sums("SUBTRACT", sums("FRACT", sums("ADD", each.outputs["Random"], split.outputs[0]), 0), sums("MULTIPLY", each.outputs["Object Index"], 0.5))
    patch = sums("MULTIPLY", sums("SUBTRACT", cloud(9), 0.5), cloudy)
    tone = sums("ADD", sums("ADD", sums("MULTIPLY", own, 0.78), patch), 0.02 + (share - 0.24) * 2.6 + (0.16 if bed else 0), True)
    ramp = node("ValToRGB")
    marks = ramp.color_ramp.elements
    while len(marks) < len(STAIN):
        marks.new(0.5)
    for mark, (at, colour) in zip(marks, STAIN):
        mark.position, mark.color = at, studio.linear(colour)
    links.new(tone, ramp.inputs["Fac"])
    colour = ramp.outputs["Color"]
    base.inputs["Coat Weight"].default_value, base.inputs["Coat Roughness"].default_value = 0.0 if bed else 0.3, 0.12          # a broken face of salt glints
    if moist:
        damp = node("MapRange", interpolation_type="SMOOTHSTEP")
        for key, value in {"From Min": 0.43, "From Max": 0.6}.items():
            damp.inputs[key].default_value = value
        links.new(cloud(13, 3), damp.inputs["Value"])
        dark = node("Mix", data_type="RGBA", blend_type="MULTIPLY")
        links.new(damp.outputs[0], dark.inputs[0])
        links.new(colour, dark.inputs[6])
        dark.inputs[7].default_value = (0.74, 0.52, 0.44, 1)
        colour = dark.outputs[2]
        links.new(sums("SUBTRACT", 0.55, sums("MULTIPLY", damp.outputs[0], 0.3)), base.inputs["Roughness"])
    links.new(colour, base.inputs["Base Color"])
    if not bed:          # a small crystal lets the sun through, in its own colour
        far, mix = node("BsdfTranslucent"), node("MixShader")
        links.new(colour, far.inputs["Color"])
        mix.inputs[0].default_value = through
        links.new(base.outputs[0], mix.inputs[1])
        links.new(far.outputs[0], mix.inputs[2])
        links.new(mix.outputs[0], nodes["Material Output"].inputs["Surface"])
    return made


def lit(studio, name, colour, rough, through, **more):
    """a thin piece that the sun shines into: `through` is the share of light that comes out on the far side"""
    made = studio.material(name, colour=colour, rough=rough, **more)
    nodes, links = made.node_tree.nodes, made.node_tree.links
    far, mix = nodes.new("ShaderNodeBsdfTranslucent"), nodes.new("ShaderNodeMixShader")
    far.inputs["Color"].default_value, mix.inputs[0].default_value = studio.linear(colour), through
    links.new(nodes["Principled BSDF"].outputs[0], mix.inputs[1])
    links.new(far.outputs[0], mix.inputs[2])
    links.new(mix.outputs[0], nodes["Material Output"].inputs["Surface"])
    return made


def mesh_of(bm, mats, smooth=False):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:
        f.smooth = smooth
    mesh = bpy.data.meshes.new("grain")
    bm.to_mesh(mesh)
    bm.free()
    for mat in mats:
        mesh.materials.append(mat)
    return mesh


def crystal(rng, mat, size, worn=True):
    """a block of salt broken by the pestle: some faces square, some split, all edges worn"""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=size * parts.MM)
    wide, tall = rng.uniform(0.7, 1.0), rng.uniform(0.6, 0.95)
    for v in bm.verts:
        v.co = Vector((v.co.x * rng.uniform(0.75, 1.1), v.co.y * wide * rng.uniform(0.85, 1.1), v.co.z * tall * rng.uniform(0.85, 1.1)))
    for _ in range(rng.randint(2, 4)):
        way = Vector((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1))).normalized()
        cut = bmesh.ops.bisect_plane(bm, geom=[*bm.verts, *bm.edges, *bm.faces], plane_co=way * size * parts.MM * rng.uniform(0.28, 0.5), plane_no=way, clear_outer=True)
        open_ = [e for e in cut["geom_cut"] if isinstance(e, bmesh.types.BMEdge)]
        if len(open_) > 2:
            bmesh.ops.contextual_create(bm, geom=open_)
    if worn:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=size * 0.055 * parts.MM, segments=2, affect="EDGES", profile=0.6)
    return mesh_of(bm, [mat])


def skin(rng, mat, size):
    """chilli skin: thin, curled, torn at the rim"""
    bm, n, wide = bmesh.new(), 24, rng.uniform(0.38, 0.85)
    count = rng.randint(4, 7)
    tips = [(2 * pi * (k + rng.uniform(-0.3, 0.3)) / count, rng.uniform(0.62, 1.0)) for k in range(count)]
    rim = [r * rng.uniform(0.94, 1.04) for r in parts.around([(r * cos(a), r * sin(a)) for a, r in tips], n)]          # straight tears with a ragged line
    top = max(rim)
    bend, twist, way = rng.uniform(0.15, 0.6), rng.uniform(-0.3, 0.3), rng.uniform(0, pi)

    def at(r, k):
        a = 2 * pi * k / n
        x, y = r * rim[k] / top * cos(a), r * rim[k] / top * sin(a) * wide
        u = x * cos(way) + y * sin(way)
        return Vector((x, y, bend * u * u + twist * x * y + 0.06 * noise.noise(Vector((x * 3, y * 3, size))))) * size / 2 * parts.MM
    rows = [[bm.verts.new(at(r, k)) for k in range(n)] for r in (0.35, 0.7, 1.0)]
    hub = bm.verts.new(Vector((0, 0, 0)))
    for k in range(n):
        bm.faces.new((hub, rows[0][k], rows[0][(k + 1) % n]))
        for a, b in zip(rows, rows[1:]):
            bm.faces.new((a[k], b[k], b[(k + 1) % n], a[(k + 1) % n]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.solidify(bm, geom=list(bm.faces), thickness=rng.uniform(0.12, 0.2) * parts.MM)
    return mesh_of(bm, [mat], True)


def pip(rng, mat):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=18, v_segments=10, radius=1.2 * parts.MM)
    for v in bm.verts:
        x, y, z = v.co
        v.co = Vector((x * rng.uniform(1.0, 1.02), y * 0.84, z * 0.26 + (x * x + y * y) / parts.MM * 0.08))
    return mesh_of(bm, [mat], True)


def crumb(rng, few, skins, count, reach):
    """small crystals and a shred of skin that hold together: an uneven lump that wanders, never a ball"""
    bm, spots, shades = bmesh.new(), [Vector((0, 0, 0))], []
    mats = [few[0].materials[0], *dict.fromkeys(s.materials[0] for s in skins)]
    layer = None
    for i in range(count):
        near = rng.choice(spots[-4:])
        way = Vector((rng.gauss(0, 1), rng.gauss(0, 0.75), rng.gauss(0, 0.45))).normalized()
        spots.append(near + way * reach * rng.uniform(0.35, 0.9))
        one = rng.choice(skins) if skins and rng.random() < 0.12 else rng.choice(few)
        start = len(bm.faces)
        turn = Matrix.Translation(spots[-1] * parts.MM) @ Matrix.Rotation(rng.uniform(0, 6.3), 4, "Z") @ Matrix.Rotation(rng.uniform(-1, 1), 4, "X")
        piece = one.copy()
        piece.transform(turn @ Matrix.Scale(rng.uniform(0.5, 1.15), 4))
        bm.from_mesh(piece)
        bpy.data.meshes.remove(piece)
        bm.faces.ensure_lookup_table()
        for f in bm.faces[start:]:
            f.material_index = mats.index(one.materials[0])
        shades += [rng.random() * 0.6] * (len(bm.faces) - start)
    layer = bm.loops.layers.color.new("tone")
    for f, shade in zip(bm.faces, shades):
        for loop in f.loops:
            loop[layer] = (shade, shade, shade, 1)
    return mesh_of(bm, mats)


class Salt:
    """the salt as it lies in a pack or a dish: `share` is its part of chilli; more of it means a redder ground and more skin"""
    plain = ("crystals",)          # for a few loose grains: a red skin alone on a pale table reads as a drop

    def __init__(self, studio, share=0.24, seed=7, moist=MOIST, cloudy=1.5):
        self.rng = rng = random.Random(seed)
        self.moist, more = moist, share / 0.24
        grain, dust = stain(studio, "stained salt", share, moist, cloudy=cloudy), stain(studio, "salt dust", share, moist, bed=True, cloudy=cloudy)
        skins = [lit(studio, f"chilli {c}", c, 0.42 if moist else 0.55, 0.22, coat=0.06, grain=0.6, grain_mm=0.7) for c in SKIN]
        dark = [lit(studio, f"toasted {c}", c, 0.6, 0.15) for c in TOASTED]
        pale = lit(studio, "chilli seed", "#e8bd68", 0.4, 0.25, coat=0.15)
        self.bed = dust
        fine = [crystal(rng, grain, rng.uniform(0.5, 1.0), worn=False) for _ in range(12)]
        shreds = [skin(rng, skins[n % 5], rng.uniform(0.9, 1.9)) for n in range(10)]
        self.groups = {          # name: how often, how much it lies flat, its shapes
            "crystals": (30, False, [crystal(rng, grain, min(3.0, 1.05 * exp(rng.gauss(0, 0.42)))) for _ in range(22)]),
            "crumbs": (40 if moist else 20, False, [crumb(rng, fine, shreds, rng.randint(18, 60) if moist else rng.randint(5, 13), 0.8 if moist else 0.62) for _ in range(18)]),
            "skin": (17 * more ** 1.5, True, [skin(rng, skins[n % 5], min(5.4, 2.5 * exp(rng.gauss(0, 0.45)))) for n in range(24)]),
            "seeds": (1.3 * more, True, [pip(rng, pale) for _ in range(3)]),
            "toasted": (4.0 if moist else 0.8, True, [skin(rng, dark[n % 2], rng.uniform(1.4, 3.2)) for n in range(6)])}

    def grain(self, place, tilt=0.6, scale=None, kinds=None, up=None, lift=0.0, roof=None):
        """one grain; `lift` lays skin that much higher, on the salt and not in it; no part of it stands above `roof`, where a film lies"""
        rng, kinds = self.rng, kinds or tuple(self.groups)
        _, flat, meshes = self.groups[rng.choices(kinds, [self.groups[k][0] for k in kinds])[0]]
        out = bpy.data.objects.new("salt grain", rng.choice(meshes))
        bpy.context.collection.objects.link(out)
        out.pass_index = int(kinds == self.plain)
        lean = tilt * (0.6 if flat else 2.0)
        turn = Matrix.Rotation(rng.uniform(0, 2 * pi), 4, "Z") @ Matrix.Rotation(rng.uniform(-lean, lean), 4, "X") @ Matrix.Rotation(rng.uniform(-lean, lean), 4, "Y")
        if up is not None:
            turn = Vector((0, 0, 1)).rotation_difference(up).to_matrix().to_4x4() @ turn
        own, spot = turn @ Matrix.Scale(scale or rng.uniform(0.7, 1.2), 4), Vector(place) + Vector((0, 0, lift if flat else 0))
        if roof is not None:
            spot.z = min(spot.z, roof - max((own @ Vector(c)).z for c in out.bound_box) / parts.MM)
        out.matrix_world = Matrix.Translation(spot * parts.MM) @ own
        return out

    def lumps(self, x, y):
        """how the surface rises and falls where the salt holds together: 0 at the top of a lump, down to about -3 between lumps"""
        rough = noise.noise(Vector((x / 7.5, y / 7.5, 1.7))) + 0.5 * noise.noise(Vector((x / 2.6, y / 2.6, 5.2)))
        return min(0.0, (rough - 0.45) * (2.7 if self.moist else 0.7))

    def loose(self, x, y):
        """does a grain lie here? More in some places than in others, never an even sprinkle"""
        return self.rng.random() < 0.72 + 0.9 * noise.noise(Vector((x / 5.0, y / 5.0, 8.4)))

    def fill(self, ring, high, place, per_mm2=0.95):
        """salt lying in a dish: `ring` its outline, `high` the surface; `place` maps (x, y, z) to space"""
        rng = self.rng
        xs, ys = [p[0] for p in ring], [p[1] for p in ring]
        flat, faces = parts.triangles(ring, step=1.2)
        heights = [high - 1.0 + self.lumps(*p) - (1.0 if parts.edge_gap(p, ring) < 0.5 else 0) for p in flat]
        parts.thing("salt dust", [place(x, y, z) for (x, y), z in zip(flat, heights)], faces, [self.bed], smooth=True)
        area = abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(ring, ring[1:] + ring[:1]))) / 2
        want, have, tries = int(area * per_mm2 * 1.45), 0, 0
        while have < want and tries < want * 20:
            tries += 1
            p = (rng.uniform(min(xs), max(xs)), rng.uniform(min(ys), max(ys)))
            if parts.inside(p, ring) and parts.edge_gap(p, ring) > 1.2 and self.loose(*p):
                have += 1
                self.grain(place(*p, high - 0.75 + self.lumps(*p) - abs(rng.gauss(0, 0.45))), lift=0.7 if self.moist else 0.2, roof=place(*p, high + 1.2)[2])

    def spill(self, spot, spread, n, z=0.0):
        for _ in range(n):
            r, a = spread * self.rng.random() ** 1.6, self.rng.uniform(0, 2 * pi)
            self.grain((spot[0] + r * cos(a), spot[1] + r * sin(a), z + 0.4), tilt=0.15, scale=self.rng.uniform(0.45, 0.95), kinds=self.plain)
