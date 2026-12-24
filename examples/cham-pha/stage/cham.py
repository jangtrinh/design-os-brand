"""One bite, close: the lid of the bowl as the dish, heaped with chilli salt, and a wedge of guava on its bamboo pick with its end just dipped."""
import json
import random
import sys
from math import atan2, cos, exp, pi, radians, sin
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).parent))
import crushed  # noqa: E402
import fruit  # noqa: E402
import lid  # noqa: E402
import parts  # noqa: E402
import picks  # noqa: E402


def make(item, plan):
    folder = Path(plan["brand"])
    bpy.context.scene.cycles.diffuse_bounces = 12          # light goes back and forth between the grains; with the usual 4 the gaps turn grey
    g = json.loads((folder / item["geometry"]).read_text(encoding="utf-8"))["lid"]
    if plan.get("one_light"):          # the sun and the sky only: every shadow falls one way
        studio.lamp = lambda *_, **__: None  # noqa: F821
    pick = json.loads((folder / item["pick"]).read_text(encoding="utf-8"))
    turn = radians(item.get("dish_turn", 0))
    lid.piece(studio, g).matrix_world = Matrix.Rotation(turn, 4, "Z")  # noqa: F821
    c, s = cos(turn), sin(turn)
    ground, lay = lid.ground(g), lambda x, y, z: (x * c - y * s, x * s + y * c, z)
    own = lambda p: (p.x * c + p.y * s, p.y * c - p.x * s)          # a place on the table, in the dish's own place
    tip = Vector(item["tip"])                                        # where the end of the fruit stands in the salt
    aim = lambda up: Matrix.Rotation(radians(item["way"]), 4, "Z") @ Matrix.Rotation(-radians(up), 4, "Y") @ Matrix.Rotation(radians(item["roll"]), 4, "X")
    far = lambda x, y: g["lip"][int(atan2(y, x) / (2 * pi) * len(g["lip"])) % len(g["lip"])]

    def sinks(up):
        """how deep the wedge would lie in the dish; it is leaned back until it only rests there"""
        out = 0
        for q in fruit.spots():
            p = aim(up) @ q + tip
            x, y = own(p)
            if (x * x + y * y) ** 0.5 < far(x, y):
                out = max(out, ground(x, y) + 0.1 - p.z)
        return out
    rise = next(up / 2 for up in range(int(item["rise"] * 2), 160) if sinks(up / 2) == 0)
    print("NOTE the wedge leans at", rise)
    stand = Matrix.Translation(tip * parts.MM) @ aim(rise)
    tx, ty = own(tip)

    def pushed(x, y):
        """the salt is pushed up round the fruit and pressed down under it"""
        d = ((x - tx) ** 2 + (y - ty) ** 2) ** 0.5
        return 2.0 * exp(-((d - 9.5) / 3.8) ** 2) - 1.6 * exp(-(d / 5.5) ** 2)
    salt = crushed.Salt(studio, 0.24, seed=item.get("seed", 3))  # noqa: F821
    surface = lid.serve(salt, g, lay, part=item.get("part", 1.0), at=item.get("heap_at", (0, 0)), dip=pushed)

    def height(x, y):
        return surface(*own(Vector((x, y))))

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
