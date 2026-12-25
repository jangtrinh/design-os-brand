"""Cotton, a print on it, stitches, embroidery and a sewn label. Shared by the soft goods.

Positions are in millimetres. A print is placed on a flat pattern: x to the right as the viewer sees it, y down.
The mesh carries that pattern place in a UV map called "mm". `origin` is the pattern place of the middle of the
top edge of the face that holds the print. `place(points)` takes pattern places and returns (positions, ways out,
found), so stitches and thread follow the folds. `Surface` is a ready `place` for any mesh with a flat pattern.
"""
from math import cos, pi, sin

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

import stage

MM = stage.MM
WEAVES = ("jersey", "canvas", "twill")


def mesh(name, points, faces, skins, index=None, uvs=None, smooth=True):
    """A mesh from points in mm. `uvs` is {map name: one pair for each point}."""
    made = bpy.data.meshes.new(name)
    made.from_pydata((np.asarray(points, float) * MM).tolist(), [], [list(map(int, f)) for f in faces])
    for skin in skins:
        made.materials.append(skin)
    if index is not None:
        made.polygons.foreach_set("material_index", np.asarray(index, np.int32))
    for key, values in (uvs or {}).items():
        flat = np.asarray(values, float)[np.fromiter((i for f in faces for i in f), int)]
        made.uv_layers.new(name=key).data.foreach_set("uv", flat.astype(np.float32).ravel())
    made.polygons.foreach_set("use_smooth", np.full(len(made.polygons), smooth))
    thing = bpy.data.objects.new(name, made)
    bpy.context.collection.objects.link(thing)
    return thing


class Nodes:
    """Short words for building a node tree."""

    def __init__(self, made):
        self.nodes, self.links = made.node_tree.nodes, made.node_tree.links

    def put(self, socket, value):
        if isinstance(value, bpy.types.NodeSocket):
            self.links.new(value, socket)
        else:
            socket.default_value = value

    def node(self, kind, inputs=None, **set_):
        made = self.nodes.new(kind)
        for key, value in set_.items():
            setattr(made, key, value)
        for key, value in (inputs or {}).items():
            self.put(made.inputs[key], value)
        return made

    def math(self, op, a, b=None):
        return self.node("ShaderNodeMath", {0: a} if b is None else {0: a, 1: b}, operation=op).outputs[0]

    def mix(self, fac, a, b, kind="RGBA"):
        first = {"FLOAT": 2, "VECTOR": 4, "RGBA": 6}[kind]
        made = self.node("ShaderNodeMix", None, data_type=kind)
        for socket, value in ((made.inputs[0], fac), (made.inputs[first], a), (made.inputs[first + 1], b)):
            self.put(socket, value)
        return made.outputs[{"FLOAT": 0, "VECTOR": 1, "RGBA": 2}[kind]]

    def scaled(self, colour, by):
        return self.node("ShaderNodeVectorMath", {0: colour, "Scale": by}, operation="SCALE").outputs[0]


def weave_height(t, where, weave):
    """The rise of the yarns, about 0 to 1, from the pattern place in mm."""
    split = t.node("ShaderNodeSeparateXYZ", {0: where}).outputs
    drift = t.node("ShaderNodeTexNoise", {"Vector": where, "Scale": 0.16, "Detail": 3.0}).outputs["Fac"]
    x = t.math("ADD", split[0], t.math("MULTIPLY", drift, 0.5 if weave == "twill" else 2.6))
    y = split[1]
    if weave == "jersey":
        u, v = t.math("DIVIDE", x, 1.15), t.math("DIVIDE", y, 1.05)
        arm = t.math("MULTIPLY", t.math("ABSOLUTE", t.math("SUBTRACT", t.math("FRACT", u), 0.5)), 2.0)
        loop = t.math("SINE", t.math("MULTIPLY", t.math("SUBTRACT", v, t.math("MULTIPLY", arm, 0.8)), 2 * pi))
        return t.math("ADD", t.math("MULTIPLY", loop, 0.18), t.math("SUBTRACT", 1.0, t.math("POWER", arm, 3.0)))
    if weave == "canvas":
        u, v = (t.math("MULTIPLY", a, pi / 1.5) for a in (x, t.math("ADD", y, t.math("MULTIPLY", drift, 1.4))))
        over = t.math("MULTIPLY", t.math("SINE", u), t.math("SINE", v))
        rows = t.math("ABSOLUTE", t.math("SINE", t.math("ADD", u, v)))
        return t.math("ADD", 0.5, t.math("ADD", t.math("MULTIPLY", over, 0.45), t.math("MULTIPLY", rows, 0.2)))
    slant = t.math("MULTIPLY", t.math("ADD", x, y), 2 * pi / 0.95)
    return t.math("ADD", 0.5, t.math("MULTIPLY", t.math("SINE", slant), 0.5))


