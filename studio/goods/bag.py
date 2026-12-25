"""A canvas bag with two handles for the picture studio, lying flat or hanging from a peg.

The shape is worked out from plain formulas, the same each time, with no cloth solver. `make(item, plan)` builds it.
Item keys: `goods` (a row of the brand record), `face` (front or back: the face that is seen), `seed` (other folds),
`fold` (how strong they are, 1 is usual), `hang` (true: it hangs from a wooden stand instead of lying).
Sizes are millimetres. `handle` is how far the top of a handle stands from the mouth, `strap` is its width.
A place on a face is (u, v): u from its left edge as that face is seen, v down from the mouth.
"""
import random
import sys
from math import pi
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from goods import cup, values  # noqa: E402

CANVAS, WOOD = "#e6dcc4", "#a97c50"
THICK, STRAP_THICK = 1.3, 2.4
HEM, EDGE, SEWN = 26.0, 9.0, 58.0       # the hem round the mouth, the blank edge at a seam, how far a handle is sewn down the face
LIFT, PEG = 60.0, 13.0                  # a hanging bag: its foot above the table, the radius of the peg


def layout(goods, seen="front"):
    """The bag's size, and the prints of the face that is seen and of the other one, each inside its face."""
    size = values.size_of(goods)
    if goods["kind"] != "bag":
        raise values.GoodsError(f"{goods['id']}: bag.py makes a bag, not a {goods['kind']}")
    wide, high, handle, strap = (float(size[k]) for k in ("wide", "high", "handle", "strap"))
    if wide < 150 or high < 150 or handle < 80 or not 10 <= strap <= wide / 8:
        raise values.GoodsError(f"{goods['id']}: a bag needs wide and high of 150 mm or more, a handle of 80 mm or more "
                                f"and a strap from 10 mm to an eighth of the width; got {size}")
    if seen not in ("front", "back"):
        raise values.GoodsError(f"{goods['id']}: this bag has a front and a back and no {seen} panel; set `face` to front or back")
    if values.prints_on(goods, "side"):
        raise values.GoodsError(f"{goods['id']}: this bag has no side panel to print on; put the print on the front or the back")
    faces = []
    for face in (seen, "back" if seen == "front" else "front"):
        found = values.prints_on(goods, face)
        for one in found:
            name = f"{goods['id']}: print {one['id']}"
            px, py = cup.png_size(one["png"])
            if abs(px / py / (one["page"][2] / one["page"][3]) - 1) > 0.01:
                raise values.GoodsError(f"{name}: the PNG is {px} by {py} and its page is {one['page'][2]} by {one['page'][3]}; it would be stretched")
            left, top, right, bottom = one["box"]
            if right <= left or left < EDGE - wide / 2 or right > wide / 2 - EDGE or top < HEM or bottom > high - EDGE:
                raise values.GoodsError(f"{name}: it needs {right - left:g} by {bottom - top:g} mm from {top:g} mm below the mouth; "
                                        f"the face has {wide - 2 * EDGE:g} mm between its seams, from {HEM:g} to {high - EDGE:g} mm")
        faces.append(found)
    return {"wide": wide, "high": high, "handle": handle, "strap": strap, "seen": faces[0], "other": faces[1]}


