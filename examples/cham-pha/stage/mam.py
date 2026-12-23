"""Mâm ghép on the table: five glazed stoneware places with bare broken edges, salt in each well, the red one pulled out."""
import json
import random
import sys
from math import cos, radians, sin
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).parent))
import parts  # noqa: E402


def slope(name, outer, inner, z_out, z_in, mat):
    """the surface between two outlines at two heights: a rim, a step or the wall of a well"""
    flat, faces = parts.triangles(outer, [inner])
    points = [(x, y, z_out if parts.edge_gap((x, y), outer) < 0.02 else z_in) for x, y in flat]
    return parts.thing(name, points, faces, [mat])


def shrunk(ring, by):
    """the outline drawn in towards its middle by about `by` mm"""
    c = sum((Vector(p) for p in ring), Vector((0, 0))) / len(ring)
    return [tuple(Vector(p) + (c - Vector(p)).normalized() * by) for p in ring]


def broken(name, ring, top, mat, seed):
    """the side of a place: bare clay, rough as a break, straight again where the glaze begins"""
    rng = random.Random(seed)
    dense, out = [], []
    for a, b in zip(ring, ring[1:] + ring[:1]):
        a, b = Vector(a), Vector(b)
        n = max(1, int((b - a).length / 1.6))
        dense += [a.lerp(b, k / n) for k in range(n)]
    middle = sum(dense, Vector((0, 0))) / len(dense)
    for level, rough in ((0.0, -0.5), (1.2, 0.5), (4.0, 0.8), (7.0, 0.8), (top - 3.0, 0.6), (top, 0.0)):
        out.append([(p.x + (p - middle).normalized().x * rough * rng.uniform(-0.3, 1), p.y + (p - middle).normalized().y * rough * rng.uniform(-0.3, 1),
                     level + (rng.uniform(-0.5, 0.5) if 0 < level < top else 0.05 if level == 0 else 0)) for p in dense])
    parts.walls(name, out, mat)
    return [(p.x, p.y) for p in dense]


def make(item, plan):
    g = json.loads((Path(plan["brand"]) / item["geometry"]).read_text(encoding="utf-8"))
    TH, deep, well_deep = g["thick"], g["dish_deep"], g["well_deep"]
    art = plan["art"]["tray-transfer"]
    clay = studio.material("sand clay", colour="#c8a87e", rough=0.9, grain=2.2, grain_mm=1.6)  # noqa: F821
    white = parts.glaze(studio, "tray white", "#fbf8f1", rough=0.11, speck="#8d7a5c")  # noqa: F821
    red = parts.glaze(studio, "tray red", "#c92a18", rough=0.09)  # noqa: F821
    pooled = parts.glaze(studio, "tray white pooled", "#efe9da", rough=0.08)  # noqa: F821
    salt = parts.Salt(studio, 0.24, seed=17)  # noqa: F821
    for i, place in enumerate(g["places"]):
        before = set(bpy.data.objects)  # noqa: F821
        face = red if i == g["red"] else white
        tile, dish, well = [tuple(p) for p in place["tile"]], [tuple(p) for p in place["dish"]], [tuple(p) for p in place["well"]]
        edge = broken("break", tile, TH - 1.6, clay, 40 + i)
        lip = shrunk(edge, 0.5)
        slope("glaze lip", edge, lip, TH - 1.6, TH - 0.45, face)
        slope("glaze edge", lip, shrunk(edge, 1.6), TH - 0.45, TH, face)
        slope("rim", shrunk(edge, 1.6), dish, TH, TH, face)
        inner = shrunk(dish, 2.2)
        slope("dish step", dish, inner, TH, TH - deep, face)
        floor = shrunk(well, -0.9)
        slope("dish floor", inner, floor, TH - deep, TH - deep, face)
        slope("well lip", floor, well, TH - deep, TH - deep - 0.9, face)
        bottom = shrunk(well, 3.0)
        slope("well wall", well, bottom, TH - deep - 0.9, TH - well_deep, face)
        flat, faces = parts.triangles(bottom)
        parts.thing("well bottom", [(x, y, TH - well_deep) for x, y in flat], faces, [face if i == g["red"] else pooled])
        flat, faces = parts.triangles(tile)
        parts.thing("foot", [(x, y, 0.05) for x, y in flat], [f[::-1] for f in faces], [clay])
        salt.fill(shrunk(well, 1.3), TH - well_deep, TH - 2.6, lambda x, y, z: (x, y, z), per_mm2=0.8, walls_seen=False)
        if i == g["mark"]["place"]:
            transfer(g["mark"], art, TH - deep + 0.06, face)
        if i == g["pull"][0]:
            move = Matrix.Translation(Vector((g["pull"][1], g["pull"][2], 0)) * parts.MM)
            for one in set(bpy.data.objects) - before:  # noqa: F821
                one.matrix_world = move @ one.matrix_world
            salt.spill((well[0][0] + g["pull"][1] + 6, well[0][1] + g["pull"][2] + 4), 6, 16, z=TH - deep)


def transfer(mark, art, z, under):
    """the fired name: its white is the glaze itself, so the picture is multiplied into the glaze colour"""
    made = parts.glaze(studio, "tray transfer", "#fbf8f1", rough=0.11)  # noqa: F821
    nodes, links = made.node_tree.nodes, made.node_tree.links
    base = nodes["Principled BSDF"]
    was = base.inputs["Base Color"].links[0].from_socket
    picture, mix = nodes.new("ShaderNodeTexImage"), nodes.new("ShaderNodeMix")
    picture.image, picture.extension = bpy.data.images.load(art["file"]), "EXTEND"  # noqa: F821
    mix.data_type, mix.blend_type = "RGBA", "MULTIPLY"
    mix.inputs[0].default_value = 1.0
    links.new(was, mix.inputs[6])
    links.new(picture.outputs["Color"], mix.inputs[7])
    links.new(mix.outputs[2], base.inputs["Base Color"])
    (w, h), (cx, cy), (pw, ph), turn = mark["size"], mark["centre"], mark["page"], radians(mark["turn"])
    corners = [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]
    at = Vector(mark["at"])
    points = [(at.x + x * cos(turn) - y * sin(turn), at.y + x * sin(turn) + y * cos(turn), z) for x, y in corners]  # noqa: F821
    uvs = [((cx + x) / pw, 1 - (cy - y) / ph) for x, y in corners]
    parts.thing("transfer", points, [(0, 1, 2, 3)], [made], uvs=uvs)
