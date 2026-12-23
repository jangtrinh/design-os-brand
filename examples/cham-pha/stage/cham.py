"""One bite, close: the lid of the bowl as the dish, heaped with chilli salt, and a wedge of guava on its bamboo pick with its end just dipped."""
import json
import random
import sys
from math import cos, exp, pi, radians, sin
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector, noise

sys.path.insert(0, str(Path(__file__).parent))
import fruit  # noqa: E402
import lid  # noqa: E402
import parts  # noqa: E402
import picks  # noqa: E402


class Coarse:
    """the same pounded salt seen from near: cloudy crystals with worn edges, thin curled flakes of chilli, flat yellow seeds, and the fine dust between them"""

    def __init__(self, studio, seed=3):
        self.rng = rng = random.Random(seed)
        self.studio = studio
        cloudy = self._lit("cloudy crystal", "#ffffff", 0.2, 0.4, coat=0.5)
        chalky = self._lit("chalky crystal", "#fdfbf5", 0.5, 0.3)
        reds = [self._lit(f"chilli {c}", c, 0.5, 0.22, coat=0.04, grain=0.7, grain_mm=0.7) for c in ("#b8230f", "#d2380f", "#94190a", "#c8420f", "#a93012")]
        pale = self._lit("chilli seed", "#ecc970", 0.4, 0.25, coat=0.2)
        self.big = [(60, [self.crystal(cloudy if n % 3 else chalky, rng.uniform(1.0, 2.1)) for n in range(16)], 1.2),
                    (21, [self.flake(reds[n % 5], rng.uniform(1.8, 4.6)) for n in range(18)], 0.35),
                    (2.2, [self.seed(pale) for _ in range(4)], 0.5)]
        self.small = [(60, [self.crystal(chalky if n % 2 else cloudy, rng.uniform(0.4, 0.95)) for n in range(12)], 1.2),
                      (20, [self.flake(reds[n % 5], rng.uniform(0.7, 1.8)) for n in range(12)], 0.4)]
        for mat in (cloudy, chalky, pale):
            fruit.even(mat)
        self.bed = studio.material("salt dust", colour="#f3e6dc", rough=0.8, grain=1.0, grain_mm=0.7)

    def _lit(self, name, colour, rough, through, **more):
        """a grain so small that the sun shines into it: `through` is the share of light that comes out on the far side"""
        made = self.studio.material(name, colour=colour, rough=rough, **more)
        nodes, links = made.node_tree.nodes, made.node_tree.links
        far, mix = nodes.new("ShaderNodeBsdfTranslucent"), nodes.new("ShaderNodeMixShader")
        far.inputs["Color"].default_value, mix.inputs[0].default_value = self.studio.linear(colour), through
        links.new(nodes["Principled BSDF"].outputs[0], mix.inputs[1])
        links.new(far.outputs[0], mix.inputs[2])
        links.new(mix.outputs[0], nodes["Material Output"].inputs["Surface"])
        return made

    def _mesh(self, bm, mat, smooth=False):
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        for f in bm.faces:
            f.smooth = smooth
        mesh = bpy.data.meshes.new("grain")
        bm.to_mesh(mesh)
        bm.free()
        mesh.materials.append(mat)
        return mesh

    def crystal(self, mat, size):
        """a block of salt broken by the pestle: some faces square, some split, all edges worn"""
        rng, bm = self.rng, bmesh.new()
        bmesh.ops.create_cube(bm, size=size * parts.MM)
        for v in bm.verts:
            v.co = Vector((v.co.x * rng.uniform(0.75, 1.1), v.co.y * rng.uniform(0.7, 1.0), v.co.z * rng.uniform(0.6, 0.95)))
        for _ in range(rng.randint(2, 4)):
            way = Vector((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1))).normalized()
            cut = bmesh.ops.bisect_plane(bm, geom=[*bm.verts, *bm.edges, *bm.faces], plane_co=way * size * parts.MM * rng.uniform(0.28, 0.5), plane_no=way, clear_outer=True)
            open_ = [e for e in cut["geom_cut"] if isinstance(e, bmesh.types.BMEdge)]
            if len(open_) > 2:
                bmesh.ops.contextual_create(bm, geom=open_)
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=size * 0.055 * parts.MM, segments=2, affect="EDGES", profile=0.6)
        return self._mesh(bm, mat)

    def flake(self, mat, size):
        """dried chilli skin: thin, curled, torn at the rim"""
        rng, bm = self.rng, bmesh.new()
        n, wide = 24, rng.uniform(0.38, 0.85)
        count = rng.randint(4, 7)
        tips = [(2 * pi * (k + rng.uniform(-0.3, 0.3)) / count, rng.uniform(0.62, 1.0)) for k in range(count)]
        tips = [(r * cos(a), r * sin(a)) for a, r in tips]
        rim = [r * rng.uniform(0.94, 1.04) for r in lid.around(tips, n)]          # straight tears with a ragged line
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
        return self._mesh(bm, mat, True)

    def seed(self, mat):
        rng, bm = self.rng, bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=18, v_segments=10, radius=1.2 * parts.MM)
        for v in bm.verts:
            x, y, z = v.co
            v.co = Vector((x * rng.uniform(1.0, 1.02), y * 0.84, z * 0.26 + (x * x + y * y) / parts.MM * 0.08))
        return self._mesh(bm, mat, True)

    def lay(self, kinds, place, up=Vector((0, 0, 1)), lean=None, scale=None):
        rng = self.rng
        _, meshes, free = rng.choices(kinds, [k[0] for k in kinds])[0]
        out = bpy.data.objects.new("grain", rng.choice(meshes))
        bpy.context.collection.objects.link(out)
        free = free if lean is None else min(free, lean)
        own = Matrix.Rotation(rng.uniform(0, 2 * pi), 4, "Z") @ Matrix.Rotation(rng.gauss(0, free), 4, "X") @ Matrix.Rotation(rng.gauss(0, free), 4, "Y")
        turn = Vector((0, 0, 1)).rotation_difference(up).to_matrix().to_4x4()
        out.matrix_world = Matrix.Translation(Vector(place) * parts.MM) @ turn @ own @ Matrix.Scale(scale or rng.uniform(0.75, 1.2), 4)
        return out

    def stick(self, place, up, fine, plain=False):
        """a grain held by the wet fruit; `plain` keeps to salt, because a lone red fleck on pale flesh reads as a drop"""
        return self.lay(self.small[:1] if plain else self.small if fine or self.rng.random() < 0.6 else self.big, place, up, lean=0.6, scale=self.rng.uniform(0.55, 0.9))

    def heap(self, ring, height):
        """a dish full of it: `height` gives the top of the salt at a place"""
        flat, faces = parts.triangles(ring, step=1.0)
        parts.thing("salt dust", [(x, y, height(x, y) - 1.5) for x, y in flat], faces, [self.bed], smooth=True)
        xs, ys = [p[0] for p in ring], [p[1] for p in ring]
        area = abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(ring, ring[1:] + ring[:1]))) / 2
        for kinds, per_mm2, low, high in ((self.small, 3.2, 1.5, 0.9), (self.big, 1.15, 1.3, 0.5), (self.small, 2.6, 0.8, 0.2), (self.big, 0.42, 0.5, -0.1)):
            left = int(area * per_mm2)
            while left:
                x, y = self.rng.uniform(min(xs), max(xs)), self.rng.uniform(min(ys), max(ys))
                if parts.inside((x, y), ring) and parts.edge_gap((x, y), ring) > 0.5:
                    self.lay(kinds, (x, y, height(x, y) - self.rng.uniform(high, low)))
                    left -= 1

    def strew(self, spot, spread, count, z):
        """a few loose crystals; no flakes among them, red specks on a pale table would read as drops"""
        for _ in range(count):
            r, a = spread * self.rng.random() ** 1.5, self.rng.uniform(0, 2 * pi)
            self.lay((self.small if self.rng.random() < 0.55 else self.big)[:1], (spot[0] + r * cos(a), spot[1] + r * sin(a), z + 0.35), lean=0.25)