def _step(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def _ridge(u, v, at, angle, long, broad, tall):
    """One soft crease: a ridge of the given length and breadth that fades at both ends."""
    du, dv = u - at[0], v - at[1]
    along, across = du * np.cos(angle) + dv * np.sin(angle), dv * np.cos(angle) - du * np.sin(angle)
    return tall * np.exp(-(across / broad) ** 2 - (along / long) ** 4)


def creases(body, seed, hang):
    """Where the folds are: (place, angle, length, breadth, height). A lying bag keeps marks of being folded;
    a hanging one falls in folds from the two places where its handles hold it."""
    rng, w, h = random.Random(seed), body["wide"], body["high"]
    found = []
    if hang:
        for side in (0.3, 0.7):
            for spread, tall in ((-0.34, 10.0), (0.03, 7.0), (0.38, 8.5)):
                angle = pi / 2 + spread * (1 if side > 0.5 else -1) + rng.uniform(-0.08, 0.08)
                long = h * rng.uniform(0.28, 0.4)
                found.append(((w * side + np.cos(angle) * long * 0.8, np.sin(angle) * long * 0.8), angle, long, rng.uniform(14, 22), tall))
    else:
        found += [((w * 0.5, h * rng.uniform(0.66, 0.74)), rng.uniform(-0.05, 0.05), w * 0.55, 9.0, 3.4),
                  ((w * 0.12, h * 0.84), -0.75, h * 0.24, 11.0, 5.0), ((w * 0.88, h * 0.24), 1.15, h * 0.26, 12.0, 4.6),
                  ((w * 0.2, h * 0.3), 0.9, h * 0.18, 10.0, 3.0), ((w * 0.8, h * 0.8), 0.6, h * 0.2, 11.0, 3.4)]
        for _ in range(12):
            found.append(((rng.uniform(0.08, 0.92) * w, rng.uniform(0.08, 0.95) * h), rng.uniform(-pi, pi), rng.uniform(30, 80),
                          rng.uniform(8, 18), rng.uniform(-1.8, 3.0)))
    return found


def surface(body, seed=1, fold=1.0, hang=False):
    """`at(u, v, layer)`: points in space of the seen layer (0) or the other one (1), for arrays of places.
    Along every row the length on the folded cloth is the length on the flat pattern, so a print keeps its width."""
    w, h = body["wide"], body["high"]
    marks = creases(body, seed, hang)

    def raw(u, v, layer):
        u, v = np.asarray(u, float), np.asarray(v, float)
        side = 2 * u / w - 1                                  # -1 at the left seam, 1 at the right one
        inside = _step(np.minimum(u, w - u) / 40) * _step((h - v) / 40)
        rise = sum(_ridge(u, v, *m) for m in marks) * fold
        half = body["strap"] / 2                              # a sewn foot holds the cloth under it flat
        under_foot = _step((half + 22 - np.abs(np.abs(u - w / 2) - 0.2 * w)) / 18) * _step((SEWN + 36 - v) / 32)
        rise = rise * (1 - under_foot)
        across = u - w / 2 - 1.2 * side * np.sin(pi * v / h)
        if hang:
            grip = 0.2 * w                                    # the handles hold here; cloth beyond them sags
            x = u - w / 2
            sag = 9 * (1 - np.exp(-((x - grip) / 48) ** 2)) * (1 - np.exp(-((x + grip) / 48) ** 2))      # smooth everywhere
            gape = 30 * np.exp(-(v / 75) ** 2) * np.clip(1 - (x / (0.42 * w)) ** 2, 0, 1) * (1 - 0.75 * np.exp(-((np.abs(x) - grip) / 30) ** 2))
            depth = THICK / 2 + gape + inside * np.clip(16 * np.sin(pi * np.clip(v / h, 0, 1)) ** 0.7 + rise * (1 if layer == 0 else 0.4), 0, None)
            z = LIFT + h - v - sag * (1 - v / h) ** 2
            across = across - 13 * side * np.abs(side) * np.clip(1 - v / h, 0, 1) ** 2      # the handles draw the top in
            wave = 11 * np.clip(v / h, 0, 1) ** 2 * np.sin(u / w * 2.6 * pi + seed)     # the foot of the bag is not a ruled line
            return np.stack([across, (-depth if layer == 0 else depth) + wave, z], -1)
        under = THICK / 2 + 0.45 * np.clip(rise, 0, None) * inside
        if layer:
            z = under
        else:
            loft = 3.2 + 5.0 * np.exp(-(v / 55) ** 2) * np.clip(1 - side * side, 0, 1)
            z = under + THICK + inside * np.clip(loft + rise, 0.3, None)
        droop = np.clip(1 - side * side, 0, 1) * np.exp(-(v / 55) ** 2) * (10 if layer == 0 else 1.5)       # the mouth gapes
        uneven = 2.2 * side ** 9 * np.sin(v / h * 9 + seed)                                                    # no sewn edge is a ruled line
        foot = 2.2 * (v / h) ** 12 * np.sin(u / w * 8 + seed * 2)
        return np.stack([across + uneven, h / 2 - v - droop - foot, z], -1)

    us, vs = np.linspace(0, w, 301), np.linspace(0, h, 201)
    tables = {}

    def by_length(layer):
        """For each row, which formula place lies at each length from the middle."""
        if layer not in tables:
            sheet = raw(*np.meshgrid(us, vs), layer)
            run = np.c_[np.zeros(len(vs)), np.cumsum(np.linalg.norm(np.diff(sheet, axis=1), axis=2), axis=1)]
            table = np.array([np.interp(us - w / 2, row - row[150], us) for row in run])
            padded = np.pad(table, ((6, 6), (0, 0)), mode="edge")                   # a seam has no sharp kink: ease it from row to row
            tables[layer] = sum(padded[k:k + len(vs)] for k in range(13)) / 13
        return tables[layer]

    def read(u, v, layer):
        u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
        table = by_length(layer)
        i = np.clip(u / w * 300, 0, 300 - 1e-6)
        j = np.clip(v / h * 200, 0, 200 - 1e-6)
        a, b = i.astype(int), j.astype(int)
        fi, fj = i - a, j - b
        low = table[b, a] * (1 - fi) + table[b, a + 1] * fi
        up = table[b + 1, a] * (1 - fi) + table[b + 1, a + 1] * fi
        return raw(low * (1 - fj) + up * fj, v, layer)

    def at(u, v, layer=0):
        """The two layers are sewn together at the sides: there they are drawn to the same edge, all but their depth."""
        u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
        own = read(u, v, layer)
        edge = np.where(u < w / 2, 0.0, w)
        meet = (read(edge, v, 1 - layer) - read(edge, v, layer)) / 2
        meet[..., 1 if hang else 2] = 0                       # depth is what keeps the layers apart
        return own + meet * (np.abs(2 * u / w - 1) ** 8)[..., None]

    return at


def handle_path(body, at, layer, hang, count=160):
    """The middle line of one handle, from its sewn foot on the left to the one on the right, and which way its width runs."""
    w, h, drop = body["wide"], body["high"], body["handle"]
    grip, half = 0.2 * w, body["strap"] / 2
    over = STRAP_THICK / 2 + THICK / 2 + 0.2                  # from the middle of the cloth to the middle of the strap

    def foot(side, v):
        u = w / 2 + side * grip
        p = at(u, v, layer if hang else 0)
        if hang:
            return p + [0, -over if layer == 0 else over, 0]
        return p + [0, 0, over] if layer == 0 else np.array([p[0], p[1], STRAP_THICK / 2])

    sewn = [foot(-1, v) for v in np.linspace(SEWN, 0, 24)]
    if hang:
        peg_z, peg_y = LIFT + h + drop - PEG, (-17.0 if layer == 0 else 17.0)
        start = sewn[-1]
        rest = PEG + STRAP_THICK / 2
        top = np.array([-rest * 0.93, peg_y, peg_z + rest * 0.36])
        leg = [start + (top - start) * t + [-7 * np.sin(pi * t), 0, 0] for t in np.linspace(0, 1, 40)[1:]]
        bend = [np.array([rest * np.cos(a), peg_y, peg_z + rest * np.sin(a)]) for a in np.linspace(np.radians(158), pi / 2, 14)[1:]]
        half_line = sewn + leg + bend
        line = np.array(half_line + [p * [-1, 1, 1] for p in half_line[::-1][1:]])
    else:
        lean = 18.0 if layer == 0 else -105.0                 # the two handles fall apart, so that both are seen
        mouth_l, mouth_r = sewn[-1], foot(1, 0)
        y0, low = mouth_l[1], STRAP_THICK / 2
        knots = [mouth_l]
        for dx, dy in ((-8, 0.3), (-3, 0.63), (grip * 0.3, 0.88), (grip * 0.65, 0.98), (grip, 1.0), (grip * 1.35, 0.98), (grip * 1.7, 0.88), (2 * grip + 3, 0.63),
                       (2 * grip + 8, 0.3)):
            knots.append(np.array([-grip + dx + lean * dy ** 2, y0 + drop * dy, low]))
        knots.append(mouth_r)
        k = [2 * knots[0] - knots[1], *knots, 2 * knots[-1] - knots[-2]]
        loop = [0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)
                for a, b, c, d in zip(k, k[1:], k[2:], k[3:]) for t in np.linspace(0, 1, 18)[1:]]
        for p in loop:                                        # the strap comes down off the bag onto the table just past the mouth
            off = _step((p[1] - y0) / 45)
            p[2] = low + (p[2] - low) + (1 - off) * max(0.0, (mouth_l[2] if p[0] < 0 else mouth_r[2]) - low)
        if layer == 0:                                        # the front handle rises only where it crosses the back one
            below = handle_path(body, at, 1, hang, 600)[0]
            for p in loop:
                near = np.min(np.hypot(*(below[:, :2] - p[:2]).T))
                p[2] = max(p[2], STRAP_THICK / 2 + STRAP_THICK * 1.15 * _step((body["strap"] * 1.6 - near) / (body["strap"] * 0.6)))
        line = np.array(sewn + loop + [foot(1, v) for v in np.linspace(0, SEWN, 24)[1:]])
    run = np.r_[0, np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]
    fine = np.linspace(0, run[-1], max(count, int(run[-1] / 4)))
    line = np.stack([np.interp(fine, run, line[:, i]) for i in range(3)], 1)
    along = np.gradient(line, axis=0)
    along /= np.linalg.norm(along, axis=1)[:, None]
    if hang:                                                  # flat on the face at its foot, turned to lie flat over the peg
        turn = _step((line[:, 2] - (LIFT + h)) / (drop * 0.85))
        wide_way = np.stack([1 - turn, turn * np.where(layer == 0, 1, 1), np.zeros_like(turn)], 1)
    else:
        wide_way = np.cross(along, [0, 0, 1])
    wide_way -= along * np.sum(wide_way * along, 1)[:, None]
    wide_way /= np.maximum(np.linalg.norm(wide_way, axis=1), 1e-9)[:, None]
    return line, wide_way * half, fine


