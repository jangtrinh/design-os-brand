"""One daylight table for every brand, in Blender. Same light, same lens, true scale.

Run: blender -b --factory-startup --python-exit-code 1 --python studio/stage.py -- OUT/ready.json picture.png [samples]
Sizes in the scene are millimetres; 100 mm are one Blender unit.
"""
import importlib.util
import json
import struct
import sys
import zlib
from math import cos, radians, sin
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.geometry import delaunay_2d_cdt

MM = 0.01
BOARD_MM = 0.5
ROUND_MM = 0.35


def linear(colour):
    """#rrggbb as the numbers Blender works in."""
    parts = [int(colour[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in parts) + (1.0,)


def material(name, colour=None, image=None, rough=0.6, coat=0.0, grain=0.0, grain_mm=0.2, **more):
    """A surface: a flat colour or the artwork, a little grain so that light breaks on it, and a varnish when `coat` is set."""
    made = bpy.data.materials.new(name)
    made.use_nodes = True
    nodes, links = made.node_tree.nodes, made.node_tree.links
    base = nodes["Principled BSDF"]
    base.inputs["Roughness"].default_value = rough
    base.inputs["Coat Weight"].default_value = coat
    base.inputs["Coat Roughness"].default_value = 0.22
    for key, value in more.items():
        base.inputs[key.replace("_", " ")].default_value = value
    if image:
        picture = nodes.new("ShaderNodeTexImage")
        picture.image = bpy.data.images.load(image, check_existing=True)
        picture.interpolation = "Cubic"
        links.new(picture.outputs["Color"], base.inputs["Base Color"])
    elif colour:
        base.inputs["Base Color"].default_value = linear(colour)
    if grain:
        where, noise, bump = nodes.new("ShaderNodeTexCoord"), nodes.new("ShaderNodeTexNoise"), nodes.new("ShaderNodeBump")
        noise.inputs["Scale"].default_value, noise.inputs["Detail"].default_value = 1 / (grain_mm * MM), 6
        bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = grain, 0.05 * MM
        links.new(where.outputs["Object"], noise.inputs["Vector"])
        links.new(noise.outputs["Fac"], bump.inputs["Height"])
        links.new(bump.outputs["Normal"], base.inputs["Normal"])
    return made


def within(spot, ring):
    """Is a spot of the sheet inside this outline?"""
    x, y, inside = *spot, False
    for (ax, ay), (bx, by) in zip(ring, ring[1:] + ring[:1]):
        if (ay > y) != (by > y) and x < ax + (y - ay) * (bx - ax) / (by - ay):
            inside = not inside
    return inside


def skin_places(panels):
    """Where the printed skin runs at each fold corner. A panel stands for the middle of its board, so the skin lies half a board
    in front of every panel that meets there; two panels folded flat on each other have no such place and keep the corner."""
    meet = {}
    for panel in panels:
        for ring in panel["rings"]:
            for p in ring:
                if p["fold"]:
                    meet.setdefault(corner(p), []).append(tuple(Vector(panel["normal"]).normalized()))
    places = {}
    for key, normals in meet.items():
        normals = np.array(sorted(set(tuple(round(v, 4) for v in n) for n in normals)))
        shift = np.linalg.lstsq(normals, np.full(len(normals), BOARD_MM / 2), rcond=0.05)[0]
        places[key] = Vector(shift) if np.linalg.norm(shift) < BOARD_MM else Vector((0, 0, 0))
    return places


def on_sheet(panel):
    """From a place on this panel back to its place on the sheet, so a skin moved by half a board keeps its print straight."""
    points = [p for ring in panel["rings"] for p in ring]
    space, sheet = (np.array([p[k] for p in points], dtype=float) for k in ("space", "sheet"))
    back = np.linalg.lstsq(space - space.mean(0), sheet - sheet.mean(0), rcond=1e-6)[0]
    return lambda place: (np.array(place) - space.mean(0)) @ back + sheet.mean(0)


def corner(point):
    return tuple(round(v, 1) for v in (*point["sheet"], *point["space"]))


def pack(name, folded, art, look):
    """A folded pack: the printed skin is one piece that bends round each fold, the board behind it has its thickness."""
    mesh, bm = bpy.data.meshes.new(name), bmesh.new()
    uv, weight = bm.loops.layers.uv.new("art"), bm.edges.layers.float.new("bevel_weight_edge")
    page, skin, places = art["page"], {}, skin_places(folded["panels"])
    for panel in folded["panels"]:
        half = Vector(panel["normal"]).normalized() * BOARD_MM / 2
        holes = [[p["sheet"] for p in ring] for ring in panel["rings"][1:]]
        points = [p for ring in panel["rings"] for p in ring]
        edges, start = [], 0
        for ring in panel["rings"]:
            edges += [(start + i, start + (i + 1) % len(ring)) for i in range(len(ring))]
            start += len(ring)
        flat, _, faces, origin, *_ = delaunay_2d_cdt([Vector(p["sheet"]) for p in points], edges, [], 1, 1e-4)
        faces = [f for f in faces if not any(within(sum((flat[i] for i in f), Vector((0, 0))) / len(f), h) for h in holes)]
        front, back, sheet, where = [], [], [], on_sheet(panel)
        for n in range(len(flat)):
            point = points[origin[n][0]]
            key = corner(point) if point["fold"] else (panel["name"], n)
            skin[key] = skin.get(key) or bm.verts.new((Vector(point["space"]) + (places[key] if point["fold"] else half)) * MM)
            front.append(skin[key])
            back.append(bm.verts.new((Vector(point["space"]) - half) * MM))
            x, y = where(skin[key].co / MM)
            sheet.append(((x - page[0]) / page[2], 1 - (y - page[1]) / page[3]))
        out = Vector(panel["normal"])
        for face in faces:
            a, b, c = (Vector(points[origin[i][0]]["space"]) for i in face[:3])
            order = list(face) if (b - a).cross(c - a).dot(out) > 0 else list(face)[::-1]
            made = bm.faces.new([front[i] for i in order])
            made.material_index = 0
            for loop, i in zip(made.loops, order):
                loop[uv].uv = sheet[i]
            bm.faces.new([back[i] for i in reversed(order)]).material_index = 1
        index = {origin[n][0]: n for n in range(len(flat))}
        for i, j in edges:
            if not (points[i]["fold"] and points[j]["fold"]):
                quad = [front[index[i]], front[index[j]], back[index[j]], back[index[i]]]
                if len(set(quad)) == 4:
                    bm.faces.new(quad).material_index = 1
    bm.normal_update()
    for edge in bm.edges:
        near = [f for f in edge.link_faces if f.material_index == 0]
        if len(near) == 2 and 0.15 < near[0].normal.angle(near[1].normal, 0) < 2.6:
            edge[weight] = 1.0
    bm.to_mesh(mesh)
    bm.free()
    thing = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(thing)
    mesh.materials.append(material(f"{name} print", image=art["file"], **look))
    mesh.materials.append(material(f"{name} board", colour=folded["inside"], rough=0.8, grain=0.25))
    soft = thing.modifiers.new("fold", "BEVEL")
    soft.limit_method, soft.width, soft.segments = "WEIGHT", ROUND_MM * MM, 3
    return thing


def plain(name, shapes, colour=None):
    """The flat shapes of a position: what lies in the pack and is not printed here, such as tea bags. One colour, or each its own."""
    for shade in [colour] if colour else sorted({s["fill"] for s in shapes}):
        mesh, bm = bpy.data.meshes.new(name), bmesh.new()
        for shape in shapes:
            if colour or shape["fill"] == shade:
                bm.faces.new([bm.verts.new(Vector(p) * MM) for p in shape["points"]])
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.01 * MM)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(mesh)
        bm.free()
        mesh.materials.append(material(f"{name} {shade}", colour=shade, rough=0.42, coat=0.15, grain=0.35, grain_mm=2.4))
        bpy.context.collection.objects.link(bpy.data.objects.new(name, mesh))


def table(colour, rough=0.75):
    """A floor that turns up into the wall behind, with no line between them."""
    depth, height, bend, wide = 30, 30, 6, 60
    line = [(-depth, 0)] + [(6 + bend * sin(radians(a)), bend * (1 - cos(radians(a)))) for a in range(0, 91, 5)] + [(6 + bend, height)]
    mesh = bpy.data.meshes.new("table")
    mesh.from_pydata([(x, y, z) for y, z in line for x in (-wide, wide)], [], [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(line) - 1)])
    mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    thing = bpy.data.objects.new("table", mesh)
    bpy.context.collection.objects.link(thing)
    mesh.materials.append(material("table", colour=colour, rough=rough, grain=0.12, grain_mm=0.6))