def albedo(colour):
    """The surface colour that reads as `colour` under the studio's light. Its view takes a little off every tone,
    and more than half of a very dark one, so that much is given back first."""
    lin = np.array(stage.linear(colour)[:3])
    low = float(lin.min())
    lost = (low / 6.25) ** 0.5 - low if low < 0.08 else 0.04
    return np.minimum(lin * 0.92 + lost, 0.9)


def cotton(name, colour, weave="jersey"):
    """Matt cotton: the weave, uneven yarn, loose fibre. Reads the UV map "mm"."""
    made = bpy.data.materials.new(f"{name} {colour} {weave}")
    made.use_nodes = True
    t = Nodes(made)
    base = t.nodes["Principled BSDF"].inputs
    where = t.node("ShaderNodeUVMap", None, uv_map="mm").outputs[0]
    knit = weave_height(t, where, weave)
    knit.node.label = "weave"
    noise = lambda scale: t.node("ShaderNodeTexNoise", {"Vector": where, "Scale": scale, "Detail": 3.0}).outputs["Fac"]
    slub, fibre, mottle = noise(0.55), noise(2.4), noise(0.012)
    shade = t.math("ADD", 1.0, t.math("MULTIPLY", t.math("SUBTRACT", knit, 0.6), 0.16 if weave == "jersey" else 0.24))
    for value, much in ((slub, 0.3), (fibre, 0.34), (mottle, 0.12)):
        shade = t.math("ADD", shade, t.math("MULTIPLY", t.math("SUBTRACT", value, 0.5), much))
    shade.node.name = "shade"
    lin = albedo(colour)
    dark = float(lin.mean()) < 0.2
    t.put(base["Base Color"], t.scaled(tuple(lin), shade))
    height = t.math("ADD", t.math("MULTIPLY", knit, 0.55), t.math("ADD", t.math("MULTIPLY", slub, 0.9), t.math("MULTIPLY", fibre, 0.6)))
    deep = {"jersey": 0.18, "canvas": 0.32, "twill": 0.2}[weave]
    bump = t.node("ShaderNodeBump", {"Strength": 0.55, "Distance": deep * MM, "Height": height})
    t.put(base["Normal"], bump.outputs["Normal"])
    base["Roughness"].default_value = 0.85
    base["Specular IOR Level"].default_value = 0.2
    base["Sheen Weight"].default_value = 0.16 if dark else 0.08
    base["Sheen Roughness"].default_value = 0.5
    base["Sheen Tint"].default_value = (*np.clip(lin * 3 + 0.06, 0, 1), 1)
    return made


def picture(png):
    return bpy.data.images.load(png, check_existing=True)


