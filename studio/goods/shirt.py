"""A T-shirt lying flat: back or front up, short or long sleeve, with its seams, ribbed collar, stitches and prints.

The shape comes from drape.py. Here the two solved panels are made into cloth: air between them taken out, hem and
cuffs opened, seams pressed in, then dressed. The finished surface is kept, so another colour costs only the render.
"""
import sys
from math import pi
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cloth  # noqa: E402
import drape  # noqa: E402
import values  # noqa: E402

FINISH = 7                                                           # change it when the finished surface changes
LOFT = 5.0                                                           # mm the upper panel rests above the lower one
CREASE = 1.6                                                         # how much taller than solved the folds are shown
RIDGE = 0.45                                                          # share of each laid crease added as a ridge


def edges_of(faces):
    e = np.sort(np.concatenate([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]]), 1)
    found, back, count = np.unique(e, axis=0, return_inverse=True, return_counts=True)
    return found, back.reshape(3, -1).T, count


def outlines_of(faces, layer):
    """All edges, the open ones (collar, hem, cuffs) and the sewn ones where the two panels meet."""
    found, per_face, count = edges_of(faces)
    total = np.zeros(len(found))
    for k in range(3):
        np.add.at(total, per_face[:, k], layer)
    return found, found[count == 1], found[(count == 2) & (total == 1)]


def subdivide(co, uv, faces, layer):
    found, per_face, _ = edges_of(faces)
    n = len(co)
    co = np.vstack([co, (co[found[:, 0]] + co[found[:, 1]]) / 2])
    uv = np.vstack([uv, (uv[found[:, 0]] + uv[found[:, 1]]) / 2])
    a, b, c = faces.T
    ab, bc, ca = (per_face + n).T
    faces = np.concatenate([np.stack(t, 1) for t in ((a, ab, ca), (ab, b, bc), (ca, bc, c), (ab, bc, ca))])
    return co, uv, faces, np.tile(layer, 4)


def smooth(co, pairs, move, times, amount):
    degree = np.maximum(np.bincount(pairs.ravel(), minlength=len(co)), 1)[:, None]
    for _ in range(times):
        total = np.zeros_like(co)
        for k in (0, 1):
            np.add.at(total, pairs[:, k], co[pairs[:, 1 - k]])
        co = np.where(move[:, None], co + amount * (total / degree - co), co)
    return co


def normals(co, faces):
    across = np.cross(co[faces[:, 1]] - co[faces[:, 0]], co[faces[:, 2]] - co[faces[:, 0]])
    out = np.zeros_like(co)
    for k in range(3):
        np.add.at(out, faces[:, k], across)
    return out / np.maximum(np.linalg.norm(out, axis=1), 1e-12)[:, None]


def flatten_air(z, where, wide=55.0, cell=6.0):
    """The solver leaves air between the panels. Take out what is broader than a fold; the folds stay as they were."""
    at = (where - where.min(0)) / cell + 40
    size = tuple((at.max(0) + 42).astype(int))
    total, count = np.zeros(size), np.zeros(size)
    i, f = at.astype(int), at - at.astype(int)
    corners = [(a, b, (f[:, 0] if a else 1 - f[:, 0]) * (f[:, 1] if b else 1 - f[:, 1])) for a in (0, 1) for b in (0, 1)]
    for a, b, w in corners:
        np.add.at(total, (i[:, 0] + a, i[:, 1] + b), w * z)
        np.add.at(count, (i[:, 0] + a, i[:, 1] + b), w)
    soft = np.exp(-2 * (pi * wide / cell) ** 2 * (np.fft.fftfreq(size[0])[:, None] ** 2 + np.fft.rfftfreq(size[1])[None, :] ** 2))

    def blur(grid):
        return np.fft.irfft2(np.fft.rfft2(grid) * soft, s=size)

    broad = blur(total) / np.maximum(blur(count), 1e-6)
    return z - sum(w * broad[i[:, 0] + a, i[:, 1] + b] for a, b, w in corners)


