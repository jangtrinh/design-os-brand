"""The same pounded chilli salt with grains that no saw has cut: crushed lumps with hollows and few flat faces, much fine dust, thin skin that has curled
as it dried. The colours are those of grains.py; only the shapes and the sizes differ."""
from math import cos, exp, pi, sin

import bmesh
import bpy
from mathutils import Matrix, Vector, noise

import grains
import parts


def lump(rng, mat, size):
    """a crushed grain: two or three broken pieces grown into one, their faces uneven, their edges worn"""
    bm = bmesh.new()
    for n in range(rng.choice((1, 2, 2, 3)) if size > 0.45 else 1):
        own = size / 2 * (1 if n == 0 else rng.uniform(0.45, 0.75))
        wide, tall = rng.uniform(0.6, 0.95), rng.uniform(0.45, 0.85)
        shift = Vector((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 0.6))).normalized() * size * 0.28 if n else Vector((0, 0, 0))
        turn = Matrix.Rotation(rng.uniform(0, 6.3), 3, "Z") @ Matrix.Rotation(rng.uniform(-1, 1), 3, "X")
        new = []
        for _ in range(rng.randint(9, 15)):
            p = Vector((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1))).normalized() * rng.uniform(0.7, 1.05)
            new.append(bm.verts.new((turn @ Vector((p.x, p.y * wide, p.z * tall)) * own + shift) * parts.MM))
        got = bmesh.ops.convex_hull(bm, input=new)
        bmesh.ops.delete(bm, geom=[v for v in {*got["geom_interior"], *got["geom_unused"]} if isinstance(v, bmesh.types.BMVert)], context="VERTS")
    if size > 0.45:
        bmesh.ops.subdivide_edges(bm, edges=list(bm.edges), cuts=2 if size > 0.9 else 1, use_grid_fill=True, smooth=0.35)
        seed = Vector((rng.uniform(0, 90), rng.uniform(0, 90), 0))
        for v in bm.verts:
            p = v.co / parts.MM
            v.co += (0.13 * noise.noise_vector(p / size * 2.1 + seed) + 0.05 * noise.noise_vector(p / size * 6.5 + seed)) * size * parts.MM
    made = grains.mesh_of(bm, [mat])
    for poly in made.polygons:          # some faces still glint as broken faces do, the rest are worn
        poly.use_smooth = rng.random() < 0.72
    return made


