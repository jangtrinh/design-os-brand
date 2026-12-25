"""Drinkware for the picture studio: a mug, a cup without a handle and a bottle, with prints that run round them.

The shape and the place of each print are plain numbers and need no Blender. `make(item, plan)` builds the thing.
Item keys: `goods` (a row of the brand record), `filling` (a drink: true, a colour role or #rrggbb), `lie` ({"spin", "face"} in degrees).
The colour of the body is `goods.cloth`, the colour inside a mug or cup is `goods.inside`. Sizes are millimetres.
The front looks towards -y, the handle of a mug is on the right. A print's `at` runs round the outside from the front, then down
from the top edge of the face: the rim of a mug or cup, the upper end of the straight wall of a bottle.
"""
import struct
import sys
from math import cos, pi, radians, sin, sqrt
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from goods import values  # noqa: E402

KINDS = ("mug", "cup", "bottle")
BODY, COFFEE, STEPS = "#f3f2ee", "#2a150b", 192
WALL = {"mug": 4.0, "cup": 3.2, "bottle": 1.5}
CAP, SHOULDER = 32.0, 30.0              # heights of the bottle's lid and of the curve under it
HANDLE_HALF = 11.0                      # half the width of the mug handle where it meets the wall


def shape(goods):
    """The numbers of one vessel: radius, height, where its printed face starts and the straight band a print may use."""
    size = values.size_of(goods)
    kind = goods["kind"]
    if kind not in KINDS:
        raise values.GoodsError(f"{goods['id']}: cup.py makes a {', '.join(KINDS)}, not a {kind}")
    radius, high = size["wide"] / 2, size["high"]
    if radius < 20 or high < (150 if kind == "bottle" else 50):
        raise values.GoodsError(f"{goods['id']}: a {kind} of {size['wide']} by {high} mm is too small to build; make it wider or higher")
    if kind == "bottle":
        top = high - CAP - SHOULDER
        band = (8.0, top)
    else:
        top = high
        band = (7.0, high - WALL[kind] / 2 - 0.5)
    return {"kind": kind, "radius": radius, "high": high, "top": top, "band": band, "round": 2 * pi * radius, "wall": WALL[kind]}


def png_size(path):
    """Width and height of a PNG in pixels, from its header."""
    try:
        head = Path(path).read_bytes()[:24]
    except OSError as fault:
        raise values.GoodsError(f"the print {path} cannot be read ({fault}); export it again") from fault
    if len(head) < 24 or head[:8] != b"\x89PNG\r\n\x1a\n":
        raise values.GoodsError(f"the print {path} is not a PNG file; export it again")
    return struct.unpack(">II", head[16:24])


def placed(goods):
    """Each print with its place on the wall: `middle` round from the front, `bottom` and `top` above the table."""
    body, found = shape(goods), []
    for one in values.prints_on(goods, "round"):
        name = f"{goods['id']}: print {one['id']}"
        wide, high = png_size(one["png"])
        if abs(wide / high / (one["page"][2] / one["page"][3]) - 1) > 0.01:
            raise values.GoodsError(f"{name}: the PNG is {wide} by {high} and its page is {one['page'][2]} by {one['page'][3]}; it would be stretched")
        left, down, right, foot = one["box"]
        middle, width = (left + right) / 2, right - left
        top, bottom = body["top"] - down, body["top"] - foot
        if width <= 0 or width > body["round"]:
            raise values.GoodsError(f"{name}: {width:g} mm wide does not go round a wall of {body['round']:.0f} mm; make width_mm smaller")
        if top > body["band"][1] + 1e-6 or bottom < body["band"][0] - 1e-6:
            low, up = body["top"] - body["band"][1], body["top"] - body["band"][0]
            raise values.GoodsError(f"{name}: it runs from {down:g} to {foot:g} mm below the top; the straight wall is from {low:g} to {up:g} mm")
        if body["kind"] == "mug":
            gap = (middle - body["round"] / 4 + body["round"] / 2) % body["round"] - body["round"] / 2
            if abs(gap) < width / 2 + HANDLE_HALF:
                raise values.GoodsError(f"{name}: it runs under the handle, which sits {body['round'] / 4:.0f} mm right of the front; "
                                        "move it left with `at` or make width_mm smaller")
        found.append({**one, "middle": middle, "width": width, "top": top, "bottom": bottom})
    return found


def arc(centre, radius, start, end, steps=8):
    """Points (radius from the axis, height) on a quarter or half round, angles in degrees."""
    return [(centre[0] + radius * cos(radians(start + (end - start) * n / steps)), centre[1] + radius * sin(radians(start + (end - start) * n / steps)))
            for n in range(steps + 1)]