def open_mouths(co, uv, faces, layer, pattern):
    """Hem and cuffs: give the lower panel its own edge again, a little under and inside the upper one."""
    mouths = [(pattern.hem, np.array([0.0, -1.0]))]
    for side in (1.0, -1.0):
        d = (pattern.top - pattern.outer) / np.linalg.norm(pattern.top - pattern.outer)
        mouths.append((pattern.cuff * [side, 1], d * [side, 1]))
    shared = np.zeros(len(co), bool)
    shared[np.unique(faces[layer == 0])] = True
    below = np.zeros(len(co), bool)
    below[np.unique(faces[layer == 1])] = True
    shared &= below
    for line, inward in mouths:
        ids = np.flatnonzero(shared)
        ids = ids[drape.seg_dist(uv[ids], line) < 0.3]
        ends = np.minimum(np.linalg.norm(uv[ids] - line[0], axis=1), np.linalg.norm(uv[ids] - line[-1], axis=1))
        by = np.clip((ends - 2) / 18, 0, 1)[:, None]                 # closed at the two sewn corners
        copy = co[ids] + np.c_[inward[0] * 2.6 * by, -inward[1] * 2.6 * by, -1.6 * by]
        copy[:, 2] = np.maximum(copy[:, 2], 0.3)
        remap = np.arange(len(co))
        remap[ids] = len(co) + np.arange(len(ids))
        faces[layer == 1] = remap[faces[layer == 1]]
        co[ids, 2] += 0.5 * by[:, 0]
        co, uv = np.vstack([co, copy]), np.vstack([uv, uv[ids]])
        shared = np.r_[shared, np.zeros(len(ids), bool)]
    return co, uv, faces


def unglue(co, uv, faces, layer):
    """A triangle edge from one sewn edge to another belongs to both panels: give each its own middle point."""
    for side, lift in ((0, 0.5), (1, -0.5)):
        other = np.zeros(len(co), bool)
        other[np.unique(faces[layer != side])] = True
        owners = {}
        for k in np.flatnonzero(layer == side):
            f = faces[k]
            for a, b in ((f[0], f[1]), (f[1], f[2]), (f[2], f[0])):
                owners.setdefault((min(a, b), max(a, b)), []).append(k)
        tri, panel, points, places, busy = faces.tolist(), layer.tolist(), [], [], set()
        for (a, b), ks in owners.items():
            if len(ks) == 2 and other[a] and other[b] and not busy.intersection(ks):
                m = len(co) + len(points)
                points.append((co[a] + co[b]) / 2 + [0, 0, lift])
                places.append((uv[a] + uv[b]) / 2)
                for k in ks:
                    f = tri[k]
                    tri[k] = [m if v == b else v for v in f]
                    tri.append([m if v == a else v for v in f])
                    panel.append(side)
                busy.update(ks)
        if points:
            co, uv = np.vstack([co, points]), np.vstack([uv, places])
        faces, layer = np.array(tri), np.array(panel)
    return co, uv, faces, layer


