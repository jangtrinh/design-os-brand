"""Que mảnh on the table: the bamboo card with one place empty, and that pick in front with a wedge of guava on its tip, just dipped in salt."""
import json
import random
import sys
from math import cos, pi, radians, sin
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import parts  # noqa: E402

ARC = [(8 + 26.5 * cos(radians(a)), 26.5 * sin(radians(a))) for a in range(226, 133, -4)]      # the round back of the fruit
WEDGE = [*ARC, (12, 14), (26, 7.5), (37, 2.5), (37, -2.5), (26, -7.5), (12, -14)]
THICK = 12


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


def guava(item):
    """a wedge lying on its cut face: green skin, pale flesh, the ring of small seeds, the thin end dipped"""
    skin = studio.material("guava skin", colour="#8fae4e", rough=0.42, coat=0.2, grain=1.0, grain_mm=1.4)  # noqa: F821
    flesh = studio.material("guava flesh", colour="#f6eecb", rough=0.3, grain=1.0, grain_mm=1.6, coat=0.3, Subsurface_Weight=0.5, Subsurface_Scale=0.02)  # noqa: F821
    pith = studio.material("guava pith", colour="#cfdc8e", rough=0.4, grain=0.8, grain_mm=1.0)  # noqa: F821
    core = studio.material("guava core", colour="#f1e6b6", rough=0.4, grain=0.9, grain_mm=0.9)  # noqa: F821
    seed = studio.material("guava seed", colour="#d9bf7c", rough=0.3, coat=0.4)  # noqa: F821
    made = [parts.block("wedge", WEDGE, 0.05, THICK, flesh, bevel=2.2, segments=4)]
    rind = [(8 + 28.4 * cos(radians(a)), 28.4 * sin(radians(a))) for a in range(227, 132, -4)]
    rind += [(8 + 24.6 * cos(radians(a)), 24.6 * sin(radians(a))) for a in range(133, 228, 4)]
    made.append(parts.block("rind", rind, 0.02, THICK + 0.3, skin, bevel=1.2))
    pale = [(8 + 24.7 * cos(radians(a)), 24.7 * sin(radians(a))) for a in range(227, 132, -4)]
    pale += [(8 + 22.6 * cos(radians(a)), 22.6 * sin(radians(a))) for a in range(133, 228, 4)]
    made.append(parts.block("pith", pale, THICK - 0.4, THICK + 0.1, pith, bevel=0.2))
    rng = random.Random(5)
    lumpy = lambda a, rx, ry: (-7 + rx * cos(a) * rng.uniform(0.82, 1.1), ry * sin(a) * rng.uniform(0.82, 1.1))
    made.append(parts.block("seed room", [lumpy(i * pi / 14, 9.0, 11.5) for i in range(28)], THICK - 0.3, THICK + 0.04, core, bevel=0.05))
    placed = []
    while len(placed) < 17:
        a, r = rng.uniform(0, 2 * pi), rng.uniform(0.25, 0.85)
        x, y = -7 + 8.0 * r * cos(a), 10.0 * r * sin(a)
        if any((x - u) ** 2 + (y - v) ** 2 < 6.5 for u, v in placed):
            continue
        placed.append((x, y))
        lean = rng.uniform(0, pi)
        pip = [(x + 1.15 * cos(b) * cos(lean) - 0.85 * sin(b) * sin(lean), y + 1.15 * cos(b) * sin(lean) + 0.85 * sin(b) * cos(lean)) for b in (k * pi / 5 for k in range(10))]
        made.append(parts.block("seed", pip, THICK - 0.3, THICK + rng.uniform(0.25, 0.5), seed, bevel=0.4))
    return made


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

    # the pick that has left the card: its tip goes into the wedge, the head stays in the hand's reach
    spot, turn = item["served"], radians(item["served_turn"])
    pick = lay(g["pick"], "served pick", 0.03, bamboo("bamboo pick", "#dcb574", 0))

    def settle(things, x, y, angle):
        from mathutils import Matrix, Vector
        move = Matrix.Translation(Vector((x, y, 0)) * parts.MM) @ Matrix.Rotation(angle, 4, "Z")
        for one in things:
            one.matrix_world = move @ one.matrix_world

    paint = studio.material("white ink on the pick", colour="#f4f1ea", rough=0.34, coat=0.15, grain=0.3, grain_mm=0.8)  # noqa: F821
    painted = []
    for piece in g["pick_ink"]:
        flat, faces = parts.triangles(piece["ring"], piece["holes"])
        painted.append(parts.thing("pick print", [(x, y, t + 0.06) for x, y in flat], faces, [paint]))
    settle([pick, *painted], spot[0], spot[1], turn)
    tip = (cos(turn), sin(turn))
    at = spot[0] + tip[0] * 8, spot[1] + tip[1] * 8          # the wedge covers the last 26 mm of the pick
    # the pick runs towards the skin's far side: the wedge is turned so that its skin takes the pick and the thin end points on
    wedge = guava(item)
    settle(wedge, at[0], at[1], turn)
    salt = parts.Salt(studio, 0.24, seed=21)  # noqa: F821
    for _ in range(420):
        u = salt.rng.random() ** 0.6
        x = 16 + u * 21
        half = 2.5 + (37 - x) * (9.5 / 29)
        y = salt.rng.uniform(-half, half) * 0.92
        p = (at[0] + x * cos(turn) - y * sin(turn), at[1] + x * sin(turn) + y * cos(turn), THICK + 0.3)
        salt.grain(p, tilt=0.25, scale=salt.rng.uniform(0.55, 0.9))
    far = at[0] + 36 * cos(turn), at[1] + 36 * sin(turn)
    salt.spill((far[0] + 9, far[1] - 3), 12, 70)
    salt.spill((far[0] + 1, far[1] - 12), 16, 24)
