"""Cut, sew and drape a T-shirt laid flat on the table. The values, checks and the cache key need no Blender.

Pattern places are mm: x to the right as the viewer sees it, y down, the shoulder point of the neck at y = 0.
Layer 0 is the panel that looks up, layer 1 the panel on the table. Folds come from the cloth solver: the rest
shape holds extra length across each crease line, and the sleeve ends are pushed a little. The pattern is drawn
for a 580 by 720 shirt and scaled to the size asked for.

Run as a script inside its own Blender: blender -b --factory-startup -P drape.py -- shape.json out.npz
"""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import values  # noqa: E402

VERSION = 4                                                          # change it when the solved shape changes
BASE = (580.0, 720.0)                                                # chest (flat, side to side) and length of the drawn pattern
LIMITS = {"chest": (380, 760), "long": (520, 900)}
SLEEVES = {"short": (112, 168, 168), "long": (150, 520, 104)}        # out, down and width of the sleeve
NECK = {"back": 24, "front": 84}                                     # how deep the neck seam dips
EDGE = 6.0                                                           # mm between mesh points


def top_of(face, long):
    """Pattern y of the collar seam in the middle of a face: the top edge that a print is measured from."""
    return 0.99 * NECK[face] * long / BASE[1]


def shape_of(goods, item):
    """Everything that decides the drape, checked."""
    size = values.size_of(goods)
    name = goods["id"]
    for key, (low, high) in LIMITS.items():
        if not isinstance(size[key], (int, float)) or not low <= size[key] <= high:
            raise values.GoodsError(f"{name}: {key} must be {low} to {high} mm, not {size[key]}")
    if size["sleeve"] not in SLEEVES:
        raise values.GoodsError(f"{name}: a sleeve is {' or '.join(SLEEVES)}, not {size['sleeve']}")
    face = item.get("face") or next((p["face"] for p in goods.get("prints", ()) if p["face"] in NECK), "back")
    if face not in NECK:
        raise values.GoodsError(f"{name}: a shirt lies with its back or its front up, not {face}")
    fold, seed = item.get("fold", 1.0), item.get("seed", 0)
    if not 0 <= fold <= 2:
        raise values.GoodsError(f"{name}: fold must be 0 to 2, not {fold}")
    zones = []
    for one in values.prints_on(goods, face):
        left, top, right, bottom = one["box"]
        y0 = top_of(face, size["long"])
        if max(-left, right) > size["chest"] / 2 - 10 or top < 0 or y0 + bottom > size["long"] - 35:
            raise values.GoodsError(f"{name}: print {one['id']} does not fit on the {face}; make it smaller or move it")
        zones.append([round(left, 1), round(y0 + top, 1), round(right, 1), round(y0 + bottom, 1)])
    for one in values.prints_on(goods, "side"):                      # a label caught in the side seam
        left, top, right, bottom = one["box"]
        if one["process"] != "woven" or right - left > 30 or top < 0 or bottom > size["long"] - 320:
            raise values.GoodsError(f"{name}: the side takes a woven label up to 30 mm wide on the seam, not {one['id']} as asked")
    return{"chest": size["chest"], "long": size["long"], "sleeve": size["sleeve"], "face": face, "seed": int(seed), "fold": float(fold), "zones": zones}


def cache_file(shape):
    return values.kept("shirt-drape", {**shape, "version": VERSION}, ".npz")


def curve(a, b, c, d, n=60):
    k = np.linspace(0, 1, n)[:, None]
    a, b, c, d = (np.array(p, float) for p in (a, b, c, d))
    return (1 - k) ** 3 * a + 3 * (1 - k) ** 2 * k * b + 3 * (1 - k) * k * k * c + k ** 3 * d