def sewn_distance(uv, seam):
    """Pattern distance from each point to the nearest sewn point, up to about 40 mm."""
    cells = {}
    for p in seam:
        cells.setdefault((int(p[0] // 40), int(p[1] // 40)), []).append(p)
    far = np.full(len(uv), 99.0)
    keys = (uv // 40).astype(int)
    order = np.lexsort(keys.T)
    for group in np.split(order, np.flatnonzero(np.any(np.diff(keys[order], axis=0), 1)) + 1):
        i, j = keys[group[0]]
        close = [p for a in (-1, 0, 1) for b in (-1, 0, 1) for p in cells.get((i + a, j + b), [])]
        if close:
            for part in np.array_split(group, len(group) // 500 + 1):
                far[part] = np.linalg.norm(uv[part][:, None] - np.array(close)[None], axis=2).min(1)
    return far


def along(q, line):
    """Distance from points to a polyline, and how far along it the nearest place is."""
    best, at, run = np.full(len(q), 1e9), np.zeros(len(q)), 0.0
    for a, b in zip(line[:-1], line[1:]):
        d = b - a
        length = np.linalg.norm(d)
        if length < 1e-6:
            continue
        t = np.clip(((q - a) @ d) / (d @ d), 0, 1)
        far = np.linalg.norm(q - a - t[:, None] * d, axis=1)
        closer = far < best
        best[closer], at[closer] = far[closer], run + t[closer] * length
        run += length
    return best, at


def parallel(line, mm, towards):
    """The polyline moved `mm` to the side of the point `towards`."""
    line = drape.resample(line, 4.0)
    d = np.gradient(line, axis=0)
    n = np.stack([-d[:, 1], d[:, 0]], 1) / np.maximum(np.linalg.norm(d, axis=1), 1e-9)[:, None]
    if np.dot(towards - line[len(line) // 2], n[len(line) // 2]) < 0:
        n = -n
    return line + n * mm


def seams(pattern):
    """Seam lines with their strength, and the rows of thread."""
    cuff = 24 if pattern.sleeve == "short" else 52
    joins, rows = [], []
    body = np.array([0, 300]) * pattern.k
    for s in (np.array([1.0, 1.0]), pattern.flip):
        chest, arm = body * s, (pattern.top + pattern.outer + pattern.inner + pattern.pit) / 4 * s
        joins += [(parallel(pattern.shoulder * s, 9, chest), 1.0), (pattern.armhole * s, 1.0), (parallel(pattern.side * s, 8, chest), 0.6),
                  (parallel(pattern.under * s, 7, arm), 0.5), (parallel(np.array([pattern.top, pattern.outer]) * s, 8, arm), 0.7)]
        rows += [parallel(pattern.armhole * s, 3.6, chest), parallel(pattern.shoulder * s, 12.8, chest)]
        if pattern.sleeve == "short":
            rows += [parallel(pattern.cuff * s, m, arm) for m in (18.5, 23.5)]
    rows += [parallel(pattern.hem, m, body) for m in (20.5, 26)]
    return joins, rows, cuff


def relief(q, pattern):
    """Height in mm over the simulated sheet: seam ridges, the hem and cuff folded double, the pull of the thread."""
    joins, rows, cuff = seams(pattern)
    high = np.full(len(q), 0.45)                                     # half the thickness of the jersey
    for line, much in joins:
        d, s = along(q, line)
        pucker = 1 + 0.35 * np.sin(s / 3.1) * np.sin(s / 7.7 + 2) + 0.25 * np.sin(s / 13.0)
        high += much * (0.75 * np.exp(-((d - 2.2) / 1.7) ** 2) * pucker - 0.75 * np.exp(-(d / 0.9) ** 2))
    d, s = along(q, pattern.hem)
    high += 0.75 / (1 + np.exp(np.minimum((d - 28.5) / 0.8, 40))) + 0.18 * np.sin(s / 4.3) * np.sin(s / 11) * np.exp(-((d - 23) / 8) ** 2)
    for side in (np.array([1.0, 1.0]), pattern.flip):
        d, s = along(q, pattern.cuff * side)
        if pattern.sleeve == "short":
            high += 0.75 / (1 + np.exp(np.minimum((d - cuff) / 0.8, 40))) + 0.18 * np.sin(s / 4.1) * np.sin(s / 9) * np.exp(-((d - 21) / 7) ** 2)
        else:
            high -= 0.7 * np.exp(-((d - cuff) / 1.1) ** 2)
    for line in rows:
        d, _ = along(q, line)
        high -= 0.32 * np.exp(-(d / 0.8) ** 2)
    d, _ = along(q, pattern.neck(0)[0])                              # the seam that joins the collar
    high -= 0.8 * np.exp(-((d - 1.0) / 1.2) ** 2)
    return high


def gather(co, pattern, reach=170.0, much=0.22):
    """A ribbed cuff draws a long sleeve in towards its end."""
    for side in (np.array([1.0, -1.0]), np.array([-1.0, -1.0])):     # the two sleeves, in table places
        top, outer, inner = pattern.top * side, pattern.outer * side, pattern.inner * side
        middle = (outer + inner) / 2
        along = (outer - top) / np.linalg.norm(outer - top)
        across = np.array([-along[1], along[0]])
        rel = co[:, :2] - middle
        back, off = -rel @ along, rel @ across
        near = np.clip(1 - back / reach, 0, 1) ** 2 * (back > -40) * np.clip((95 - np.abs(off)) / 20, 0, 1)
        co[:, :2] -= across * (off * much * near)[:, None]


def finish(shape):
    """The draped panels as finished cloth: points and pattern places in mm, triangles, and the panel of each."""
    kept = values.kept("shirt-cloth", {**shape, "drape": drape.VERSION, "finish": FINISH}, ".npz")
    if kept.exists():
        with np.load(kept) as data:
            return {k: data[k] for k in ("co", "uv", "faces", "layer")}
    data, pattern = drape.settled(shape), drape.Pattern(shape)
    co, uv, faces, layer = data["co"], data["uv"], data["faces"], data["layer"]
    upper, lower = np.zeros(len(co), bool), np.zeros(len(co), bool)
    upper[np.unique(faces[layer == 0])] = True
    lower[np.unique(faces[layer == 1])] = True
    seam = uv[upper & lower]
    inwards = np.concatenate([np.linalg.norm(part[:, None] - seam[None], axis=2).min(1) for part in np.array_split(uv, 60)])
    level = 2.4 + LOFT * np.clip(inwards / 45, 0, 1) ** 0.6
    folds = np.zeros(len(co))
    folds[upper] = flatten_air(co[upper, 2], uv[upper])
    ridges = drape.field(uv, pattern)[1] * np.clip(inwards / 30, 0, 1)    # the folds it was laid down with, to see
    folds = folds * CREASE + ridges * RIDGE
    co[:, 2] = np.where(upper, 1.6 + np.logaddexp(0, (level + folds - 1.6) * 1.2) / 1.2, 1.2)
    free = np.ones(len(co), bool)
    free[np.unique(outlines_of(faces, layer)[1])] = False
    co[:, 2] = smooth(co * [0, 0, 1], edges_of(faces)[0], free, 2, 0.5)[:, 2]     # no crinkles narrower than 30 mm
    co, uv, faces = open_mouths(co, uv, faces.copy(), layer, pattern)
    for _ in range(3):
        co, uv, faces, layer = unglue(co, uv, faces, layer)
    for _ in range(2):
        co, uv, faces, layer = subdivide(co, uv, faces, layer)
        every, rim, sewn = outlines_of(faces, layer)
        for chain in (rim, sewn):                                    # no zigzag along edges
            on = np.zeros(len(co), bool)
            on[chain] = True
            co = smooth(co, chain, on, 12, 0.5)
        edge = np.zeros(len(co), bool)
        edge[rim] = edge[sewn] = True
        for _ in range(4):                                           # facets go, folds stay
            for amount in (0.55, -0.57):                             # across the sheet only: sliding would bend the print
                step = smooth(co, every, ~edge, 1, amount) - co
                way = normals(co, faces)
                co = co + way * (step * way).sum(1)[:, None]
    every, rim, sewn = outlines_of(faces, layer)
    top_ids = np.unique(faces[layer == 0])
    both = np.intersect1d(top_ids, np.unique(faces[layer == 1]))
    far = sewn_distance(uv, uv[both])
    on = np.zeros(len(co), bool)
    on[rim] = True
    co = smooth(co, every, (far < 11) & ~on, 40, 0.5)
    on = np.zeros(len(co), bool)
    on[sewn] = True
    co = smooth(co, sewn, on, 30, 0.5)
    co[:, 2] = np.maximum(co[:, 2], 0.9)
    top = cloth.Surface(co, uv, faces[layer == 0])                   # the lower panel never shows through at a seam
    under = np.setdiff1d(np.arange(len(co))[far < 40], top_ids)
    above = top(uv[under])[0][:, 2]
    co[under, 2] = np.minimum(co[under, 2], np.maximum(0.4, above - 1.2 * np.minimum(far[under] / 4, 1)))
    co = co + normals(co, faces) * (0.45 + (relief(uv, pattern) - 0.45) * np.clip((far - 2.5) / 4, 0, 1))[:, None]
    co[:, 2] = np.maximum(co[:, 2], 0.25)
    if pattern.sleeve == "long":
        gather(co, pattern)
    np.savez_compressed(kept, co=co, uv=uv, faces=faces, layer=layer)
    return {"co": co, "uv": uv, "faces": faces, "layer": layer}


def lip(name, co, uv, faces, layer, skins):
    """The shirt itself, with a turned edge at the openings so that the cloth has thickness there."""
    rim = outlines_of(faces, layer)[1]
    nrm = normals(co, faces)
    ids = np.unique(rim)
    below = -np.ones(len(co), int)
    below[ids] = len(co) + np.arange(len(ids))
    wanted = {tuple(e) for e in rim.tolist()}
    walls, panel = [], []
    for k, f in enumerate(faces.tolist()):
        for a, b in ((f[0], f[1]), (f[1], f[2]), (f[2], f[0])):
            if tuple(sorted((a, b))) in wanted:
                walls.append([b, a, int(below[a]), int(below[b])])
                panel.append(int(layer[k]))
    points = np.vstack([co, co[ids] - nrm[ids] * 0.85])
    points[:, 2] = np.maximum(points[:, 2], 0.15)
    cloth.mesh(name, points, faces.tolist() + walls, skins, np.r_[layer, panel], {"mm": np.vstack([uv, uv[ids] + [0, 1.0]])})


def band(name, outer, inner, place, skin, shift=0.8):
    """A ribbed band, at the collar or at the end of a long sleeve: a strip of its own, thicker than the body."""
    a, b = drape.resample(outer, 0.25), drape.resample(inner, 0.25)
    ns, nt = len(drape.resample(outer, 0.3)), 36
    k = np.linspace(0, 1, ns)
    lo, hi = (np.stack([np.interp(k, np.linspace(0, 1, len(p)), p[:, j]) for j in (0, 1)], 1) for p in (a, b))
    t = np.linspace(0, 1, nt)
    q = (lo + [0, shift])[:, None, :] * (1 - t[None, :, None]) + hi[:, None, :] * t[None, :, None]
    pos, way, _ = place(q.reshape(-1, 2))
    s = np.linspace(0, np.linalg.norm(np.diff(outer, axis=0), axis=1).sum(), ns)
    body = np.clip(np.sin(pi * np.clip(t, 0.015, 0.985)), 0, 1) ** 0.42
    ribs = np.abs(np.sin(pi * s / 2.1)) ** 0.6
    high = (0.25 + 2.1 * body)[None, :] + (ribs[:, None] - 0.6) * 0.62 * body[None, :]
    mm = np.stack([np.repeat(s[:, None], nt, 1) * 0.4, np.tile(t * 22, (ns, 1))], 2).reshape(-1, 2)
    faces = np.arange((ns - 1) * nt).reshape(ns - 1, nt)[:, :-1].ravel()
    cloth.mesh(name, pos + way * high.reshape(-1, 1), np.stack([faces, faces + nt, faces + nt + 1, faces + 1], 1).tolist(), [skin], uvs={"mm": mm})


def fuzz(name, co, faces, layer, colour):
    """Loose cotton ends that stand off the edges."""
    rng = np.random.default_rng(3)
    _, rim, sewn = outlines_of(faces, layer)
    chain = np.vstack([rim, sewn])
    pick = chain[rng.integers(0, len(chain), 7000)]
    k = rng.random(len(pick))[:, None]
    p = co[pick[:, 0]] * (1 - k) + co[pick[:, 1]] * k
    d = normals(co, faces)[pick[:, 0]] + rng.normal(0, 0.7, p.shape)
    d /= np.linalg.norm(d, axis=1)[:, None]
    tip = p + d * rng.uniform(0.5, 1.8, len(p))[:, None]
    side = np.cross(d, [0, 0, 1.0])
    side /= np.maximum(np.linalg.norm(side, axis=1), 1e-6)[:, None]
    points = np.stack([p - side * 0.04, p + side * 0.04, tip], 1).reshape(-1, 3)
    cloth.mesh(name, points, np.arange(len(points)).reshape(-1, 3).tolist(), [cloth.thread_skin(f"{name} fuzz", colour, 1.0)], smooth=False)


def side_label(one, pattern, place):
    """A small woven label caught in the side seam, on the wearer's left."""
    side = 1 if pattern.face == "front" else -1
    left, top, right, bottom = one["box"]
    wide, high, n = right - left, bottom - top, 24
    k = np.linspace(0, 1, n)
    y = pattern.pit[1] + top - 2 + (high + 4) * k
    edge, _, _ = place(np.stack([np.full(n, side * (pattern.pit[0] - 1.5)), y], 1))
    t = np.linspace(-1.5, wide + 3, n)
    p = edge[:, None, :] + t[None, :, None] * np.array([side * 0.995, -0.06, 0])
    drop = np.clip(t / 9, 0, 1)
    p[:, :, 2] = edge[:, None, 2] * (1 - drop) * 0.8 + 0.9 + 0.5 * np.sin(k * 5)[:, None] * drop
    across = t if side > 0 else wide + 1.5 - t                       # it reads from the left whichever side it hangs on
    mm = np.stack([np.broadcast_to(across - 1.5, (n, n)), np.broadcast_to(-2 + (high + 4) * k[:, None], (n, n))], 2).reshape(-1, 2)
    at = np.arange((n - 1) * n).reshape(n - 1, n)[:, :-1].ravel()
    faces = np.stack([at, at + n, at + n + 1, at + 1], 1).tolist()
    skin = cloth.print_layer(cloth.cotton(f"{one['id']} label", "#f3f1ec", "twill"), {**one, "box": [0, 0, wide, high]}, (0, 0))
    cloth.mesh(f"{one['id']} label", p.reshape(-1, 3), faces, [skin], uvs={"mm": mm})


def on_cloth(one, origin, place):
    """How wide the print is along the cloth, at five heights: (least, most) in mm."""
    left, top, right, bottom = one["box"]
    found = []
    for y in np.linspace(top, bottom, 7)[1:-1]:
        spots = np.stack([np.linspace(left, right, 240) + origin[0], np.full(240, origin[1] + y)], 1)
        found.append(float(np.linalg.norm(np.diff(place(spots)[0], axis=0), axis=1).sum()))
    return min(found), max(found)


def thread_colour(colour):
    parts = [int(colour[i:i + 2], 16) for i in (1, 3, 5)]
    towards, much = (255, 0.1) if sum(parts) < 330 else (0, 0.07)
    return "#%02x%02x%02x" % tuple(round(c + (towards - c) * much) for c in parts)


def make(item, plan):
    goods = item["goods"]
    shape = drape.shape_of(goods, item)
    pattern, data = drape.Pattern(shape), finish(shape)
    co, uv, faces, layer = data["co"] + [0, shape["long"] / 2, 0], data["uv"], data["faces"], data["layer"]
    name, colour = goods["id"], goods["cloth"]
    origin = (0.0, drape.top_of(shape["face"], shape["long"]))
    rows = values.prints_on(goods, shape["face"])
    front = cloth.cotton(f"{name} upper", colour, "jersey")
    for one in rows:
        if one["process"] != "woven":
            cloth.print_layer(front, one, origin)
    lip(name, co, uv, faces, layer, [front, cloth.cotton(f"{name} lower", colour, "jersey")])
    place = cloth.Surface(co, uv, faces[layer == 0])
    rib = cloth.cotton(f"{name} rib", colour, "jersey")
    band(f"{name} collar", *pattern.neck(0), place, rib)
    if shape["face"] == "front":                                     # through the opening the inside of the back collar shows
        band(f"{name} back collar", *pattern.neck(1), cloth.Surface(co, uv, faces[layer == 1], -1.0), rib)
    if shape["sleeve"] == "long":
        up_out = (pattern.top - pattern.outer) / np.linalg.norm(pattern.top - pattern.outer)
        up_in = (pattern.pit - pattern.inner) / np.linalg.norm(pattern.pit - pattern.inner)
        for side in (np.array([1.0, 1.0]), pattern.flip):
            band(f"{name} cuff", np.array([pattern.outer + up_out * 52, pattern.inner + up_in * 52]) * side,
                 np.array([pattern.outer - up_out * 0.8, pattern.inner - up_in * 0.8]) * side, place, rib, 0)
    seam = uv[np.intersect1d(np.unique(faces[layer == 0]), np.unique(faces[layer == 1]))]

    def clear(spots):                                                # no thread on a sewn edge
        pos, way, found = place(spots)
        return pos, way, found & (sewn_distance(spots, seam) > 2.5)

    cloth.stitches(f"{name} sewing", seams(pattern)[1], clear, thread_colour(colour))
    fuzz(name, co, faces, layer, thread_colour(colour))
    for one in rows:
        cloth.add_thread(one, origin, place)
        least, most = on_cloth(one, origin, place)
        print(f"print {one['id']} of {name}: asked {one['width_mm']:.1f} mm wide, {least:.1f} to {most:.1f} mm along the cloth")
    for one in values.prints_on(goods, "side"):
        side_label(one, pattern, place)
