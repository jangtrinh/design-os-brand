"""Mâm ghép: five glazed places cut from one chip with one even joint; the one lifted out is red. Plan, section, and the fired transfer of the mark.

    python source/mam.py            writes mam/ and the surface tray-transfer
    python source/mam.py --prove    plants one fault per check and shows that each is caught
"""
import math
import random
import sys

from shapely import affinity
from shapely.geometry import LineString, Polygon, box
from shapely.ops import polylabel, unary_union

import slab
from bemanh import text
from sheet import BRAND, INK, MARK_TALL, Items, checked, dieline, path_of, proven, record, save, surface

GAP, TH, RIM, DISH_DEEP, WELL_DEEP = 3.0, 16, 6, 1.8, 9      # joint, thickness, rim, depth of the flat and of the well
PULL = (4, 56, -78, -10)                                     # the place lifted out: how far right, how far up (mm), turned by (degrees)
RED_PLACE = PULL[0]
MARK_PLACE, MARK_WIDE, MARK_X, MARK_Y, MARK_TURN = 0, 50, -5.7, 21.6, -14
PLACE = [[(-3.8, -115.7), (-138.8, -104.2), (-119.0, 63.9), (-50.2, -21.7)],
         [(-39.6, 132.7), (0.8, 128.7), (-4.9, 16.8), (-28.2, -66.3), (-50.2, -21.7), (-119.0, 63.9), (-117.7, 74.4)],
         [(0.8, 128.7), (100.5, 119.0), (107.1, 90.2), (47.9, 31.1), (-11.5, -6.6), (-4.9, 16.8)],
         [(107.1, 90.2), (142.7, -64.5), (130.1, -73.6), (73.1, -23.5), (13.4, 9.2), (47.9, 31.1)],
         [(130.1, -73.6), (64.6, -121.5), (-3.8, -115.7), (-28.2, -66.3), (-11.5, -6.6), (13.4, 9.2), (73.1, -23.5)]]
CUT = [Polygon(p).buffer(-GAP / 2, join_style=2) for p in PLACE]          # half the joint off every side
TILE = [slab.rounded(p, 2.6) for p in CUT]


def flake(seed, size=29):
    """a chip of five or six uneven sides"""
    rng = random.Random(seed)
    n, start, flat, turn = rng.choice((4, 5, 5, 6)), rng.random() * 2 * math.pi, 0.55 + 0.45 * rng.random(), rng.random() * math.pi
    points = []
    for i in range(n):
        a, r = start + 2 * math.pi * (i + 0.5 * rng.random()) / n, size * (0.75 + 0.25 * rng.random())
        u, v = r * math.cos(a), r * flat * math.sin(a)
        points.append((u * math.cos(turn) - v * math.sin(turn), u * math.sin(turn) + v * math.cos(turn)))
    return Polygon(points).convex_hull


def well_of(tile, i):
    q = polylabel(tile.buffer(-RIM - 4, join_style=2), 0.5)
    g = flake(31 + i * 7)
    g = affinity.translate(g, q.x - g.centroid.x, q.y - g.centroid.y).intersection(tile.buffer(-RIM - 5))
    return slab.rounded(g, 3)


WELL = [well_of(p, i) for i, p in enumerate(TILE)]
DISH = [slab.rounded(p.buffer(-RIM, join_style=2), 5) for p in TILE]


def mark_frame(grow=0.0):
    """the ground the mark takes on its place"""
    c = TILE[MARK_PLACE].centroid
    w, h = MARK_WIDE + 2 * grow, MARK_WIDE * MARK_TALL + 2 * grow
    g = affinity.rotate(box(-w / 2, -h / 2, w / 2, h / 2), MARK_TURN, origin=(0, 0))
    return affinity.translate(g, c.x + MARK_X, c.y + MARK_Y)


def pulled(share=1.0):
    """the red place, lifted out by a share of its whole way"""
    _, right, up, turn = PULL
    return affinity.translate(affinity.rotate(TILE[RED_PLACE], turn * share), right * share, up * share)


def even(tiles, gap, play=0.05):
    """one joint everywhere: grown by a hair less than half of it no two places meet, grown by a hair more they close to the whole chip without a slot"""
    whole = unary_union([Polygon(p) for p in PLACE])
    less, more = ([t.buffer(gap / 2 + d, join_style=2) for t in tiles] for d in (-play, play))
    apart = all(a.intersection(b).area < 1e-6 for i, a in enumerate(less) for b in less[:i])
    return apart and whole.difference(unary_union(more)).area < 1e-6