class Pattern:
    """The cut pieces of one size, in mm."""

    def __init__(self, shape):
        self.shape, self.face, self.sleeve = shape, shape["face"], shape["sleeve"]
        self.k = np.array([shape["chest"] / BASE[0], shape["long"] / BASE[1]])
        half, long = BASE[0] / 2, BASE[1]
        self.half, self.long = half, long
        out, down, wide = SLEEVES[self.sleeve]
        reach = (out * out + down * down) ** 0.5
        x, y = half + 18 + out, 66 + down
        ix, iy = x - down / reach * wide, y + out / reach * wide
        self.top, self.outer, self.inner, self.pit = (np.array(p, float) * self.k for p in ((half + 18, 66), (x, y), (max(ix, half + 7), iy), (half, 268)))
        flip = np.array([-1.0, 1.0])
        self.shoulder = np.vstack([curve((98, 0), (160, 18), (240, 34), (half + 10, 58)) * self.k, [self.top]])
        self.armhole = np.vstack([[self.top], curve((half + 10, 58), (half - 4, 130), (half - 6, 200), (half, 268)) * self.k])
        self.hem = curve((half, long - 8), (half / 2, long + 4), (-half / 2, long + 4), (-half, long - 8)) * self.k
        self.side = np.array([self.pit, np.array((half, long - 8)) * self.k])
        self.under = np.array([self.inner, self.pit])
        self.cuff = np.array([self.outer, self.inner])
        self.flip = flip

    def neck(self, layer):
        """The collar seam and the open edge above it, for one layer."""
        dip = NECK["back"] if (layer == 0) == (self.face == "back") else NECK["front"]
        rib = curve((-98, 0), (-62, dip * 1.32), (62, dip * 1.32), (98, 0)) * self.k
        inner = curve((-80, -9), (-52, (dip - 22) * 1.32), (52, (dip - 22) * 1.32), (80, -9)) * self.k
        return rib, inner

    def parts(self, layer):
        """Outline of one layer as (polyline, welded), right half first, and the inside seams."""
        rib, inner = self.neck(layer)
        right = [(np.array([inner[-1], np.array((98, 0)) * self.k]), True), (self.shoulder, True), (np.array([self.top, self.outer]), True),
                 (self.cuff, False), (self.under, True), (self.side, True)]
        left = [(p[::-1] * self.flip, w) for p, w in right[::-1]]
        outline = right + [(self.hem, False)] + left + [(inner, False)]
        return outline, [self.armhole, self.armhole * self.flip, rib]


def resample(p, step):
    seg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    at = np.linspace(0, seg[-1], max(1, int(round(seg[-1] / step))) + 1)
    return np.stack([np.interp(at, seg, p[:, 0]), np.interp(at, seg, p[:, 1])], 1)


def seg_dist(q, p):
    """Distance of each point q to the polyline p."""
    best = np.full(len(q), 1e9)
    for a, b in zip(p[:-1], p[1:]):
        d = b - a
        t = np.clip(((q - a) @ d) / max(d @ d, 1e-9), 0, 1)
        best = np.minimum(best, np.linalg.norm(q - a - t[:, None] * d, axis=1))
    return best


def inside(q, poly):
    x, y = q[:, 0], q[:, 1]
    hit = np.zeros(len(q), bool)
    for (ax, ay), (bx, by) in zip(poly, np.roll(poly, -1, 0)):
        with np.errstate(divide="ignore", invalid="ignore"):
            hit ^= ((ay > y) != (by > y)) & (x < (bx - ax) * (y - ay) / (by - ay) + ax)
    return hit


def mesh_layer(pattern, layer, rng, step=EDGE):
    from mathutils import Vector
    from mathutils.geometry import delaunay_2d_cdt
    outline, inner_lines = pattern.parts(layer)
    pts = [q for p, _ in outline for q in resample(p, step)[:-1]]
    n_out = len(pts)
    edges = [(i, (i + 1) % n_out) for i in range(n_out)]
    poly = np.array(pts)
    welded = [True] * n_out                                          # hem and cuffs are held shut while solving, and opened later
    for p in inner_lines:
        r = resample(p, step)
        keep = r[np.min(np.linalg.norm(r[:, None] - poly[None], axis=2), axis=1) > step * 0.55]
        if len(keep) < 2:
            continue
        base = len(pts)
        pts.extend(keep)
        welded.extend([False] * len(keep))
        edges.extend((base + i, base + i + 1) for i in range(len(keep) - 1) if np.linalg.norm(keep[i + 1] - keep[i]) < step * 1.6)
    lo, hi = poly.min(0), poly.max(0)
    grid = np.concatenate([np.stack([xs, np.full(len(xs), y)], 1) for k, y in enumerate(np.arange(lo[1], hi[1], step * 0.866))
                           for xs in [np.arange(lo[0] + (k % 2) * step / 2, hi[0], step)]])
    grid = grid + rng.uniform(-0.22, 0.22, grid.shape) * step        # irregular, so no fold follows the mesh
    grid = grid[inside(grid, poly)]
    d = np.full(len(grid), 1e9)
    for p in [p for p, _ in outline] + inner_lines:
        d = np.minimum(d, seg_dist(grid, p))
    every = [Vector((float(x), float(y))) for x, y in np.vstack([np.array(pts), grid[d > step * 0.6]])]
    verts, _, faces, orig, _, _ = delaunay_2d_cdt(every, edges, [], 0, 1e-5)
    verts = np.array(verts)
    faces = np.array([f for f in faces if len(f) == 3])
    faces = faces[inside(verts[faces].mean(1), poly)]
    a, b = verts[faces[:, 1]] - verts[faces[:, 0]], verts[faces[:, 2]] - verts[faces[:, 0]]
    faces = faces[np.abs(a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]) > 1.0]   # flat slivers along straight edges glue far points
    weld = np.array([any(k < n_out and welded[k] for k in o) for o in orig])
    used = np.zeros(len(verts), bool)
    used[faces] = True
    remap = np.cumsum(used) - 1
    return verts[used], remap[faces], weld[used]


