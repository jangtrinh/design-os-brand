"""Cối chấm on the table: the clear bowl with its salt and enamel patch, and the lid: on the bowl, or beside it as the dish."""
import json
import sys
from math import cos, pi, radians, sin
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(studio.__file__).parent))  # noqa: F821  the studio puts itself here before it runs this file
import objects  # noqa: E402
import crushed  # noqa: E402
import lid  # noqa: E402
import parts  # noqa: E402

CLEAR = 1.0          # the body of the salt stays this far from the glass; its grains fill the rest and touch the wall


def spread(radii, z, by=0.0):
    turn = 2 * pi / len(radii)
    return [((r - by) * cos(turn * k), (r - by) * sin(turn * k), z) for k, r in enumerate(radii)]


def poured(salt, rows):
    """salt that fills the glass and touches its walls, so it shows from the side: a body of dust with grains against the glass, none of them in it"""
    parts.walls("salt body", [spread(radii, z + (0.4 if n == 0 else 0), CLEAR) for n, (z, radii) in enumerate(rows)], salt.bed, True)
    rng = salt.rng
    for (low, a), (high, b) in zip(rows, rows[1:]):
        round_, count = 2 * pi * sum(a) / len(a), len(a)
        for _ in range(int(round_ * (high - low) * 1.5)):
            k, t = rng.randrange(count), rng.random()
            wall, way = a[k] + (b[k] - a[k]) * t, 2 * pi * k / count
            one = salt.grain(((wall - 0.6) * cos(way), (wall - 0.6) * sin(way), low + (high - low) * t), tilt=0.5, scale=rng.uniform(0.8, 1.35))
            out = Vector((cos(way), sin(way), 0))
            over = max((one.matrix_world @ Vector(c)).dot(out) for c in one.bound_box) / parts.MM - wall + 0.06
            if over > 0:
                one.matrix_world = Matrix.Translation(-out * over * parts.MM) @ one.matrix_world
    level, top = rows[-1]
    ring = [p[:2] for p in spread(top, level, 0.7)][::6]
    salt.fill(ring, level + 1.2, lambda x, y, z: (x, y, z + 2.0 * max(0, 1 - (x * x + y * y) / 1300)), per_mm2=1.15)


def make(item, plan):
    g = json.loads((Path(plan["brand"]) / item["geometry"]).read_text(encoding="utf-8"))
    art, H = plan["art"][item["label"]], g["height"]
    bpy.context.scene.cycles.glossy_bounces = 16          # reflections inside glass stop black at the default of 4
    salt = crushed.Salt(studio, 0.24, seed=11)  # noqa: F821
    clear = parts.sky_through(objects.glass("pressed glass", colour="#fbfefd", rough=0.008))
    rows = [spread(radii, z) for z, radii in g["glass"]]          # one closed skin with every edge rounded: a sharp edge would chop the salt behind it into specks
    count = len(rows[0])
    faces = [(n * count + k, n * count + (k + 1) % count, (n + 1) * count + (k + 1) % count, (n + 1) * count + k) for n in range(len(rows) - 1) for k in range(count)]
    faces += [tuple(range(count))[::-1], tuple(range((len(rows) - 1) * count, len(rows) * count))]
    parts.thing("glass", [p for row in rows for p in row], faces, [clear], smooth=True)
    poured(salt, g["salt"])

    # the white enamel patch and the name, on the front facet
    a0, a1 = (Vector((*p, H)) for p in g["side"])
    b0, b1 = (Vector((p[0] * g["foot"], p[1] * g["foot"], 0)) for p in g["side"])
    mid0, mid1 = (b0 + b1) / 2, (a0 + a1) / 2
    right, up = (a1 - a0).normalized(), (mid1 - mid0) / H
    out = right.cross(up).normalized()
    if out.dot(mid1) < 0:
        out = -out
    enamel = parts.glaze(studio, "enamel", "#ffffff", rough=0.12)  # noqa: F821
    face = studio.material("enamel print", image=art["file"], rough=0.14, coat=0.5, grain=0.05)  # noqa: F821
    uv = parts.sheet_uv(art, *g["patch_at"])
    flat, faces = parts.triangles(g["patch"])
    place = lambda x, y, lift: tuple(mid0 + up * (y + g["mark_up"]) + right * x + out * lift)
    sheet = parts.thing("patch", [place(x, y, 0.25) for x, y in flat], faces, [face], uvs=[uv(x, y) for x, y in flat])
    if sheet.data.polygons[0].normal.dot(out) < 0:
        sheet.data.flip_normals()
    parts.walls("patch edge", [[place(x, y, 0.02) for x, y in g["patch"]], [place(x, y, 0.25) for x, y in g["patch"]]], enamel)

    # the lid is one piece of stoneware. On the bowl its body hangs in the mouth; beside it the same piece stands on its foot and is the dish
    if item.get("lid") == "away":
        return
    made = lid.piece(studio, g["lid"])  # noqa: F821
    if "dish" not in item:
        made.matrix_world = lid.seat(g["lid"], H)
        return
    x, y, turn = item["dish"]
    c, s = cos(radians(turn)), sin(radians(turn))
    made.matrix_world = Matrix.Translation(Vector((x, y, 0)) * parts.MM) @ Matrix.Rotation(radians(turn), 4, "Z")
    lid.serve(salt, g["lid"], lambda u, v, z: (x + u * c - v * s, y + u * s + v * c, z))
