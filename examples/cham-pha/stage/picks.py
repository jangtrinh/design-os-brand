"""Que mảnh on the table: the bamboo card with one place empty, and that pick in front with a wedge of guava on its tip, just dipped in salt."""
import json
import random
import sys
from math import asin, cos, pi, radians, sin
from pathlib import Path

from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).parent))
import fruit  # noqa: E402
import parts  # noqa: E402

INTO, DEEP = 17, 11          # how far the pick goes into the wedge, and how far from its inner edge
DIPPED = 19                  # how much of the wedge went into the salt

def bamboo(name, colour, tilt):
    """pale bamboo: long fibres of two tones along the shafts, a few dark vessels"""
    made = studio.material(name, colour=colour, rough=0.48, coat=0.08, grain=0.25, grain_mm=0.8)  # noqa: F821
    nodes, links = made.node_tree.nodes, made.node_tree.links
    base = nodes["Principled BSDF"]
    where, turn, stretch, noise, ramp = (nodes.new(f"ShaderNode{k}") for k in ("TexCoord", "Mapping", "VectorMath", "TexNoise", "ValToRGB"))
    turn.inputs["Rotation"].default_value = (0, 0, radians(-tilt))
    stretch.operation = "MULTIPLY"
    stretch.inputs[1].default_value = (1 / (38 * parts.MM), 1 / (1.1 * parts.MM), 1 / (1.1 * parts.MM))
    noise.inputs["Scale"].default_value, noise.inputs["Detail"].default_value = 1.0, 3
    tone = studio.linear(colour)  # noqa: F821
    marks = ramp.color_ramp.elements
    marks[0].position, marks[1].position = 0.34, 0.66
    marks[0].color = tuple(c * 0.72 for c in tone[:3]) + (1,)
    marks[1].color = tone
    links.new(where.outputs["Object"], turn.inputs["Vector"])
    links.new(turn.outputs["Vector"], stretch.inputs[0])
    links.new(stretch.outputs[0], noise.inputs["Vector"])
    links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], base.inputs["Base Color"])
    return made


class Held(parts.Salt):
    """salt that also sticks to wet fruit"""

    def stick(self, place, up, fine, plain=False):
        """a grain on a slope that looks along `up`; `plain` leaves the red flakes out"""
        out = self.grain((0, 0, 0), tilt=0.25, scale=self.rng.uniform(0.4, 0.65) if fine else self.rng.uniform(0.6, 0.9), kinds=self.pale if plain else None)
        out.matrix_world = Matrix.Translation(Vector(place) * parts.MM) @ Vector((0, 0, 1)).rotation_difference(up).to_matrix().to_4x4() @ out.matrix_world
        return out


def make(item, plan):
    g = json.loads((Path(plan["brand"]) / item["geometry"]).read_text(encoding="utf-8"))
    art = plan["art"]["picks"]
    t = g["thick"]
    wood = bamboo("bamboo", "#dcb574", g["tilt"])
    white = studio.material("white ink", image=art["file"], rough=0.34, coat=0.15, grain=0.3, grain_mm=0.8)  # noqa: F821
    uv = parts.sheet_uv(art, *g["page"])

    def lay(piece, name, z0, mat):
        return parts.block(name, piece["ring"], z0, z0 + t, mat, bevel=0.28, holes=piece["holes"], segments=2)

    lay(g["card"], "card", 0.03, wood)
    for piece in g["ink"]:
        flat, faces = parts.triangles(piece["ring"], piece["holes"])
        parts.thing("print", [(x, y, t + 0.06) for x, y in flat], faces, [white], uvs=[uv(x, y) for x, y in flat])

    # the pick that has left the card, drawn along x with its point at 0: its head lies on the table, its point is held up by the fruit
    pick = [lay(g["pick"], "served pick", 0, bamboo("bamboo pick", "#dcb574", 0))]
    paint = studio.material("white ink on the pick", colour="#f4f1ea", rough=0.34, coat=0.15, grain=0.3, grain_mm=0.8)  # noqa: F821
    for piece in g["pick_ink"]:
        flat, faces = parts.triangles(piece["ring"], piece["holes"])
        pick.append(parts.thing("pick print", [(x, y, t + 0.06) for x, y in flat], faces, [paint]))
    ring = g["pick"]["ring"]
    head = min(x for x, _ in ring)
    middle = Vector((0, DEEP * cos(fruit.HALF), DEEP * sin(fruit.HALF)))          # the wedge lies on one cut face, the other one looks at the camera
    lean = asin((middle.z - t / 2) / -head)
    up = Matrix.Translation(Vector((head * (1 - cos(lean)), 0, -head * sin(lean) + 0.03)) * parts.MM) @ Matrix.Rotation(-lean, 4, "Y")

    lie = Matrix.Translation(Vector((fruit.LONG - INTO, -middle.y, 0.3)) * parts.MM) @ Matrix.Rotation(pi / 2 + fruit.HALF, 4, "X") @ Matrix.Rotation(pi, 4, "Z")

    def over(place):
        """how far a place is from the dipped end; what lies on the table or just above it holds no salt, a red flake there reads as a drop"""
        return place.x if (lie.to_3x3() @ place).z > 1.5 else -9

    salt, rng = Held(studio, 0.24, seed=21), random.Random(12)  # noqa: F821
    wet = fruit.beads(studio, 12, random.Random(2361), 24, sides=(-1,))  # noqa: F821
    juice = wet[0].data.materials[0].node_tree.nodes          # from this far a sharp glint is smaller than a pixel, and a drop shows by its shade
    juice["Principled BSDF"].inputs["Roughness"].default_value = 0.1
    juice["Transparent BSDF"].inputs["Color"].default_value = (0.5, 0.53, 0.42, 1)
    for one in wet:
        one.matrix_world = one.matrix_world @ Matrix.Diagonal((1.2, 1.2, 1.7, 1))
    wedge = [*fruit.guava(studio), *fruit.dipped(salt, over, rng, DIPPED, per_mm2=1.15), *wet]  # noqa: F821

    spot, turn = item["served"], radians(item["served_turn"])
    move = Matrix.Translation(Vector((*spot, 0)) * parts.MM) @ Matrix.Rotation(turn, 4, "Z")
    for things, own in ((pick, up), (wedge, lie)):
        for one in things:
            one.matrix_world = move @ own @ one.matrix_world
    far = move @ (Vector((fruit.LONG - INTO, 0, 0)) * parts.MM) / parts.MM
    salt.spill((far.x + 7, far.y - 4), 12, 70, kinds=salt.pale[:2])
    salt.spill((far.x + 2, far.y - 7), 10, 24, kinds=salt.pale[:2])