def lamp(name, place, look, size, power, colour="#ffffff"):
    light = bpy.data.lights.new(name, "AREA")
    light.shape, light.size, light.size_y, light.energy, light.color = "RECTANGLE", *size, power, linear(colour)[:3]
    thing = bpy.data.objects.new(name, light)
    thing.location = place
    thing.rotation_euler = (Vector(look) - Vector(place)).to_track_quat("-Z", "Y").to_euler()
    bpy.context.collection.objects.link(thing)
    return thing


def daylight(look, reach, plan):
    """Set so that paper reads near white and a brand colour in the sun reads as its own value.
    Morning sun from the left of the camera, blue sky from everywhere, and a pale wall on the right that gives light back."""
    side, high = radians(plan.get("sun", -42) + plan["camera"].get("turn", 25)), radians(plan.get("sun_high", 38))
    sun = bpy.data.lights.new("sun", "SUN")
    sun.energy, sun.angle, sun.color = 2.55 * plan.get("light", 1.0), radians(plan.get("sun_soft", 2.5)), linear("#fff8ee")[:3]
    thing = bpy.data.objects.new("sun", sun)
    thing.rotation_euler = Vector((sin(side) * cos(high), -cos(side) * cos(high), sin(high))).to_track_quat("Z", "Y").to_euler()
    bpy.context.collection.objects.link(thing)
    x, y, z = look
    lamp("wall", (x + 1.3 * reach, y - 0.6 * reach, z + 0.5 * reach), look, (1.2 * reach, 1.2 * reach), 60 * (reach / 6) ** 2, "#fdfaf4")
    world = bpy.data.worlds.new("sky")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (0.86, 0.93, 1, 1)
    world.node_tree.nodes["Background"].inputs[1].default_value = plan.get("sky", 0.42)
    bpy.context.scene.world = world


