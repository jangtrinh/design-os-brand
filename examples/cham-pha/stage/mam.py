"""Mâm ghép on the table: five glazed stoneware places with bare broken edges, salt in each well, four closed up at their joint, the red one lifted out."""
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


def broken(name, ring, top, mat, seed):
    """the side of a place: bare clay, rough as a break, straight again where the glaze begins"""
    rng = random.Random(seed)
    dense, out = [], []
    for a, b in zip(ring, ring[1:] + ring[:1]):
        a, b = Vector(a), Vector(b)
        n = max(1, int((b - a).length / 1.6))
        dense += [a.lerp(b, k / n) for k in range(n)]
    deep = [Vector(q) - p for p, q in zip(dense, parts.inset(dense, 1.0))]          # chips go in, never out: the glazed edge alone sets the joint
    for level, low, high in ((0.0, 0.6, 1.4), (1.2, 0.1, 0.9), (4.0, 0.0, 0.9), (7.0, 0.0, 0.9), (top - 3.0, 0.0, 0.7), (top, 0.0, 0.0)):
        out.append([(*(p + d * rng.uniform(low, high)), level + (rng.uniform(-0.5, 0.5) if 0 < level < top else 0.05 if level == 0 else 0)) for p, d in zip(dense, deep)])
    parts.walls(name, out, mat)
    return [(p.x, p.y) for p in dense]


def make(item, plan):
    g = json.loads((Path(plan["brand"]) / item["geometry"]).read_text(encoding="utf-8"))
    TH, deep, well_deep = g["thick"], g["dish_deep"], g["well_deep"]
    art = plan["art"]["tray-transfer"]
    clay = studio.material("sand clay", colour="#c8a87e", rough=0.9, grain=2.2, grain_mm=1.6)  # noqa: F821
    white = parts.glaze(studio, "tray white", "#fbf8f1", rough=0.11, speck="#8d7a5c")  # noqa: F821
    red = parts.glaze(studio, "tray red", "#c92a18", rough=0.09, coat=0.25, shine=0.3)  # noqa: F821
    pooled = parts.glaze(studio, "tray white pooled", "#efe9da", rough=0.08)  # noqa: F821
    salt = parts.Salt(studio, 0.24, seed=17)  # noqa: F821
    for i, place in enumerate(g["places"]):
        before = set(bpy.data.objects)  # noqa: F821
        face = red if i == g["red"] else white
        tile, dish, well = [tuple(p) for p in place["tile"]], [tuple(p) for p in place["dish"]], [tuple(p) for p in place["well"]]
        edge = broken("break", tile, TH - 1.6, clay, 40 + i)
        lip = parts.inset(edge, 0.5)
        slope("glaze lip", edge, lip, TH - 1.6, TH - 0.45, face)
        slope("glaze edge", lip, parts.inset(edge, 1.6), TH - 0.45, TH, face)
        slope("rim", parts.inset(edge, 1.6), dish, TH, TH, face)
        inner = parts.inset(dish, 2.2)
        slope("dish step", dish, inner, TH, TH - deep, face)
        floor = parts.inset(well, -0.9)
        slope("dish floor", inner, floor, TH - deep, TH - deep, face)
        slope("well lip", floor, well, TH - deep, TH - deep - 0.9, face)
        bottom = parts.inset(well, 3.0)
        slope("well wall", well, bottom, TH - deep - 0.9, TH - well_deep, face)
        flat, faces = parts.triangles(bottom)
        parts.thing("well bottom", [(x, y, TH - well_deep) for x, y in flat], faces, [face if i == g["red"] else pooled])
        flat, faces = parts.triangles(tile)
        parts.thing("foot", [(x, y, 0.05) for x, y in flat], [f[::-1] for f in faces], [clay])
        salt.fill(parts.inset(well, 1.3), TH - well_deep, TH - 2.6, lambda x, y, z: (x, y, z), per_mm2=0.8, walls_seen=False)
        if i == g["mark"]["place"]:
            transfer(g["mark"], art, TH - deep + 0.06, face)
        if i == g["red"]:
            right, up, turn = item.get("pull", g["pull"])
            mid = sum((Vector(p) for p in tile), Vector((0, 0))) / len(tile)
            to = lambda p: Matrix.Translation(Vector((*p, 0)) * parts.MM)
            move = to(mid + Vector((right, up))) @ Matrix.Rotation(radians(turn), 4, "Z") @ to(-mid)
            for one in set(bpy.data.objects) - before:  # noqa: F821
                one.matrix_world = move @ one.matrix_world


def transfer(mark, art, z, under):
    """the fired name: colour only where there is ink, and the plate's own glaze everywhere else"""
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
    split, low, lowest, ink = nodes.new("ShaderNodeSeparateColor"), nodes.new("ShaderNodeMath"), nodes.new("ShaderNodeMath"), nodes.new("ShaderNodeMapRange")
    low.operation = lowest.operation = "MINIMUM"          # paper is light in all three channels, ink is dark in one at least
    links.new(picture.outputs["Color"], split.inputs[0])
    for node, a, b in ((low, split.outputs[0], split.outputs[1]), (lowest, low.outputs[0], split.outputs[2])):
        links.new(a, node.inputs[0])
        links.new(b, node.inputs[1])
    for n, value in ((1, 0.85), (2, 0.35), (3, 0.0), (4, 1.0)):
        ink.inputs[n].default_value = value
    links.new(lowest.outputs[0], ink.inputs[0])
    links.new(ink.outputs[0], base.inputs["Alpha"])
    (w, h), (cx, cy), (pw, ph), turn = mark["size"], mark["centre"], mark["page"], radians(mark["turn"])
    corners = [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]
    at = Vector(mark["at"])
    points = [(at.x + x * cos(turn) - y * sin(turn), at.y + x * sin(turn) + y * cos(turn), z) for x, y in corners]  # noqa: F821
    uvs = [((cx + x) / pw, 1 - (cy - y) / ph) for x, y in corners]
    parts.thing("transfer", points, [(0, 1, 2, 3)], [made], uvs=uvs)