def print_layer(material, one, origin):
    """Put one print on a cotton material. `one` is a row of prints_on(): it has png, process and box."""
    t = Nodes(material)
    base = t.nodes["Principled BSDF"].inputs
    now = lambda key: base[key].links[0].from_socket if base[key].links else base[key].default_value
    left, top, right, bottom = one["box"]
    where = t.node("ShaderNodeUVMap", None, uv_map="mm").outputs[0]
    split = t.node("ShaderNodeSeparateXYZ", {0: where}).outputs
    u = t.math("DIVIDE", t.math("SUBTRACT", split[0], origin[0] + left), right - left)
    v = t.math("SUBTRACT", 1.0, t.math("DIVIDE", t.math("SUBTRACT", split[1], origin[1] + top), bottom - top))
    art = t.node("ShaderNodeTexImage", {"Vector": t.node("ShaderNodeCombineXYZ", {0: u, 1: v}).outputs[0]}, extension="CLIP", interpolation="Cubic")
    art.image = picture(one["png"])
    cover, ink, process = art.outputs["Alpha"], art.outputs["Color"], one["process"]
    weave = next(n for n in t.nodes if n.label == "weave").outputs[0]
    if process == "dtg":                                             # the ink soaks in: the cloth's own light and dark stays in it
        t.put(base["Base Color"], t.mix(t.math("MULTIPLY", cover, 0.94), now("Base Color"), t.scaled(ink, t.nodes["shade"].outputs[0])))
        return material
    thin = t.math("ADD", 0.97, t.math("MULTIPLY", t.math("SUBTRACT", weave, 0.6), 0.09))
    t.put(base["Base Color"], t.mix(cover, now("Base Color"), t.scaled(ink, thin)))
    if process == "embroidery" or process == "woven":                # thread and labels keep the weave; their height is real geometry
        return material
    rough, raise_by = {"screen-print": (0.6, 0.16), "dtf": (0.42, 0.22)}.get(process, (0.55, 0.16))
    t.put(base["Roughness"], t.mix(cover, now("Roughness"), rough, "FLOAT"))
    t.put(base["Sheen Weight"], t.mix(cover, now("Sheen Weight"), 0.0, "FLOAT"))
    flat = t.node("ShaderNodeNewGeometry").outputs["Normal"]
    under = t.mix(t.math("MULTIPLY", cover, 0.55 if process == "screen-print" else 0.85), now("Normal"), flat, "VECTOR")
    step = t.node("ShaderNodeBump", {"Strength": 0.7, "Distance": raise_by * MM, "Height": cover, "Normal": under})
    t.put(base["Normal"], step.outputs["Normal"])
    return material


class Surface:
    """`place` for a mesh: points (mm), their pattern places (mm) and triangles. `up` turns the way out round."""

    def __init__(self, points, pattern, faces, up=1.0):
        self.points, self.pattern, self.faces = np.asarray(points, float), np.asarray(pattern, float), np.asarray(faces, int)
        a, b, c = (self.points[self.faces[:, k]] for k in range(3))
        out = np.cross(b - a, c - a)
        self.normals = np.zeros_like(self.points)
        for k in range(3):
            np.add.at(self.normals, self.faces[:, k], out)
        self.normals *= up / np.maximum(np.linalg.norm(self.normals, axis=1), 1e-12)[:, None]
        self.tree = BVHTree.FromPolygons([(float(x), float(y), 0.0) for x, y in self.pattern], self.faces.tolist())

    def __call__(self, spots):
        pos, way, found = np.zeros((len(spots), 3)), np.zeros((len(spots), 3)), np.zeros(len(spots), bool)
        for n, (x, y) in enumerate(np.asarray(spots, float)):
            near, _, k, far = self.tree.find_nearest((x, y, 0.0))
            tri = self.faces[k]
            a, b, c = self.pattern[tri]
            e, f, p = b - a, c - a, np.array(near[:2]) - a
            den = e[0] * f[1] - f[0] * e[1]
            u, v = ((p[0] * f[1] - f[0] * p[1]) / den, (e[0] * p[1] - p[0] * e[1]) / den) if abs(den) > 1e-9 else (0.0, 0.0)
            w = np.clip([1 - u - v, u, v], 0, 1)
            w /= w.sum()
            pos[n], way[n], found[n] = w @ self.points[tri], w @ self.normals[tri], far < 0.4
        return pos, way / np.maximum(np.linalg.norm(way, axis=1), 1e-12)[:, None], found


def thread_skin(name, colour, rough=0.55):
    return stage.material(f"{name} {colour}", colour=colour, rough=rough, grain=0.5, grain_mm=0.25, Specular_IOR_Level=0.3)


