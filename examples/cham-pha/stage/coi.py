"""Cối chấm on the table: the clear bowl with its salt and enamel patch, and the red lid: on the bowl, or beside it as the dish."""
import json
import sys
from math import cos, radians, sin
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(studio.__file__).parent))  # noqa: F821  the studio puts itself here before it runs this file
import objects  # noqa: E402
import lid  # noqa: E402
import parts  # noqa: E402


def weld(parts_of_one_solid):
    """one closed skin with every face turned out of the glass; separate or inward faces render as black marks"""
    skin = bmesh.new()
    for o in parts_of_one_solid:
        skin.from_mesh(o.data)
    bmesh.ops.remove_doubles(skin, verts=skin.verts, dist=0.0008)
    bmesh.ops.recalc_face_normals(skin, faces=skin.faces)
    print("GLASS open edges", sum(1 for e in skin.edges if len(e.link_faces) != 2), "of", len(skin.edges))
    first, rest = parts_of_one_solid[0], parts_of_one_solid[1:]
    skin.to_mesh(first.data)
    skin.free()
    for o in rest:
        bpy.data.objects.remove(o)


def make(item, plan):
    g = json.loads((Path(plan["brand"]) / item["geometry"]).read_text(encoding="utf-8"))
    art = plan["art"]["bowl-enamel"]
    bpy.context.scene.cycles.glossy_bounces = 16          # reflections inside glass stop black at the default of 4
    H, floor = g["height"], g["floor"]
    salt = parts.Salt(studio, 0.24, seed=11)  # noqa: F821
    glass = parts.sky_through(objects.glass("pressed glass", colour="#fbfefd", rough=0.008))
    rim, base = g["rim"], g["base"]
    n = len(rim)
    at = lambda z: [(b[0] + (r[0] - b[0]) * z / H, b[1] + (r[1] - b[1]) * z / H, z) for r, b in zip(rim, base)]

    def paired(ring, z):
        """the inner outline, resampled so that it can be walled to other rings of the same length"""
        closed = [Vector(p) for p in ring] + [Vector(ring[0])]
        lengths = [(b - a).length for a, b in zip(closed, closed[1:])]
        total, out = sum(lengths), []
        start = max(range(len(ring)), key=lambda i: Vector(ring[i]).dot(Vector(rim[0]).normalized()))
        closed = closed[start:-1] + closed[:start] + [closed[start]]
        lengths = [(b - a).length for a, b in zip(closed, closed[1:])]
        for k in range(96):
            want = total * k / 96
            for a, b, long in zip(closed, closed[1:], lengths):
                if want <= long:
                    p = a.lerp(b, want / long if long else 0)
                    break
                want -= long
            out.append((p.x, p.y, z))
        return out

    def outer(z):
        """the facets, with 12 points to a side and the first corner first"""
        ring = at(z)
        out = []
        for i in range(n):
            a, b = Vector(ring[i]), Vector(ring[(i + 1) % n])
            out += [tuple(a.lerp(b, k)) for k in (0, .03, .09, .2, .3, .4, .5, .6, .7, .8, .91, .97)]
        return out
    inner = [paired(r, z) for z, r in g["inside"]]
    # one closed skin: foot, outer facets, lip, inner wall, inner floor
    rings = [outer(1.6), outer(H - 0.9)]
    foot = [(x * 0.965, y * 0.965, 0.05) for x, y, _ in outer(0.0)]
    lip = [(x * 0.985, y * 0.985, H) for x, y, _ in outer(H)]
    solid = [parts.walls("outer wall", [foot, *rings, lip], glass)]
    top_in = inner[-1]
    flat, faces = parts.triangles([(p[0], p[1]) for p in lip], [[(p[0], p[1]) for p in top_in]])
    solid.append(parts.thing("lip", [(x, y, H) for x, y in flat], faces, [glass]))
    solid.append(parts.walls("inner wall", [top_in] + inner[::-1][1:], glass))
    for name, ring, z, up in (("inner floor", inner[0], floor, True), ("foot", foot, 0.05, False)):
        flat, faces = parts.triangles([(p[0], p[1]) for p in ring])
        solid.append(parts.thing(name, [(x, y, z) for x, y in flat], faces if up else [f[::-1] for f in faces], [glass]))
    weld(solid)

    # salt fills the glass to its level and touches the walls, so it shows from the side
    body = [paired(r, z) for z, r in g["salt_rings"]]
    body = [[(x * 0.99, y * 0.99, z + (0.5 if i == 0 else 0)) for x, y, z in ring] for i, ring in enumerate(body)]
    parts.walls("salt body", body, salt.bed, True)
    for low, high in zip(body, body[1:]):
        for i in range(len(low)):
            a, b, c, d = (Vector(v) for v in (low[i], low[(i + 1) % len(low)], high[(i + 1) % len(low)], high[i]))
            for _ in range(int((b - a).length * (d - a).length * 0.6)):
                u, v = salt.rng.random(), salt.rng.random()
                p = a.lerp(b, u).lerp(d.lerp(c, u), v)
                salt.grain((p.x, p.y, p.z), tilt=0.5, scale=salt.rng.uniform(0.8, 1.35))
    level = g["salt"]
    ring = [(x * 0.985, y * 0.985) for x, y in g["salt_rings"][-1][1]]
    salt.fill(ring, level - 6, level + 1.2, lambda x, y, z: (x, y, z + 2.0 * max(0, 1 - (x * x + y * y) / 1300)), per_mm2=1.15, walls_seen=False)

    # the white enamel patch and the name, on the front facet
    a0, a1 = Vector((*rim[0], H)), Vector((*rim[1], H))
    b0, b1 = Vector((*base[0], 0)), Vector((*base[1], 0))
    mid0, mid1 = (b0 + b1) / 2, (a0 + a1) / 2
    right, up = (a1 - a0).normalized(), (mid1 - mid0) / H
    out = right.cross(up).normalized()
    if out.dot(mid1) < 0:
        out = -out
    up_mm = g["mark_up"]
    enamel = parts.glaze(studio, "enamel", "#ffffff", rough=0.12)  # noqa: F821
    face = studio.material("enamel print", image=art["file"], rough=0.14, coat=0.5, grain=0.05)  # noqa: F821
    uv = parts.sheet_uv(art, 8 + 23.8, 8 + 12.5)
    flat, faces = parts.triangles(g["patch"])
    place = lambda x, y, lift: tuple(mid0 + up * (y + up_mm) + right * x + out * lift)
    sheet = parts.thing("patch", [place(x, y, 0.25) for x, y in flat], faces, [face], uvs=[uv(x, y) for x, y in flat])
    if sheet.data.polygons[0].normal.dot(out) < 0:
        sheet.data.flip_normals()
    parts.walls("patch edge", [[place(x, y, 0.02) for x, y in g["patch"]], [place(x, y, 0.25) for x, y in g["patch"]]], enamel)

    # the lid is one red piece. On the bowl its well hangs in the mouth; beside it the same piece stands on that well and is the dish
    if item.get("lid") == "away":
        return
    l = g["lid"]
    red = parts.glaze(studio, "red glaze", "#c92a18", rough=0.09, coat=0.25, shine=0.3)  # noqa: F821
    made = lid.piece(l, red)
    if "dish" not in item:
        place = Matrix.Translation(Vector((*l["at"], H - l["down"] + 0.05)) * parts.MM) @ Matrix.Rotation(radians(l["turn"]), 4, "Z")
        made.matrix_world = place
        return
    x, y, turn = item["dish"]
    c, s = cos(radians(turn)), sin(radians(turn))
    lay = lambda u, v, z: (x + u * c - v * s, y + u * s + v * c, z)
    made.matrix_world = Matrix.Translation(Vector((x, y, 0)) * parts.MM) @ Matrix.Rotation(radians(turn), 4, "Z")
    top = l["down"] + l["thick"]
    salt.fill([(u * 0.985, v * 0.985) for u, v in l["dish"][0]], l["floor"], top - 1.2,
              lambda u, v, z: lay(u, v, z + 2.2 * max(0, 1 - (u * u + v * v) / 700)), per_mm2=0.95, walls_seen=False)
    salt.spill(lay(24, -36, 0)[:2], 6, 9, z=top, kinds=salt.pale)
    salt.spill(lay(30, -60, 0)[:2], 11, 26, kinds=salt.pale)