# ---- in Blender -----------------------------------------------------------------------------------------------------

def _strap(cloth, name, line, side, run, skin):
    """A webbing strap: a flat band with rounded edges along the line."""
    along = np.gradient(line, axis=0)
    face = np.cross(side, along)
    face /= np.linalg.norm(face, axis=1)[:, None]
    ring = [(-1, -0.25), (-0.93, -0.5), (0.93, -0.5), (1, -0.25), (1, 0.25), (0.93, 0.5), (-0.93, 0.5), (-1, 0.25)]
    points = np.concatenate([line + side * a + face * (b * STRAP_THICK) for a, b in ring])
    n, m, half = len(line), len(ring), np.linalg.norm(side[0])
    uvs = np.array([(a * half + half, s) for a, _ in ring for s in run])
    faces = [(j * n + i, j * n + i + 1, (j + 1) % m * n + i + 1, (j + 1) % m * n + i) for j in range(m) for i in range(n - 1)]
    faces += [tuple(j * n for j in range(m))[::-1], tuple(j * n + n - 1 for j in range(m))]
    cloth.mesh(name, points, faces, [skin], uvs={"mm": uvs})
    return face


def _stitch_strap(cloth, name, line, side, out, run, colour):
    """Two rows of thread along the strap, on the side that is seen."""
    def place(spots):
        spots = np.asarray(spots, float)
        pick = lambda values_: np.stack([np.interp(spots[:, 1], run, values_[:, i]) for i in range(3)], 1)
        way = pick(out)
        return pick(line) + pick(side) * spots[:, 0:1] + way * STRAP_THICK / 2, way, np.ones(len(spots), bool)

    cloth.stitches(name, [[(a, 2.0), (a, run[-1] - 2.0)] for a in (-0.7, 0.7)], place, colour, radius=0.25)