def sew(pattern):
    rng = np.random.default_rng(7)
    (va, fa, wa), (vb, fb, wb) = mesh_layer(pattern, 0, rng), mesh_layer(pattern, 1, rng)
    ia = np.flatnonzero(wa)
    join = -np.ones(len(vb), int)
    for j in np.flatnonzero(wb):                                     # both outlines come from the same curves: join by place
        d = np.linalg.norm(va[ia] - vb[j], axis=1)
        if d.min() < 0.05:
            join[j] = ia[d.argmin()]
    new = np.where(join >= 0, join, 0)
    new[join < 0] = len(va) + np.arange((join < 0).sum())
    uv = np.vstack([va, vb[join < 0]])
    weld = np.zeros(len(uv), bool)
    weld[join[join >= 0]] = True
    depth = np.r_[np.zeros(len(va), int), np.ones((join < 0).sum(), int)]
    faces = np.vstack([fa, new[fb]])
    layer = np.r_[np.zeros(len(fa), int), np.ones(len(fb), int)]
    p = uv[faces] * [1, -1]
    e1, e2 = p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]
    up = e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0] > 0
    flip = np.where(layer == 0, ~up, up)
    faces[flip] = faces[flip][:, ::-1]
    return uv, faces, layer, depth, weld


def creases(sleeve):
    """Each crease: x, y, direction in degrees (0 is across), half length, width and extra length."""
    found = [(-236, 262, -38, 85, 34, 9), (-215, 318, -30, 100, 40, 7), (232, 278, 34, 95, 36, 9), (205, 342, 24, 85, 44, 6),
             (-322, 236, -52, 55, 26, 5), (330, 222, 47, 60, 26, 5),
             (-70, 468, 9, 175, 62, 4.2), (95, 548, -13, 160, 55, 4.8), (-120, 612, 16, 130, 46, 5), (160, 655, -6, 110, 40, 3.5),
             (20, 62, 4, 120, 46, 2.2), (-205, 505, 62, 90, 42, 4), (222, 468, -66, 85, 40, 3.5),
             (-175, 692, 78, 36, 26, 3), (65, 700, 96, 34, 28, 2.5), (232, 688, 108, 30, 22, 2.5),
             (-190, 565, -28, 95, 48, 5.5), (205, 600, 34, 85, 45, 5),
             (-20, 640, -7, 150, 52, 3.5), (130, 440, -38, 80, 44, 3.2), (-120, 395, 27, 75, 40, 3)]
    if sleeve == "long":
        found += [(s * x, y, s * a, 48, 28, 6) for s in (-1, 1) for x, y, a in ((362, 250, 30), (392, 380, -18), (415, 470, 14))]
    return found


