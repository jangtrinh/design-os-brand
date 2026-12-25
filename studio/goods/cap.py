"""A five-panel cap: a stiff front, four more panels, a button, eyelets, a strap at the back and a curved cloth visor.

Millimetres. x to the right, -y is where the visor points, z up. The angle `th` runs round the head from the front,
`t` from 0 at the rim to 1 at the button. The shape and the checks need no Blender.

A print on the front, back or side is measured on the cloth: across from the middle of the face, down from the button.
"""
import sys
from math import cos, pi, radians, sin, tan
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import drape  # noqa: E402
import values  # noqa: E402

LIMITS = {"round": (500, 660), "front": (85, 130)}
SEAMS = [radians(a) for a in (58, 118, 180, -118, -58)]
PANELS = (("front", -58, 58, 0), ("side", 58, 118, 90), ("back", 118, 242, 180), ("right", -118, -58, -90))
VISOR_TURN, VISOR_LONG, VISOR_HALF = radians(62), 74.0, 1.8
LOOKING = {"front": 0.0, "back": 180.0, "side": -90.0}              # turn so that this face looks to the camera


class Crown:
    def __init__(self, around, front):
        self.k = around / 580.0
        self.a, self.b = 84.0 * self.k, 100.0 * self.k               # half width and half length of the head
        self.top = front + 23.0

    def rim_front(self, x):
        """Height of the lower edge at the front, which the visor shares."""
        return self.k * 30.0 - self.k * 21.0 * (x / (80.0 * self.k)) ** 2

    def rim_z(self, th):
        th = np.abs((th + pi) % (2 * pi) - pi)
        front = self.rim_front(self.a * np.sin(np.minimum(th, radians(61))))
        edge = self.rim_front(self.a * sin(radians(61)))
        deg = np.degrees(th)
        back = np.interp(deg, [61, 85, 105, 140, 180], [edge, 4.0 * self.k, 1.5 * self.k, 6.0 * self.k, 9.0 * self.k])
        return np.where(deg <= 61, front, back)

    def plain(self, th, t):
        c = np.cos(th)
        full = 0.70 - 0.19 * np.clip(c, 0, 1) ** 1.5 + 0.06 * np.clip(-c, 0, 1)      # the front stands up, the back falls away
        r = np.clip(np.cos(t * pi / 2), 0, 1) ** full
        s = np.clip(np.sin(t * pi / 2), 0, 1) ** 0.98
        low = self.rim_z(th)
        return np.stack([self.a * np.sin(th) * r, -self.b * np.cos(th) * r + 6.0 * (1 - r), low + (self.top - low) * s], -1)

    def normal(self, th, t):
        t = np.clip(t, 0.0, 0.985)
        d = 1e-4
        n = np.cross(self.plain(th + d, t) - self.plain(th - d, t), self.plain(th, t + d) - self.plain(th, np.maximum(t - d, 0)))
        return n / (np.linalg.norm(n, axis=-1, keepdims=True) + 1e-12)

    def point(self, th, t, off=0.0):
        """On the cloth, `off` mm out from it: seams pull in, panels stand out a little, and it is nowhere quite even."""
        th, t = np.broadcast_arrays(np.asarray(th, float), np.asarray(t, float))
        base = self.plain(th, t)
        radius = np.hypot(base[..., 0], base[..., 1] - 6.0) + 1e-6
        near = np.full(th.shape, 1e9)
        for seam in SEAMS:
            near = np.minimum(near, np.abs((th - seam + pi) % (2 * pi) - pi) * radius)
        fade = np.clip((1 - t) * 6, 0, 1)
        deg = np.degrees((th + pi) % (2 * pi) - pi)
        edges = [-180, -118, -58, 58, 118, 180]
        k = np.clip(np.searchsorted(edges, deg, side="right") - 1, 0, 4)
        lo, hi = np.take(edges, k), np.take(edges, k + 1)
        puff = 1.6 * np.sin(pi * np.clip((deg - lo) / (hi - lo), 0, 1)) * np.sin(pi * np.clip(t, 0, 1))
        uneven = 0.9 * np.sin(3 * th + 7 * t) * np.sin(5 * t * pi + 2 * th) + 0.5 * np.sin(7 * th - 11 * t + 1.3)
        side = np.clip(np.abs(deg) / 58 - 0.6, 0, 1)                 # soft panels behind the stiff front
        push = puff - 1.3 * np.exp(-(near / 2.0) ** 2) * fade + uneven * np.sin(pi * np.clip(t, 0, 1)) * (0.2 + side)
        return base + self.normal(th, t) * (push + off)[..., None]

    def low(self, th):
        """Where the cloth begins: at the back it opens in an arch above the strap."""
        off = np.abs((th % (2 * pi)) - pi) / radians(34)
        return np.where(off < 1, 0.34 * np.sqrt(np.clip(1 - off ** 2, 0, 1)), 0.0)