def _stand(body):
    """A wooden stand with one peg, so that a hanging bag hangs from something."""
    import bmesh
    import bpy
    from mathutils import Matrix, Vector
    top = LIFT + body["high"] + body["handle"] - PEG
    wood = studio.material("stand", colour=WOOD, rough=0.5, grain=0.35, grain_mm=1.2)  # noqa: F821

    def rod(name, radius, a, b):
        a, b = np.array(a, float), np.array(b, float)
        mesh, bm = bpy.data.meshes.new(name), bmesh.new()
        way = Vector(b - a)
        place = Matrix.Translation(Vector((a + b) / 2 * studio.MM)) @ way.to_track_quat("Z", "Y").to_matrix().to_4x4()  # noqa: F821
        bmesh.ops.create_cone(bm, cap_ends=True, segments=48, radius1=radius * studio.MM, radius2=radius * studio.MM,  # noqa: F821
                              depth=way.length * studio.MM, matrix=place)  # noqa: F821
        bm.to_mesh(mesh)
        bm.free()
        mesh.materials.append(wood)
        thing = bpy.data.objects.new(name, mesh)
        bpy.context.collection.objects.link(thing)
        soft = thing.modifiers.new("edge", "BEVEL")
        soft.width, soft.segments, soft.limit_method = 2.5 * studio.MM, 3, "ANGLE"  # noqa: F821

    rod("pole", 17.0, (0, 95, 0), (0, 95, top + 45))
    rod("peg", PEG, (0, 90, top), (0, -38, top))
    rod("foot", 115.0, (0, 95, 0), (0, 95, 16))