def field(uv, pattern):
    """Rest-shape offset in mm and a small starting lift that says which way each crease folds."""
    shape = pattern.shape
    drawn = uv / pattern.k
    move, lift = np.zeros_like(uv), np.zeros(len(uv))
    rng = np.random.default_rng(shape["seed"])
    for x, y, angle, half, wide, extra in creases(pattern.sleeve):
        if shape["seed"]:                                            # another hand laid it down: other places, other ways, some folds gone
            x, y, angle, extra = x + rng.uniform(-75, 75), y + rng.uniform(-75, 75), angle + rng.uniform(-50, 50), extra * rng.choice([0, 0.8, 1.1, 1.4])
        if pattern.face == "front" and abs(x) < 130 and y < 130:     # the neck opening is there
            continue
        a = np.array([np.cos(np.radians(angle)), np.sin(np.radians(angle))])
        n = np.array([-a[1], a[0]])
        rel = drawn - [x, y]
        t, s = rel @ a, rel @ n
        env = np.exp(-(t / half) ** 4) * np.exp(-(s / (1.6 * wide)) ** 2)
        wide *= 0.8
        extra *= 3.0 * shape["fold"] * (1.6 if y > 430 else 1.0)
        move += n * (extra * 0.5 * np.tanh(s / (0.45 * wide)) * env)[:, None]
        lift += extra * 0.8 * np.exp(-(s / (0.42 * wide)) ** 2) * np.exp(-(t / half) ** 4)
    keep = np.ones(len(uv))
    for left, top, right, bottom in shape["zones"]:                  # no extra length under a print: it would stretch the artwork
        dx = np.maximum(np.maximum(left - 8 - uv[:, 0], uv[:, 0] - right - 8), 0)
        dy = np.maximum(np.maximum(top - 8 - uv[:, 1], uv[:, 1] - bottom - 8), 0)
        keep = np.minimum(keep, np.clip(np.hypot(dx, dy) / 45, 0, 1))
    return move * keep[:, None], lift * (0.25 + 0.75 * keep)


def world(uv, z):
    return np.stack([uv[:, 0], -uv[:, 1], z], 1) * 0.001


def warp(uv, pattern):
    """Nothing is laid by a ruler: sides and hem wander a few mm."""
    drawn = uv / pattern.k
    x, y, half = drawn[:, 0], drawn[:, 1], pattern.half
    out = uv.copy()
    for s in (-1, 1):
        near = np.exp(-((x - s * half) / 70.0) ** 2) * np.clip((y - 270) / 90, 0, 1)
        out[:, 0] -= s * near * (5 + 6.0 * np.sin(y / 61 + (1.3 if s < 0 else 3.9)) + 2.2 * np.sin(y / 26 + s))
    low = np.clip((y - 600) / 120, 0, 1) ** 2
    out[:, 1] += low * (6.0 * np.sin(x / 73 + 0.6) + 2.4 * np.sin(x / 31) + x * 0.006)
    return out


def pins(uv, pattern):
    """The sleeve ends are held and pushed down a little, which creases the armpit."""
    weight, goal = np.zeros(len(uv)), uv.copy()
    for s in (-1, 1):
        side = uv * [s, 1]
        cuff = seg_dist(side, pattern.cuff) < 16
        angle = np.radians(11.0 if s > 0 else 9.0) * (0.15 if pattern.sleeve == "long" else 1.0) * min(pattern.shape["fold"], 1.2)
        pivot = (pattern.top + pattern.pit) / 2
        turn = np.array([[np.cos(angle), -np.sin(angle)], [np.sin(angle), np.cos(angle)]])
        moved = (side[cuff] - pivot) @ turn.T + pivot
        axis = (pattern.outer - pattern.inner) / np.linalg.norm(pattern.outer - pattern.inner)
        along = (side[cuff] - pattern.inner) @ axis
        moved += (np.sin(along / 34.0 + s) * 3.2)[:, None] * ((pattern.outer - pattern.top) / np.linalg.norm(pattern.outer - pattern.top))
        weight[cuff], goal[cuff] = 1, moved * [s, 1]
    return weight, goal