def make(item, plan):
    folder = Path(plan["brand"])
    bpy.context.scene.cycles.diffuse_bounces = 12          # white salt lights itself; with the usual 4 its gaps turn grey
    g = json.loads((folder / item["geometry"]).read_text(encoding="utf-8"))["lid"]
    pick = json.loads((folder / item["pick"]).read_text(encoding="utf-8"))
    red = parts.glaze(studio, "red glaze", "#c92a18", rough=0.09, coat=0.1, shine=0.25)  # noqa: F821
    turn = radians(item.get("dish_turn", 0))
    spin = lambda p: (p[0] * cos(turn) - p[1] * sin(turn), p[0] * sin(turn) + p[1] * cos(turn))
    lid.piece(g, red, 1080).matrix_world = Matrix.Rotation(turn, 4, "Z")
    top = g["down"] + g["thick"]

    tip = Vector(item["tip"])                                        # where the end of the fruit stands in the salt
    ring = [spin((x * 0.995, y * 0.995)) for x, y in g["dish"][0]]
    aim = lambda up: Matrix.Rotation(radians(item["way"]), 4, "Z") @ Matrix.Rotation(-radians(up), 4, "Y") @ Matrix.Rotation(radians(item["roll"]), 4, "X")

    def sinks(up):
        """how deep the wedge would lie in the rim or the floor of the dish; it is leaned back until it only rests there"""
        places = [aim(up) @ p + tip for p in fruit.spots()]
        return max(max((top + 0.15) - p.z if not parts.inside(p, ring) else g["floor"] - p.z for p in places if (p.x ** 2 + p.y ** 2) ** 0.5 < 58), 0)
    rise = next(up / 2 for up in range(int(item["rise"] * 2), 160) if sinks(up / 2) == 0)
    print("NOTE the wedge leans at", rise)
    stand = Matrix.Translation(tip * parts.MM) @ aim(rise)

    def height(x, y):
        """salt fills the dish to just under its rim, a soft heap in the middle, pushed up round the fruit"""
        d = ((x - tip.x) ** 2 + (y - tip.y) ** 2) ** 0.5
        swell = item["heap"] * exp(-(x * x + y * y) / 420)
        ridge = 1.9 * exp(-((d - 8.5) / 3.6) ** 2) - 1.4 * exp(-(d / 5.0) ** 2)
        return top - 2.0 + swell + ridge + 1.1 * noise.noise(Vector((x / 7, y / 7, 0.4))) + 0.5 * noise.noise(Vector((x / 2.4, y / 2.4, 3.1)))

    salt = Coarse(studio)  # noqa: F821
    salt.heap(ring, height)
    for spot, spread, count, z in item.get("strewn", ()):
        salt.strew(spot, spread, count, top if z else 0)

    rng = random.Random(12)
    def over(place):
        p = aim(rise) @ place + tip
        return p.z - height(p.x, p.y)
    held = [*fruit.guava(studio), *fruit.dipped(salt, over, rng, item["dipped"]), *fruit.beads(studio, item["beads"], rng, 26)]  # noqa: F821
    # the pick goes in at the stalk end and runs along the middle of the flesh
    picks.studio = studio  # noqa: F821
    wood = [parts.block("pick", pick["pick"]["ring"], 0, pick["thick"], picks.bamboo("bamboo pick", "#dcb574", 0), bevel=0.35, holes=pick["pick"]["holes"])]
    ink = studio.material("white ink on the pick", colour="#f4f1ea", rough=0.34, coat=0.15, grain=0.3, grain_mm=0.8)  # noqa: F821
    for piece in pick["pick_ink"]:
        flat, faces = parts.triangles(piece["ring"], piece["holes"])
        wood.append(parts.thing("pick print", [(x, y, pick["thick"] + 0.05) for x, y in flat], faces, [ink]))
    into = Matrix.Translation(Vector((fruit.LONG - item["into"], 0, -item["low"])) * parts.MM) @ Matrix.Rotation(pi, 4, "Z") @ Matrix.Rotation(radians(item.get("flat", 0)), 4, "X")
    for one in wood:
        one.matrix_world = into @ one.matrix_world
    for one in [*held, *wood]:
        one.matrix_world = stand @ one.matrix_world