class Panel:
    """The flat pattern of one face of the crown, and the `place` function that puts pattern places on the cloth."""

    def __init__(self, crown, middle):
        self.crown, self.middle = crown, radians(middle)
        self.ts, self.dth = np.linspace(0, 0.985, 240), np.linspace(-radians(72), radians(72), 289)
        p = crown.point(self.middle + self.dth[None, :], self.ts[:, None])
        up = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p[:, 144], axis=0), axis=1))]
        self.down = up[-1] - up                                      # mm below the button, for each t
        run = np.concatenate([np.zeros((len(self.ts), 1)), np.cumsum(np.linalg.norm(np.diff(p, axis=1), axis=2), axis=1)], 1)
        self.across = run - run[:, 144:145]

    def pattern(self, th, t):
        """(x, y) in the pattern for angles and heights on the crown."""
        th, t = np.broadcast_arrays(th, t)
        rows = np.clip(np.interp(t, self.ts, np.arange(len(self.ts))), 0, len(self.ts) - 1.001)
        cols = np.clip(np.interp((th - self.middle + pi) % (2 * pi) - pi, self.dth, np.arange(len(self.dth))), 0, len(self.dth) - 1.001)
        i, j = rows.astype(int), cols.astype(int)
        f, g = rows - i, cols - j
        x = ((1 - f) * ((1 - g) * self.across[i, j] + g * self.across[i, j + 1]) + f * ((1 - g) * self.across[i + 1, j] + g * self.across[i + 1, j + 1]))
        return np.stack([x, np.interp(t, self.ts, self.down)], -1)

    def angles(self, spots):
        spots = np.asarray(spots, float)
        t = np.interp(spots[:, 1], self.down[::-1], self.ts[::-1])
        rows = np.clip(np.interp(t, self.ts, np.arange(len(self.ts))), 0, len(self.ts) - 1.001)
        i, f = rows.astype(int), rows - rows.astype(int)
        dth = np.array([(1 - w) * np.interp(x, self.across[k], self.dth) + w * np.interp(x, self.across[k + 1], self.dth)
                        for x, k, w in zip(spots[:, 0], i, f)])
        return self.middle + dth, t

    def __call__(self, spots):
        th, t = self.angles(spots)
        return self.crown.point(th, t), self.crown.normal(th, t), np.ones(len(th), bool)

    def bridged(self, spots):
        """For a sewn label: it is stiff and goes over the seam instead of into it."""
        th, t = self.angles(spots)
        way = self.crown.normal(th, t)
        return self.crown.plain(th, t) + way * 2.0, way, np.ones(len(th), bool)


def shape_of(goods, item):
    """The size and the face of the cap, with every print checked against its panel."""
    size = values.size_of(goods)
    name = goods["id"]
    for key, (low, high) in LIMITS.items():
        if not isinstance(size[key], (int, float)) or not low <= size[key] <= high:
            raise values.GoodsError(f"{name}: {key} must be {low} to {high} mm, not {size[key]}")
    face = item.get("face", "front")
    if face not in values.FACES["cap"]:
        raise values.GoodsError(f"{name}: a cap has no face called {face}")
    crown = Crown(size["round"], size["front"])
    for where, middle, reach in (("front", 0, 56), ("back", 180, 56), ("side", 90, 28)):
        rows = values.prints_on(goods, where)
        if not rows:
            continue
        panel = Panel(crown, middle)
        for one in rows:
            left, top, right, bottom = one["box"]
            lowest = panel.down[np.searchsorted(panel.ts, 0.38 if where == "back" else 0.07)]   # above the opening, above the rim stitches
            if top < 14 or bottom > lowest:
                raise values.GoodsError(f"{name}: print {one['id']} must lie between 14 and {lowest:.0f} mm below the button on the {where}")
            th, _ = panel.angles([(x, y) for x in (left, right) for y in (top, bottom)])
            if np.abs(th - panel.middle).max() > radians(reach):
                raise values.GoodsError(f"{name}: print {one['id']} is wider than the {where} of the cap")
    return {"round": size["round"], "front": size["front"], "face": face}