def make(item, plan):
    from goods import cloth
    goods, hang = item["goods"], bool(item.get("hang"))
    body = layout(goods, item.get("face", "front"))
    w, h = body["wide"], body["high"]
    at = surface(body, int(item.get("seed", 1)), float(item.get("fold", 1.0)), hang)
    colour = plan.get("colours", {}).get(goods.get("cloth"), goods.get("cloth", CANVAS))
    shade = lambda k: "#" + "".join(f"{int(int(colour[i:i + 2], 16) * k):02x}" for i in (1, 3, 5))
    thread = shade(0.8)

    cols, rows = int(w / 3) + 1, int(h / 3) + 1
    u, v = (a.ravel() for a in np.meshgrid(np.linspace(0, w, cols), np.linspace(0, h, rows)))
    grid = [(r * cols + c, (r + 1) * cols + c, (r + 1) * cols + c + 1, r * cols + c + 1) for r in range(rows - 1) for c in range(cols - 1)]
    for layer, prints in ((0, body["seen"]), (1, body["other"])):
        skin = cloth.cotton(f"canvas {layer}", colour, "canvas")
        for one in prints:
            if one["process"] != "woven":
                cloth.print_layer(skin, one, (w / 2, 0))
        pattern = np.stack([u if layer == 0 else w - u, v], 1)
        sheet = cloth.mesh(f"bag {layer}", at(u, v, layer), [f if layer == 0 else f[::-1] for f in grid], [skin], uvs={"mm": pattern})
        solid = sheet.modifiers.new("thick", "SOLIDIFY")
        solid.thickness, solid.offset, solid.use_even_offset = THICK * studio.MM, 0.0, False  # noqa: F821

    def place(spots, lift=THICK / 2):
        """Pattern places on the seen face, as positions, ways out and whether they are on the face."""
        su, sv = np.asarray(spots, float).T
        here = at(su, sv)
        way = np.cross(at(su, sv + 0.5) - here, at(su + 0.5, sv) - here)
        way /= np.linalg.norm(way, axis=1)[:, None]
        way *= np.where(way[:, 1 if hang else 2] * (-1 if hang else 1) < 0, -1, 1)[:, None]
        return here + way * lift, way, (su >= 0) & (su <= w) & (sv >= 0) & (sv <= h)

    for one in body["seen"]:
        cloth.add_thread(one, (w / 2, 0), place)
    seam = cloth.thread_skin("bag seam", shade(0.9), 0.85)
    down, over = np.linspace(0, h, 140), np.linspace(0, w, 120)
    edge = [np.c_[np.zeros(140), down], np.c_[over, np.full(120, h)], np.c_[np.full(140, w), down[::-1]]]
    ring = np.concatenate(edge)
    mid = (at(ring[:, 0], ring[:, 1], 0) + at(ring[:, 0], ring[:, 1], 1)) / 2
    mid[:, 2] = np.maximum(mid[:, 2], 1.9)
    way = np.tile([0.0, -1.0, 0.0] if hang else [0.0, 0.0, 1.0], (len(mid), 1))
    cloth.tubes("seam", [(mid, way)], 1.7, seam, sides=10)
    for layer in (0, 1):
        rim = at(over, np.full(120, 1.0), layer)
        cloth.tubes(f"hem {layer}", [(rim, np.tile([0.0, -1.0, 0.0] if hang else [0.0, 0.0, 1.0], (120, 1)))], 1.25, seam, sides=10)
    cloth.stitches("bag sewing", [[(2, 5), (w - 2, 5)], [(2, HEM - 3), (w - 2, HEM - 3)], [(6, HEM), (6, h - 6)],
                                  [(w - 6, HEM), (w - 6, h - 6)], [(6, h - 6), (w - 6, h - 6)]], place, thread)

    web = cloth.cotton("webbing", shade(0.985), "twill")
    for layer in (0, 1):
        line, side, run = handle_path(body, at, layer, hang)
        face = _strap(cloth, f"handle {layer}", line, side, run, web)
        up = np.array([0.0, -1.0 if layer == 0 else 1.0, 0.0] if hang else [0.0, 0.0, 1.0])
        if np.mean(face @ up) < 0:
            face = -face
        _stitch_strap(cloth, f"handle sewing {layer}", line, side, face, run, thread)
    for side in (-1, 1):                                      # the sewn foot of each front handle: a box and a cross
        x0, x1 = (w / 2 + side * 0.2 * w + k * (body["strap"] / 2 - 2.5) for k in (-1, 1))
        y0, y1 = HEM + 3, SEWN - 3
        lines = [[(x0, y0), (x1, y0)], [(x0, y1), (x1, y1)], [(x0, y0), (x0, y1)], [(x1, y0), (x1, y1)], [(x0, y0), (x1, y1)], [(x1, y0), (x0, y1)]]
        cloth.stitches(f"box {side}", lines, lambda s: place(s, THICK / 2 + STRAP_THICK + 0.3), shade(0.72), radius=0.33)
    if hang:
        _stand(body)