def drawing(folder):
    def draw(g, at, w=0.35, colour=INK, dash=""):
        g = affinity.affine_transform(g, [1, 0, 0, -1, at[0], at[1]])
        extra = f' stroke-dasharray="{dash}"' if dash else ""
        return f'<path d="{path_of(g)}" fill="none" stroke="{colour}" stroke-width="{w}"{extra}/>'
    at = (160, 165)
    out = []
    for i, tile in enumerate(TILE):
        out += [draw(tile, at, 0.5), draw(DISH[i], at, 0.25), draw(WELL[i], at, 0.35)]
        c = tile.representative_point()
        above = i != MARK_PLACE          # the name stands above that well, so its number goes below
        out.append(text(at[0] + c.x, at[1] - (WELL[i].bounds[3] + 4 if above else WELL[i].bounds[1] - 9), str(i + 1), 6, "middle"))
    out.append(draw(mark_frame(), at, 0.2, "#d8301f", "2 1.5"))
    y = WELL[MARK_PLACE].centroid.y
    cut = LineString([(-200, y), (200, y)])
    out.append(f'<path d="M{at[0] - 150} {at[1] - y:.2f}H{at[0] - 20}" fill="none" stroke="{INK}" stroke-width="0.25" stroke-dasharray="6 2 1 2"/>')
    outer, dish, well = (cut.intersection(g).bounds for g in (TILE[MARK_PLACE], DISH[MARK_PLACE], WELL[MARK_PLACE]))
    k, base, left = 2.0, 356, 30
    px = lambda x: left + (x - outer[0]) * k
    section = [(outer[0], 0), (outer[0], TH - 1.2), (outer[0] + 1.2, TH), (dish[0], TH), (dish[0] + 1.2, TH - DISH_DEEP), (well[0], TH - DISH_DEEP),
               (well[0] + 2.5, TH - WELL_DEEP), (well[2] - 2.5, TH - WELL_DEEP), (well[2], TH - DISH_DEEP), (dish[2] - 1.2, TH - DISH_DEEP),
               (dish[2], TH), (outer[2] - 1.2, TH), (outer[2], TH - 1.2), (outer[2], 0), (outer[0], 0)]
    out.append(f'<path d="M{"L".join(f"{px(x):.2f} {base - z * k:.2f}" for x, z in section)}" fill="none" stroke="{INK}" stroke-width="0.5"/>')
    wide = [round(g.bounds[2] - g.bounds[0]) for g in TILE]
    tall = [round(g.bounds[3] - g.bounds[1]) for g in TILE]
    out += [text(20, 14, "Mâm ghép, tỉ lệ 1:1, mm. Gốm: mặt men, cạnh vỡ để mộc. Kích thước sau nung; thợ tính độ co.", 4.4),
            text(20, 308, "Năm mảnh (rộng × cao): " + "; ".join(f"{i + 1}: {w} × {h}" for i, (w, h) in enumerate(zip(wide, tall))), 3.4),
            text(20, 314, f"Cắt từ một hình, khe {GAP:g} đều ở mọi cạnh (độ lệch sau nung: thợ gốm xác nhận). Mảnh {RED_PLACE + 1} men đỏ, bốn mảnh men trắng. Ô nét đứt đỏ: đề can nung, rộng {MARK_WIDE}.", 3.4),
            text(20, base + 12, f"Mặt cắt mảnh {MARK_PLACE + 1}, tỉ lệ 2:1: dày {TH}, gờ {RIM}, lòng sâu {str(DISH_DEEP).replace('.', ',')}, hốc muối sâu {WELL_DEEP}.", 3.4)]
    save(folder / "tray-drawing.svg", '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 320 382" width="320mm" height="382mm"><path d="M0 0H320V382H0Z" fill="#ffffff"/>' + "".join(out) + "</svg>\n")


def transfer(folder):
    wide, tall = MARK_WIDE + 8, round(MARK_WIDE * MARK_TALL + 8, 2)
    size, width, height, faces = dieline(folder / "tray-transfer-dieline.svg", {"transfer": box(8, 8, 8 + wide, 8 + tall)})
    items = Items(faces)
    items.mark("transfer", 8 + wide / 2, 8 + tall / 2, MARK_WIDE)
    record(surface("tray-transfer", folder, "Đề can nung mâm ghép: tên trên một mảnh (giới hạn mượn của nhãn dán; gốm chưa có số)", size, MARK_WIDE,
                   material="adhesive-label", process="digital"), {"items": items.list})
    return {"centre": [8 + wide / 2, 8 + tall / 2], "page": [width, height], "size": [wide, tall]}


def geometry(folder, sheet):
    c = mark_frame().centroid
    save(folder / "geometry.json", {"thick": TH, "dish_deep": DISH_DEEP, "well_deep": WELL_DEEP, "red": RED_PLACE, "pull": PULL[1:],
                                    "places": [{"tile": slab.ring(t), "dish": slab.ring(d), "well": slab.ring(w)} for t, d, w in zip(TILE, DISH, WELL)],
                                    "mark": {"at": [c.x, c.y], "turn": MARK_TURN, "place": MARK_PLACE, **sheet}})


def prove():
    slipped = [*CUT[:2], affinity.translate(CUT[2], 0.6, 0), *CUT[3:]]
    inside = lambda grow: all(d.buffer(-1.2).contains(w.buffer(grow)) for d, w in zip(DISH, WELL))
    flat = lambda grow: DISH[MARK_PLACE].buffer(-1.2).contains(mark_frame(grow)) and not mark_frame(grow).intersects(WELL[MARK_PLACE])
    free = lambda share: min(pulled(share).distance(TILE[i]) for i in range(5) if i != RED_PLACE) >= 25
    return proven([(f"the five places come from one shape with one joint of {GAP:g} mm", even(CUT, GAP), even(slipped, GAP)),
                   ("every well lies inside the flat of its place", inside(0), inside(14)),
                   ("the mark lies on flat glaze, clear of the well", flat(0), flat(14)),
                   ("the red place lies 25 mm or more from the other four", free(1), free(0.5))])


if __name__ == "__main__":
    if "--prove" in sys.argv:
        raise SystemExit(0 if prove() else 1)
    folder = BRAND / "mam"
    drawing(folder)
    geometry(folder, transfer(folder))
    print("wells", [[round(b - a) for a, b in zip(w.bounds[:2], w.bounds[2:])] for w in WELL])
    checked("tray-transfer")