def grid(rows, cols, flip=False):
    a = np.arange(rows * cols).reshape(rows, cols)
    faces = np.stack([a[:-1, :-1], a[:-1, 1:], a[1:, 1:], a[1:, :-1]], -1).reshape(-1, 4)
    return (faces[:, ::-1] if flip else faces).tolist()


def sheet(cloth, name, crown, degrees, off, skin, uv_of, flip=False, rows=120):
    """A piece of the crown between two angles."""
    th = np.radians(np.linspace(*degrees, int((degrees[1] - degrees[0]) * 1.6) + 1))
    low = crown.low(th)
    t = low + (1 - low) * np.linspace(0, 1, rows)[:, None]
    p = crown.point(th[None, :], t, off)
    p[-1] = crown.point(0.0, 1.0, off)
    cloth.mesh(name, p.reshape(-1, 3), grid(rows, len(th), flip), [skin], uvs={"mm": uv_of(th[None, :], t).reshape(-1, 2)})


def body(cloth, crown, goods, skin, lining):
    """The panels, their prints, the lining, the edge and the sweatband."""
    name = goods["id"]
    round_uv = lambda th, t: np.stack(np.broadcast_arrays(th * 90.0, t * 150.0), -1)  # noqa: E731
    for where, lo, hi, middle in PANELS:
        panel = Panel(crown, middle)
        rows = values.prints_on(goods, where) if where != "right" else []
        outer = skin if not rows else cloth.cotton(f"{name} {where}", goods["cloth"], "twill")
        for one in rows:
            if one["process"] != "woven":
                cloth.print_layer(outer, one, (0, 0))
        sheet(cloth, f"{name} {where}", crown, (lo, hi), 0.0, outer, panel.pattern)
        for one in rows:
            cloth.add_thread(one, (0, 0), panel.bridged if one["process"] == "woven" else panel)
    sheet(cloth, f"{name} inside", crown, (-180, 180), -1.9, lining, round_uv, flip=True, rows=60)
    th = np.radians(np.linspace(-180, 180, 577))
    rim = [crown.point(th, crown.low(th) + step, 0.0) for step in (0.0, 0.01)]
    inner = crown.point(th, crown.low(th), -1.9)
    mid, out = (rim[0] + inner) / 2, rim[0] - inner
    half = np.linalg.norm(out, axis=1, keepdims=True) / 2
    out /= 2 * half
    down = rim[0] - rim[1]
    down /= np.linalg.norm(down, axis=1, keepdims=True)
    lip = np.stack([mid + out * half * np.cos(a) + down * half * np.sin(a) for a in np.linspace(0, pi, 8)])
    cloth.mesh(f"{name} edge", lip.reshape(-1, 3), grid(8, len(th), True), [skin], uvs={"mm": np.stack(np.broadcast_arrays(th * 90.0, np.arange(8)[:, None] * 0.6), -1).reshape(-1, 2)})
    th = np.linspace(-radians(145), radians(145), 420)
    band = [crown.point(th, np.full_like(th, t), -2.0 - deep) for t, deep in ((0.004, 0.2), (0.012, 1.4), (0.10, 1.6), (0.19, 1.3), (0.198, 0.0))]
    cloth.mesh(f"{name} sweatband", np.concatenate(band), grid(5, len(th), True), [lining],
               uvs={"mm": np.stack(np.broadcast_arrays(th * 90.0, np.arange(5)[:, None] * 8.0), -1).reshape(-1, 2)})