def profile(body):
    """The wall from the middle of the underside to the middle of the inside, as (line, material) pieces: 0 outside, 1 inside, 2 bare foot."""
    r, high, wall = body["radius"], body["high"], body["wall"]
    if body["kind"] == "bottle":
        top, neck = body["top"], min(21.0, r * 0.62)
        shoulder = [(neck + (r - neck) * cos(radians(a)), top + (SHOULDER - 5) * sin(radians(a))) for a in range(0, 91, 5)]
        return [([(0, 2.0), (r - 9, 2.0), (r - 5, 0), *arc((r - 4, 4), 4, -90, 0), *shoulder, (neck, high - CAP)], 0)]
    foot, lip = (5.0 if body["kind"] == "mug" else 9.0), wall / 2
    floor = 7.0 if body["kind"] == "mug" else 6.0
    under = [(0, 1.6), (r - foot - 4, 1.6), (r - foot - 2.5, 0), (r - foot, 0)]
    outer = [*arc((r - foot, foot), foot, -90, 0), (r, high - lip)]
    inner = max(foot - wall, 3.0)
    inside = [*arc((r - wall - inner, floor + inner), inner, 0, -90), (0, floor)]
    return [(under, 2), ([under[-1], *outer], 0), (arc((r - lip, high - lip), lip, 0, 180, 12), 0), ([(r - wall, high - lip), *inside], 1)]


# ---- in Blender -----------------------------------------------------------------------------------------------------

def _mesh(name, points, faces, skins, which=None, uvs=None):
    import bpy
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([tuple(float(v) * studio.MM for v in p) for p in points], [], faces)  # noqa: F821
    for skin in skins:
        mesh.materials.append(skin)
    mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    if which:
        mesh.polygons.foreach_set("material_index", which)
    if uvs:
        layer = mesh.uv_layers.new(name="round")
        for poly, spots in zip(mesh.polygons, uvs):
            for loop, spot in zip(poly.loop_indices, spots):
                layer.data[loop].uv = spot
    made = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(made)
    return made


def _turned(name, pieces, skins, radius):
    """Turned about z. The map of the surface is in mm: round the outside from the front, and height."""
    rings, points, faces, which, uvs = {}, [], [], [], []

    def ring(r, z):
        key = (round(r, 4), round(z, 4))
        if key not in rings:
            if r < 1e-6:
                rings[key] = [len(points)] * STEPS
                points.append((0, 0, z))
            else:
                rings[key] = list(range(len(points), len(points) + STEPS))
                points.extend((r * cos(a), r * sin(a), z) for a in (-1.5 * pi + 2 * pi * s / STEPS for s in range(STEPS)))
        return rings[key]

    for line, number in pieces:
        for (ra, za), (rb, zb) in zip(line, line[1:]):
            low, up = ring(ra, za), ring(rb, zb)
            if low is up:
                continue
            for s in range(STEPS):
                n = (s + 1) % STEPS
                corners = [(low[s], s, za), (low[n], s + 1, za), (up[n], s + 1, zb), (up[s], s, zb)]
                kept = [c for k, c in enumerate(corners) if c[0] != corners[k - 1][0]]
                faces.append([c[0] for c in kept])
                which.append(number)
                uvs.append([((c[1] / STEPS - 0.5) * 2 * pi * radius, c[2]) for c in kept])
    return _mesh(name, points, faces, skins, which, uvs)