def tubes(name, runs, radius, skin, sides=6):
    """Short round threads. Each run is (points, ways out); it is thin at both ends."""
    points, faces = [], []
    ang = np.linspace(0, 2 * pi, sides, endpoint=False)
    for line, way in runs:
        start, n = len(points), len(line)
        along = np.gradient(line, axis=0)
        along /= np.maximum(np.linalg.norm(along, axis=1), 1e-9)[:, None]
        side = np.cross(along, way)
        side /= np.maximum(np.linalg.norm(side, axis=1), 1e-9)[:, None]
        over = np.cross(side, along)
        for i in range(n):
            r = radius * (0.7 if i in (0, n - 1) else 1.0)
            points.extend(line[i] + r * (cos(a) * side[i] + sin(a) * over[i]) for a in ang)
        faces.extend((start + i * sides + s, start + i * sides + (s + 1) % sides, start + (i + 1) * sides + (s + 1) % sides, start + (i + 1) * sides + s)
                     for i in range(n - 1) for s in range(sides))
    return mesh(name, points, faces, [skin]) if points else None


def along_line(line, step):
    """Points every `step` mm along a polyline."""
    line = np.asarray(line, float)
    run = np.r_[0, np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]
    at = np.linspace(0, run[-1], max(2, int(round(run[-1] / step)) + 1))
    return np.stack([np.interp(at, run, line[:, k]) for k in range(line.shape[1])], 1)


def stitches(name, lines, place, colour, radius=0.27, pitch=3.1, length=2.5, lift=0.14):
    """Rows of sewing thread along pattern lines (mm), laid on the cloth by `place`."""
    runs, per = [], 6
    for line in lines:
        fine = along_line(line, 0.4)
        run = np.r_[0, np.cumsum(np.linalg.norm(np.diff(fine, axis=0), axis=1))]
        starts = np.arange(0.8, run[-1] - length - 0.5, pitch)
        if not len(starts):
            continue
        at = starts[:, None] + np.linspace(0, length, per)[None, :]
        spots = np.stack([np.interp(at, run, fine[:, k]) for k in (0, 1)], 2)
        pos, way, found = place(spots.reshape(-1, 2))
        pos = pos + way * lift
        for k in range(len(starts)):
            if found[k * per:(k + 1) * per].all():                   # no thread hangs off the cloth
                runs.append((pos[k * per:(k + 1) * per], way[k * per:(k + 1) * per]))
    return tubes(name, runs, radius, thread_skin(name, colour))


def pixels(png):
    """The picture as rows of RGBA from the top down, in the colours written in the file."""
    image = picture(png)
    wide, high = image.size
    data = np.empty(wide * high * 4, np.float32)
    image.pixels.foreach_get(data)
    return data.reshape(high, wide, 4)[::-1]


def inks(art):
    """The few colours of a print, and for each pixel the number of the nearest one. -1 where nothing is printed."""
    covered = art[..., 3] > 0.5
    steps, count = np.unique(np.round(art[..., :3][covered] * 15).astype(int), axis=0, return_counts=True)
    order = np.argsort(-count)
    found = []
    for colour in steps[order][count[order] > max(1, covered.sum() * 0.004)] / 15:
        if all(np.abs(colour - other).max() > 0.2 for other in found):
            found.append(colour)
    found = np.array(found or [[0.0, 0.0, 0.0]])
    nearest = np.stack([((art[..., :3] - c) ** 2).sum(-1) for c in found], -1).argmin(-1)
    return found, np.where(covered, nearest, -1)