def curl(rng, mat, size):
    """dried chilli skin: a thin torn strip that has rolled up along one side and twisted"""
    long, wide = size, size * rng.uniform(0.28, 0.6)
    roll, twist, sag = rng.uniform(0.7, 3.6), rng.uniform(-0.7, 0.7), rng.uniform(-0.5, 0.5)
    seed, across, along = rng.uniform(0, 99), 8, 16
    bm = bmesh.new()
    grid = []
    for i in range(along + 1):
        t = i / along
        half = wide / 2 * (sin(pi * min(1, max(0, 0.06 + 0.88 * t))) ** 0.45) * (1 + 0.45 * noise.noise(Vector((t * 5, seed, 0))))
        row = []
        for k in range(across + 1):
            s = k / across * 2 - 1
            side = s * half * (1 + 0.18 * noise.noise(Vector((t * 11, seed, s * 2))))
            a, r = side / (wide / 2) * roll / 2 + twist * (t - 0.5), wide / roll
            x = (t - 0.5) * long * (1 + 0.1 * noise.noise(Vector((s * 3, seed, 4))))
            row.append(bm.verts.new(Vector((x, r * sin(a), r * (1 - cos(a)) + sag * long * (t - 0.5) ** 2 + 0.05 * size * noise.noise(Vector((t * 7, s * 2, seed))))) * parts.MM))
        grid.append(row)
    for a, b in zip(grid, grid[1:]):
        for k in range(across):
            bm.faces.new((a[k], b[k], b[k + 1], a[k + 1]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.solidify(bm, geom=list(bm.faces), thickness=rng.uniform(0.07, 0.13) * parts.MM)
    return grains.mesh_of(bm, [mat], True)


class Salt(grains.Salt):
    """the salt of grains.py with crushed grains"""
    plain = ("crystals", "fines")

    def __init__(self, studio, share=0.24, seed=7, moist=grains.MOIST, cloudy=1.5):
        super().__init__(studio, share, seed, moist, cloudy)
        rng, more, old = self.rng, share / 0.24, self.groups
        for part in [n for n in old["seeds"][2][0].materials[0].node_tree.nodes if n.type in ("BSDF_PRINCIPLED", "BSDF_TRANSLUCENT")]:
            (part.inputs.get("Base Color") or part.inputs["Color"]).default_value = studio.linear("#e9bf86")          # dried seeds are warm, a greener one reads as grain
        grain = old["crystals"][2][0].materials[0]
        reds = [m.materials[0] for m in old["skin"][2][:5]]
        dark = [m.materials[0] for m in old["toasted"][2][:2]]
        fine = [lump(rng, grain, rng.uniform(0.22, 0.62)) for _ in range(26)]
        shreds = [curl(rng, reds[n % 5], rng.uniform(0.6, 1.4)) for n in range(14)]
        for name, (_, _, meshes) in old.items():
            if name != "seeds":
                for mesh in set(meshes):
                    bpy.data.meshes.remove(mesh)
        self.groups = {"crystals": (30, False, [lump(rng, grain, min(1.9, 0.78 * exp(rng.gauss(0, 0.40)))) for _ in range(40)]),
                       "fines": (58, False, fine),
                       "crumbs": (13, False, [grains.crumb(rng, fine, shreds, rng.randint(9, 26), 0.42) for _ in range(22)]),
                       "skin": (8 * more ** 1.5, True, [curl(rng, reds[n % 5], min(4.6, 2.3 * exp(rng.gauss(0, 0.38)))) for n in range(34)]),
                       "shreds": (7 * more ** 1.5, True, shreds),
                       "seeds": (0.28 * more, True, old["seeds"][2]),
                       "toasted": (1.0, True, [curl(rng, dark[n % 2], rng.uniform(1.0, 2.6)) for n in range(6)])}

    def grain(self, *place, **more):
        """one grain in five lies there as pale salt that the chilli has only tinted"""
        out = super().grain(*place, **more)
        if self.rng.random() < 0.2:
            out.pass_index = 1
        return out

    def stick(self, place, up, fine, plain=False):
        """a grain held by wet fruit; `plain` keeps to salt, because a lone red fleck on pale flesh reads as a drop"""
        kinds = self.plain if plain else ("fines", "shreds", "crystals") if fine or self.rng.random() < 0.6 else ("crumbs", "skin", "crystals")
        out = self.grain((0, 0, 0), tilt=0.3, scale=self.rng.uniform(0.7, 1.05), kinds=kinds)
        out.matrix_world = Matrix.Translation(Vector(place) * parts.MM) @ Vector((0, 0, 1)).rotation_difference(up).to_matrix().to_4x4() @ out.matrix_world
        return out

    def mound(self, place, floor, height, box, per_mm2=(2.4, 3.4), skirt=2.4):
        """a helping that lies free in a dish: `height` is its surface and `floor` the ground under it; where the heap runs out the grains lie singly on the glaze"""
        rng, (x0, y0, x1, y1) = self.rng, box
        step, nx = 0.8, int((x1 - x0) / 0.8) + 1
        ny = int((y1 - y0) / step) + 1
        spots, deep = [], []
        for i in range(nx):
            for k in range(ny):
                x, y = x0 + i * step, y0 + k * step
                d = height(x, y) - floor(x, y)
                deep.append(d)
                spots.append(place(x, y, floor(x, y) + d - 0.7 if d > 0.7 else floor(x, y) - 1.2))
        faces = [(i * ny + k, (i + 1) * ny + k, (i + 1) * ny + k + 1, i * ny + k + 1) for i in range(nx - 1) for k in range(ny - 1)]
        parts.thing("salt dust", spots, [f for f in faces if any(deep[i] > 0.7 for i in f)], [self.bed], smooth=True)
        for kinds, dense, low in ((("fines", "shreds"), per_mm2[1], 0.75), (None, per_mm2[0], 0.5), (("fines", "crystals", "shreds"), per_mm2[1] * 0.6, 0.15)):
            for _ in range(int((x1 - x0) * (y1 - y0) * dense)):
                x, y = rng.uniform(x0, x1), rng.uniform(y0, y1)
                d = height(x, y) - floor(x, y)
                if d < -skirt or d < 0.35 and rng.random() > 0.30 * max(0.0, 1 + d / skirt) ** 2:
                    continue
                thin = d < 0.35
                self.grain(place(x, y, floor(x, y) + max(0.22, d - rng.uniform(0, low))), tilt=0.5 if not thin else 0.2, scale=rng.uniform(0.7, 1.2) * (0.8 if thin else 1),
                           kinds=self.plain if thin else kinds, lift=0.25)