def _print_on(skin, one, around):
    """Lay one print on a material. The PNG is placed by its box in mm, so it cannot be stretched; where it is clear the body shows."""
    import bpy
    nodes, links = skin.node_tree.nodes, skin.node_tree.links
    base = nodes["Principled BSDF"]

    def math(kind, *given):
        node = nodes.new("ShaderNodeMath")
        node.operation = kind
        for socket, value in zip(node.inputs, given):
            if isinstance(value, (int, float)):
                socket.default_value = value
            else:
                links.new(value, socket)
        return node.outputs[0]

    where, split = nodes.new("ShaderNodeUVMap"), nodes.new("ShaderNodeSeparateXYZ")
    links.new(where.outputs["UV"], split.inputs[0])
    across = math("SUBTRACT", math("FLOORED_MODULO", math("ADD", split.outputs["X"], around / 2 - one["middle"]), around), around / 2)
    spot, picture = nodes.new("ShaderNodeCombineXYZ"), nodes.new("ShaderNodeTexImage")
    links.new(math("ADD", math("DIVIDE", across, one["width"]), 0.5), spot.inputs["X"])
    links.new(math("DIVIDE", math("SUBTRACT", split.outputs["Y"], one["bottom"]), one["top"] - one["bottom"]), spot.inputs["Y"])
    picture.image = bpy.data.images.load(one["png"], check_existing=True)
    picture.extension, picture.interpolation = "CLIP", "Cubic"
    links.new(spot.outputs[0], picture.inputs["Vector"])
    ink = picture.outputs["Alpha"]

    def change(name, value):
        """The input `name` of the surface becomes `value` where there is ink."""
        socket, mix = base.inputs[name], nodes.new("ShaderNodeMix")
        colour = socket.type == "RGBA"
        mix.data_type = "RGBA" if colour else "FLOAT"
        first, second = (mix.inputs[6], mix.inputs[7]) if colour else (mix.inputs[2], mix.inputs[3])
        links.new(ink, mix.inputs[0])
        if socket.links:
            links.new(socket.links[0].from_socket, first)
        else:
            first.default_value = socket.default_value
        if isinstance(value, (int, float, tuple)):
            second.default_value = value
        else:
            links.new(value, second)
        links.new(mix.outputs[2 if colour else 0], socket)

    process = one["process"]
    if process == "engraving":                       # the coat is gone: bare brushed steel, a hair below the surface
        change("Base Color", studio.linear("#c9c9c6"))  # noqa: F821
        change("Metallic", 1.0)
        brush, stretched = nodes.new("ShaderNodeTexNoise"), nodes.new("ShaderNodeMapping")
        stretched.inputs["Scale"].default_value = (0.25, 9.0, 1.0)     # fine streaks round the bottle, as on brushed steel
        links.new(where.outputs["UV"], stretched.inputs["Vector"])
        links.new(stretched.outputs[0], brush.inputs["Vector"])
        change("Roughness", math("MULTIPLY_ADD", brush.outputs["Fac"], 0.7, -0.1))
        change("Coat Weight", 0.0)
    elif process == "sublimation":                   # dye in the glaze: it takes the colour under it and keeps the gloss
        dyed = nodes.new("ShaderNodeMix")
        dyed.data_type, dyed.blend_type = "RGBA", "MULTIPLY"
        dyed.inputs[0].default_value = 1.0
        dyed.inputs[6].default_value = base.inputs["Base Color"].default_value
        links.new(picture.outputs["Color"], dyed.inputs[7])
        change("Base Color", dyed.outputs[2])
    else:                                            # ink that lies on the glaze
        change("Base Color", picture.outputs["Color"])
        change("Roughness", 0.32 if process == "uv-print" else 0.45)
        change("Coat Weight", 0.05)
    if process != "sublimation":
        bump = nodes.new("ShaderNodeBump")
        bump.invert = process == "engraving"
        bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = 0.6, 0.08 * studio.MM  # noqa: F821
        links.new(ink, bump.inputs["Height"])
        if base.inputs["Normal"].links:
            links.new(base.inputs["Normal"].links[0].from_socket, bump.inputs["Normal"])
        links.new(bump.outputs["Normal"], base.inputs["Normal"])


def _handle(body, skin):
    """An oval strap bent from near the rim to near the foot. Its two ends widen and follow the round of the wall they grow from."""
    from mathutils import Vector
    r, h = body["radius"], body["high"]
    knots = [Vector(p) for p in ((r - 1.6, 0, .79 * h), (r + 11, 0, .83 * h), (r + 23, 0, .75 * h), (r + 26, 0, .56 * h),
                                 (r + 21, 0, .38 * h), (r + 10, 0, .265 * h), (r - 1.6, 0, .22 * h))]
    k = [2 * knots[0] - knots[1], *knots, 2 * knots[-1] - knots[-2]]
    path = [0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)
            for a, b, c, d in zip(k, k[1:], k[2:], k[3:]) for t in (s / 14 for s in range(14))] + [knots[-1]]
    round_, points, faces = 48, [], []
    for n, here in enumerate(path):
        way = (path[min(n + 1, len(path) - 1)] - path[max(n - 1, 0)]).normalized()
        out, t = Vector((0, 1, 0)).cross(way), n / (len(path) - 1)
        near = max(0.0, 1 - min(t, 1 - t) / 0.13) ** 2
        for s in range(round_):
            a = 2 * pi * s / round_
            p = here + out * (4.2 * (1 + 0.75 * near) * sin(a))
            p.y = HANDLE_HALF / 1.65 * (1 + 0.65 * near) * cos(a)
            p.x -= (r - sqrt(r * r - p.y * p.y)) * min(1.0, near * 1.6)
            if n in (0, len(path) - 1):                                  # both open ends stay inside the wall
                p.x = sqrt(r * r - p.y * p.y) - 1.5
            points.append(p)
    for n in range(len(path) - 1):
        for s in range(round_):
            a, b = n * round_ + s, n * round_ + (s + 1) % round_
            faces.append([a, a + round_, b + round_, b])
    return _mesh("handle", points, faces, [skin])