def embroidery(name, one, origin, place, angle=38.0, pitch=0.42, longest=6.5):
    """Raised thread over the covered part of the print: straight rows at `angle`, cut into stitches."""
    art = pixels(one["png"])
    high, wide = art.shape[:2]
    left, top, right, bottom = one["box"]
    start = np.array([origin[0] + left, origin[1] + top])
    size = np.array([right - left, bottom - top])
    d = np.array([np.cos(np.radians(angle)), -np.sin(np.radians(angle))])
    n = np.array([-d[1], d[0]])
    corners = np.array([[0, 0], [1, 0], [0, 1], [1, 1]]) * size
    reach, across = corners @ d, corners @ n
    colours, which = inks(art)
    found = {}                                                       # thread colour -> runs as pattern points
    for row, off in enumerate(np.arange(across.min() + pitch / 2, across.max(), pitch)):
        t = np.arange(reach.min(), reach.max(), 0.2)
        spots = n * off + d * t[:, None]
        px = np.floor(spots / size * [wide, high]).astype(int)
        on = (px >= 0).all(1) & (px < [wide, high]).all(1)
        ink = np.full(len(t), -1)
        ink[on] = which[px[on, 1], px[on, 0]]
        edges = np.r_[0, np.flatnonzero(np.diff(ink)) + 1, len(ink)]   # a thread has one colour: cut where it changes
        for a, b in zip(edges[:-1], edges[1:]):
            if ink[a] < 0 or b - a < 3:
                continue
            step = int(longest / 0.2)
            phase = int(step * ((row * 0.382) % 1))                  # stitch ends are spread over the rows, not along the outline
            cuts = [a, *(c for c in range(phase + step * ((a - phase) // step), b - 3, step) if c > a + 3), b - 1]
            for p, q in zip(cuts, cuts[1:]):
                shade = tuple((colours[ink[a]] * 255).round().astype(int).clip(0, 255))
                found.setdefault(shade, []).append(spots[np.linspace(p, q, max(3, int((q - p) / 5) + 2)).round().astype(int)] + start)
    for shade, lines in found.items():
        flat = np.vstack(lines)
        pos, way, _ = place(flat)
        ends = np.cumsum([len(a) for a in lines])[:-1]
        runs = []
        for p, w in zip(np.split(pos, ends), np.split(way, ends)):
            high_ = np.full((len(p), 1), 0.75)
            high_[[0, -1]] = 0.58                                    # a stitch goes into the cloth at its two ends
            runs.append((p + w * high_, w))
        tubes(f"{name} thread", runs, 0.27, thread_skin(f"{name} satin", "#%02x%02x%02x" % shade, 0.4), sides=5)


def label(name, one, origin, place, ground="#f3f1ec", margin=2.0):
    """A woven label sewn on: a flat patch round the print, stitched along its edge."""
    left, top, right, bottom = one["box"]
    x0, y0, x1, y1 = origin[0] + left - margin, origin[1] + top - margin, origin[0] + right + margin, origin[1] + bottom + margin
    cols, rows = max(3, int((x1 - x0) / 2) + 1), max(3, int((y1 - y0) / 2) + 1)
    spots = np.array([(x, y) for y in np.linspace(y0, y1, rows) for x in np.linspace(x0, x1, cols)])
    pos, way, _ = place(spots)
    faces = [(r * cols + c, (r + 1) * cols + c, (r + 1) * cols + c + 1, r * cols + c + 1) for r in range(rows - 1) for c in range(cols - 1)]
    skin = print_layer(cotton(f"{name} label", ground, "twill"), {**one, "process": "woven"}, origin)
    mesh(f"{name} label", pos + way * 0.7, faces, [skin], uvs={"mm": spots})
    inset = [(x0 + 1.0, y0 + 1.0), (x1 - 1.0, y0 + 1.0), (x1 - 1.0, y1 - 1.0), (x0 + 1.0, y1 - 1.0), (x0 + 1.0, y0 + 1.0)]
    lifted = lambda q: (lambda p, w, f: (p + w * 0.75, w, f))(*place(q))
    stitches(f"{name} label sewing", list(zip(inset, inset[1:])), lifted, ground, radius=0.18, pitch=2.2, length=1.6, lift=0.1)


def add_thread(one, origin, place):
    """What a process adds in thread or cloth. Call print_layer() first for every print except a woven label."""
    if one["process"] == "embroidery":
        embroidery(one["id"], one, origin, place)
    elif one["process"] == "woven":
        label(one["id"], one, origin, place)