def trims(cloth, crown, goods, skin, thread):
    """Seam stitching, eyelets, the button and the strap."""
    name = goods["id"]

    def place(spots):
        th, t = spots[:, 0] / 90.0, spots[:, 1] / 150.0
        return crown.point(th, t), crown.normal(th, t), np.ones(len(th), bool)

    lines = []
    u = np.linspace(0, 1, 60)
    for seam in SEAMS:
        for hand in (-1, 1):
            start = 0.02 if abs(seam) < radians(150) else 0.37
            t = start + (0.93 - start) * u
            base = crown.plain(np.full_like(u, seam), t)
            th = seam + hand * 2.8 / (np.hypot(base[:, 0], base[:, 1] - 6.0) + 3.0)
            lines.append(np.stack([th * 90.0, t * 150.0], 1))
    for low in (0.028, 0.062):                                       # round the foot of the crown
        th = np.linspace(-radians(180), radians(180), 400)
        t = np.maximum(low, crown.low(th) + low)
        lines.append(np.stack([th * 90.0, t * 150.0], 1))
    cloth.stitches(f"{name} sewing", lines, place, thread, radius=0.34, pitch=3.6, length=2.8, lift=0.1)
    sewn = cloth.thread_skin(f"{name} eyelet", thread)
    dark = cloth.thread_skin(f"{name} hole", "#35332f", 0.9)
    for deg in (88, 150, -88, -150):
        th, t = np.array(radians(deg)), np.array(0.70)
        at, n = crown.point(th, t, 0.35), crown.normal(th, t)
        x = np.cross(n, [0, 0, 1.0])
        x /= np.linalg.norm(x)
        y = np.cross(x, n)
        ring = np.array([at + 3.0 * (cos(w) * x + sin(w) * y) for w in np.linspace(0, 2 * pi, 27)])
        cloth.tubes(f"{name} eyelet", [(ring, np.tile(n, (27, 1)))], 0.85, sewn, sides=8)
        disc = [at + 0.05 * n + 2.6 * (cos(w) * x + sin(w) * y) for w in np.linspace(0, 2 * pi, 24, endpoint=False)]
        cloth.mesh(f"{name} eyelet hole", disc, [list(range(24))], [dark], smooth=False)
    top = crown.plain(np.array(0.0), np.array(1.0))
    w, a = np.meshgrid(np.linspace(0, pi / 2, 14), np.linspace(0, 2 * pi, 40), indexing="ij")
    r = 8.0 * np.clip(np.cos(w), 0, 1) ** 0.7
    button = np.stack([top[0] + r * np.cos(a), top[1] + r * np.sin(a), top[2] - 0.6 + 4.8 * np.sin(w)], -1).reshape(-1, 3)
    cloth.mesh(f"{name} button", button, grid(14, 40), [skin], uvs={"mm": button[:, :2]})
    th = np.linspace(pi - radians(38), pi + radians(38), 90)
    foot = crown.rim_z(th)
    ring = np.stack([(crown.a + 0.8) * np.sin(th), -(crown.b + 0.8) * np.cos(th), np.zeros_like(th)], -1)
    n = np.stack([np.sin(th) / crown.a, -np.cos(th) / crown.b, np.zeros_like(th)], -1)
    n /= np.linalg.norm(n, axis=1, keepdims=True)
    section = [(-0.9, 1.0), (0.3, 0.6), (1.0, 2.0), (1.0, 14.0), (0.3, 15.4), (-0.9, 15.0), (-0.9, 1.0)]
    strap = np.concatenate([ring + n * o + np.array([0, 0, 1.0]) * (foot + z)[:, None] for o, z in section])
    cloth.mesh(f"{name} strap", strap, grid(len(section), len(th)), [skin],
               uvs={"mm": np.stack(np.broadcast_arrays(th * 90.0, np.arange(len(section))[:, None] * 4.0), -1).reshape(-1, 2)})