def _drink(body, colour):
    """What is in it: a dark flat surface that climbs a little where it meets the wall, with a paler ring of foam there."""
    r, level = body["radius"] - body["wall"], body["high"] - 13.0
    liquid = studio.material("drink", colour=colour, rough=0.03, IOR=1.34)  # noqa: F821
    edge = studio.material("drink edge", colour=colour, rough=0.25)  # noqa: F821
    tone = edge.node_tree.nodes["Principled BSDF"].inputs["Base Color"]
    tone.default_value = tuple(min(1.0, v * 3.2 + 0.015) for v in tone.default_value[:3]) + (1.0,)
    line = [(r + 0.05, level + 0.9), (r - 0.4, level + 0.25), (r - 1.2, level)]
    _turned("drink edge", [(line, 0), ([(r - 1.2, level), (r - 3.0, level - 0.01)], 0)], [edge], r)
    _turned("drink", [([(r - 3.0, level - 0.01), (r * 0.5, level), (0, level)], 0)], [liquid], r)


def _lid(body):
    steel = studio.material("steel", colour="#cfcfcc", rough=0.26, grain=0.03, grain_mm=0.2, Metallic=1.0, Anisotropic=0.5)  # noqa: F821
    seal = studio.material("seal", colour="#2e2e30", rough=0.55)  # noqa: F821
    low, high, neck = body["high"] - CAP, body["high"], min(21.0, body["radius"] * 0.62)
    _turned("seal", [([(neck, low - 0.2), (neck + 0.8, low + 1.5), (neck, low + 3)], 0)], [seal], neck)
    edge = neck + 2.0
    line = [(neck - 0.5, low + 2.6), *arc((edge - 1.2, low + 3.8), 1.2, -90, 0), *arc((edge - 4.5, high - 4.5), 4.5, 0, 90),
            (edge - 8, high), (edge - 9, high - 0.9), (0, high - 0.9)]
    _turned("lid", [(line, 0)], [steel], edge)


def make(item, plan):
    import bpy
    from mathutils import Matrix
    goods = item["goods"]
    body, prints = shape(goods), placed(goods)
    before = set(bpy.data.objects)
    colour = plan.get("colours", {}).get(goods.get("cloth"), goods.get("cloth", BODY))
    inside = plan.get("colours", {}).get(goods.get("inside"), goods.get("inside", colour))
    if body["kind"] == "bottle":
        outer = studio.material("powder coat", colour=colour, rough=0.4, coat=0.08, grain=0.12, grain_mm=0.35)  # noqa: F821
        plain = outer
    else:
        outer, plain = (studio.material(n, colour=colour, rough=0.16, coat=0.4, grain=0.015, grain_mm=2.0)  # noqa: F821
                        for n in ("glaze outside", "glaze handle"))
    for one in prints:
        _print_on(outer, one, body["round"])
    skins = [outer, studio.material("glaze inside", colour=inside, rough=0.16, coat=0.4, grain=0.015, grain_mm=2.0),  # noqa: F821
             studio.material("bare clay", colour="#d9d2c3", rough=0.85, grain=0.3, grain_mm=0.5)]  # noqa: F821
    _turned(goods["kind"], profile(body), skins, body["radius"])
    if body["kind"] == "mug":
        _handle(body, plain)
    if body["kind"] == "bottle":
        _lid(body)
    elif item.get("filling"):
        filling = item["filling"]
        _drink(body, COFFEE if filling is True else plan.get("colours", {}).get(filling, filling))
    if "lie" in item:
        lie = item["lie"] if isinstance(item["lie"], dict) else {}
        made = [o for o in bpy.data.objects if o not in before]
        tip = (Matrix.Rotation(radians(lie.get("face", -35)), 4, "Z") @ Matrix.Rotation(radians(90), 4, "X")
               @ Matrix.Rotation(radians(lie.get("spin", 90)), 4, "Z") @ Matrix.Translation((0, 0, -body["high"] / 2 * studio.MM)))  # noqa: F821
        lowest = min((tip @ v.co).z for o in made for v in o.data.vertices)
        for o in made:
            o.matrix_world = Matrix.Translation((0, 0, -lowest)) @ tip