def solve(name, start, faces, rest, goal, weight, weld, frames):
    """One run of Blender's cloth solver, in metres. It empties the scene, so it has a Blender of its own."""
    import bpy
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    scene = bpy.context.scene
    bpy.ops.mesh.primitive_plane_add(size=4)
    table = bpy.context.object
    table.modifiers.new("c", "COLLISION")
    table.collision.thickness_outer, table.collision.cloth_friction = 0.0012, 22
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(start.tolist(), [], faces.tolist())
    thing = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(thing)
    bpy.context.view_layer.objects.active = thing
    thing.shape_key_add(name="start")
    for key_name, co in (("rest", rest), ("goal", goal)):
        thing.shape_key_add(name=key_name).data.foreach_set("co", co.astype(np.float32).ravel())
    pushed = thing.data.shape_keys.key_blocks["goal"]
    for frame, value in ((1, 0.0), (int(frames * 0.6), 1.0)):
        pushed.value = value
        pushed.keyframe_insert("value", frame=frame)
    pin = thing.vertex_groups.new(name="pin")
    for i in np.flatnonzero(weight > 0):
        pin.add([int(i)], float(weight[i]), "REPLACE")
    apart = thing.vertex_groups.new(name="self")
    apart.add(np.flatnonzero(~weld).tolist(), 1.0, "REPLACE")
    apart.add(np.flatnonzero(weld).tolist(), 0.0, "REPLACE")
    cloth = thing.modifiers.new("cloth", "CLOTH")
    s = cloth.settings
    s.quality, s.mass, s.air_damping = 8, 0.55 / len(start), 4.0
    s.tension_stiffness = s.compression_stiffness = 80.0
    s.shear_stiffness = 32.0
    s.bending_model, s.bending_stiffness, s.bending_damping = "ANGULAR", 6.0, 1.0
    s.tension_damping = s.compression_damping = s.shear_damping = 8
    s.rest_shape_key = thing.data.shape_keys.key_blocks["rest"]
    if (weight > 0).any():
        s.vertex_group_mass, s.pin_stiffness = "pin", 1.0
    c = cloth.collision_settings
    c.collision_quality, c.distance_min = 3, 0.0012
    c.use_self_collision, c.self_distance_min, c.self_friction = True, 0.0012, 10
    cloth.point_cache.frame_start, cloth.point_cache.frame_end = 1, frames
    scene.frame_start, scene.frame_end = 1, frames
    for f in range(1, frames + 1):
        scene.frame_set(f)
    co = np.empty(len(start) * 3, np.float32)
    thing.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.vertices.foreach_get("co", co)
    return co.reshape(-1, 3).astype(float)


def drape(shape, out):
    pattern = Pattern(shape)
    uv, faces, layer, depth, weld = sew(pattern)
    move, lift = field(uv, pattern)
    weight, goal = pins(uv, pattern)
    near = np.full(len(uv), 1e9)
    for p, joined in pattern.parts(0)[0]:
        if joined:
            near = np.minimum(near, seg_dist(uv, p))
    taper = np.clip(near / 28.0, 0, 1) ** 0.5                        # the two layers meet at the sewn edges
    level = np.where(depth == 0, 3.4 + 2.2 * taper, 3.4 - 2.0 * taper)
    z = level + np.where(weld, 0, lift)
    start = world(warp(uv, pattern), z)
    rest = world(warp(uv, pattern) + move, level)
    first = solve("drive", start, faces, rest, world(warp(goal, pattern), z), weight, weld, 60)
    final = solve("settle", first, faces, rest, first, np.zeros(len(uv)), weld, 45)
    if not np.isfinite(final).all() or np.abs(final).max() > 2:
        raise values.GoodsError("the cloth solver blew up; try another seed or less fold")
    part = Path(out).with_suffix(".part.npz")
    np.savez_compressed(part, co=final * 1000, uv=uv, faces=faces, layer=layer)
    part.replace(out)


def settled(shape):
    """The draped mesh of this shape, from the cache or from a new solver run."""
    out = cache_file(shape)
    if not out.exists():
        import bpy
        ask = out.with_suffix(".json")
        ask.write_text(json.dumps(shape))
        done = subprocess.run([bpy.app.binary_path, "-b", "--factory-startup", "--python-exit-code", "1", "--python", __file__, "--", str(ask), str(out)],
                              capture_output=True, text=True)
        if done.returncode or not out.exists():
            raise values.GoodsError("the drape failed:\n" + "\n".join((done.stdout + done.stderr).splitlines()[-20:]))
    with np.load(out) as data:
        return {k: data[k] for k in ("co", "uv", "faces", "layer")}


if __name__ == "__main__":
    ask_, out_ = sys.argv[sys.argv.index("--") + 1:]
    drape(json.loads(Path(ask_).read_text()), out_)