def visor(cloth, crown, goods, skin, thread):
    """A curved visor of cloth over a stiff core, with rows of stitching that follow its edge."""
    name, k = goods["id"], crown.k
    s = np.sin(np.linspace(-pi / 2, pi / 2, 260)) * 0.9995
    th = s * VISOR_TURN
    near = np.stack([crown.a * np.sin(th), -crown.b * np.cos(th)], 1)
    far = near * (1 - 0.025 * np.abs(s[:, None]) ** 6) + np.stack([2.0 * k * np.sin(th), -VISOR_LONG * k * np.clip(1 - s ** 2, 0, 1) ** 0.55], 1)
    start = near * 0.965

    def height(xy):
        head = -crown.b * np.sqrt(np.clip(1 - (xy[:, 0] / crown.a) ** 2, 0, 1))
        return crown.rim_front(xy[:, 0]) - tan(radians(7)) * np.maximum(head - xy[:, 1], 0)

    tip = crown.a * sin(VISOR_TURN)
    half = lambda x: 0.3 + (VISOR_HALF - 0.3) * np.sqrt(np.clip((tip - np.abs(x)) / 6.0, 0, 1))  # noqa: E731  the two sheets close at the tips
    rows, cols = 110, len(s)
    out = np.gradient(far, axis=0)
    out = np.stack([out[:, 1], -out[:, 0]], -1)
    out /= np.linalg.norm(out, axis=1, keepdims=True) + 1e-12
    out *= np.sign((out * (far - near * 0.6)).sum(1, keepdims=True) + 1e-9)
    lines = []                                                       # rows of thread that run along the edge until they meet the crown
    for inset in (4.0, 9.5, 15.0, 20.5, 26.0, 31.5):
        row = far - out * inset * k
        clear = row[:, 1] < -crown.b * np.sqrt(np.clip(1 - (row[:, 0] / crown.a) ** 2, 0, 1)) - 2.5
        clear &= np.abs(row[:, 0]) < crown.a * sin(VISOR_TURN) - 3
        lines.append(row[clear])
    v = np.linspace(0, 1, rows)
    flat = start[None] + (far - start)[None] * v[:, None, None]
    spots = flat.reshape(-1, 2)
    pinch = np.min([drape.seg_dist(spots, line) for line in lines], axis=0)
    dent = -0.45 * np.exp(-(pinch / 1.3) ** 2)                       # each row of thread pinches the cloth
    z, thick = height(spots), half(spots[:, 0])
    top = np.column_stack([spots, z + thick + dent])
    under = np.column_stack([spots, z - thick - dent * 0.6])
    cloth.mesh(f"{name} visor top", top, grid(rows, cols, True), [skin], uvs={"mm": spots})
    cloth.mesh(f"{name} visor under", under, grid(rows, cols), [skin], uvs={"mm": spots})
    ez, eh = height(far), half(far[:, 0])
    lip = np.concatenate([np.column_stack([far + out * (eh * sin(w))[:, None], ez + eh * cos(w)]) for w in np.linspace(0, pi, 10)])
    cloth.mesh(f"{name} visor edge", lip, grid(10, cols), [skin], uvs={"mm": np.column_stack([lip[:, 0], lip[:, 1] + lip[:, 2]])})
    a = np.arange(rows * cols).reshape(rows, cols)
    tris = np.concatenate([np.stack([a[:-1, :-1], a[:-1, 1:], a[1:, 1:]], -1).reshape(-1, 3), np.stack([a[:-1, :-1], a[1:, 1:], a[1:, :-1]], -1).reshape(-1, 3)])
    for points, up in ((top, 1.0), (under, -1.0)):
        surface = cloth.Surface(points, spots, tris, 1.0)
        surface.normals = np.tile([0.0, 0.0, up], (len(points), 1))
        cloth.stitches(f"{name} visor sewing", lines, surface, thread, radius=0.36, pitch=3.6, length=2.9, lift=0.2)


def thread_colour(colour):
    parts = [int(colour[i:i + 2], 16) for i in (1, 3, 5)]
    towards, much = (255, 0.14) if sum(parts) < 330 else (0, 0.12)
    return "#%02x%02x%02x" % tuple(round(c + (towards - c) * much) for c in parts)


def make(item, plan):
    import bpy
    from mathutils import Matrix

    import cloth
    goods = item["goods"]
    shape = shape_of(goods, item)
    crown = Crown(shape["round"], shape["front"])
    before = set(bpy.data.objects)
    skin = cloth.cotton(f"{goods['id']} crown", goods["cloth"], "twill")
    lining = cloth.cotton(f"{goods['id']} lining", goods["cloth"], "canvas")
    thread = thread_colour(goods["cloth"])
    body(cloth, crown, goods, skin, lining)
    trims(cloth, crown, goods, skin, thread)
    visor(cloth, crown, goods, skin, thread)
    made = [o for o in bpy.data.objects if o not in before]
    low = min(v.co.z for o in made for v in o.data.vertices)
    turn = Matrix.Rotation(radians(LOOKING[shape["face"]]), 4, "Z")
    for thing in made:
        thing.matrix_world = turn @ Matrix.Translation((0, 0, -low))
    for one in goods.get("prints", ()):
        print(f"print {one['id']} of {goods['id']}: asked {one['width_mm']:.1f} mm wide, laid by length along the cloth")