def camera(plan):
    turn, tilt, away = radians(plan.get("turn", 25)), radians(plan.get("tilt", 14)), plan["away"] * MM
    look = Vector(plan["look"]) * MM
    eye = bpy.data.cameras.new("eye")
    eye.lens, eye.clip_end = plan.get("lens", 85), 500
    thing = bpy.data.objects.new("eye", eye)
    thing.location = look + away * Vector((sin(turn) * cos(tilt), -cos(turn) * cos(tilt), sin(tilt)))
    thing.rotation_euler = (look - thing.location).to_track_quat("-Z", "Y").to_euler()
    if "sharp" in plan:
        eye.dof.use_dof, eye.dof.aperture_fstop = True, plan["sharp"]
        eye.dof.focus_distance = away * plan.get("focus", 0.96)
    bpy.context.collection.objects.link(thing)
    bpy.context.scene.camera = thing
    return look


def sign(picture, made_from):
    """Write into the PNG what it was made from, as a line of text after its header. `scripts/gallery.py` keeps no picture that is older than its files."""
    whole, line = picture.read_bytes(), b"tEXtmade_from\0" + made_from.encode("ascii")
    if whole.startswith(b"\x89PNG"):
        picture.write_bytes(whole[:33] + struct.pack(">I", len(line) - 4) + line + struct.pack(">I", zlib.crc32(line)) + whole[33:])


def main(ready, picture, samples=192):
    plan = json.loads(Path(ready).read_text(encoding="utf-8"))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    for number, item in enumerate(plan["items"]):
        before = set(bpy.data.objects)
        look = {"rough": 0.5, "coat": 0.12, "grain": 0.1, **item.get("look", {})}
        for part, folded in enumerate(item.get("folded", ())):
            pack(f"item {number} {part}", folded, plan["art"][folded["surface"]], look)
        if item.get("shapes"):
            plain(f"item {number} inside", item["shapes"], plan["colours"].get(item.get("filling"), item.get("filling")))
        if "maker" in item:
            spec = importlib.util.spec_from_file_location("maker", Path(plan["brand"]) / item["maker"])
            maker = importlib.util.module_from_spec(spec)
            maker.studio = sys.modules[__name__]
            spec.loader.exec_module(maker)
            maker.make(item, plan)
        move = Matrix.Translation(Vector(item.get("at", (0, 0, 0))) * MM) @ Matrix.Rotation(radians(item.get("turn", 0)), 4, "Z")
        for thing in set(bpy.data.objects) - before:
            if thing.parent is None:
                thing.matrix_world = move @ thing.matrix_world
    table(plan["colours"].get(plan.get("table", ""), plan.get("table", "#e9e6df")))
    look = camera(plan["camera"])
    daylight(tuple(look), plan.get("reach", 700) * MM, plan)
    scene.render.engine = "CYCLES"
    gpu = bpy.context.preferences.addons["cycles"].preferences
    gpu.compute_device_type = "METAL"
    gpu.get_devices()
    for device in gpu.devices:
        device.use = device.type == "METAL"
    scene.cycles.device, scene.cycles.samples, scene.cycles.use_denoising = "GPU", int(samples), True
    for kind in ("max_bounces", "transmission_bounces", "transparent_max_bounces", "glossy_bounces"):     # few glossy ones leave black marks in thick glass
        setattr(scene.cycles, kind, 16)
    scene.render.resolution_x, scene.render.resolution_y = plan.get("size", (2400, 1500))
    scene.view_settings.view_transform = "Khronos PBR Neutral"
    scene.render.filepath = str(Path(picture).resolve())
    bpy.ops.render.render(write_still=True)
    sign(Path(picture).resolve(), plan.get("made_from", ""))


if __name__ == "__main__":
    sys.modules.setdefault("stage", sys.modules[__name__])
    main(*sys.argv[sys.argv.index("--") + 1:])
