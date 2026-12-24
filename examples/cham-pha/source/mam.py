"""Mâm ghép: five glazed places cut from one chip with one even joint, broad and shallow; the one lifted out is red. Plan, section, and the fired transfer of the mark.

    python source/mam.py            writes mam/ and the surface tray-transfer
    python source/mam.py --prove    plants one fault per check and shows that each is caught
"""
import sys

from shapely import affinity
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import polylabel, unary_union

import chip
from drawing import Page, readable
from sheet import BRAND, INK, MARK_TALL, RED, Items, checked, dieline, proven, record, save, surface

GAP, TH, RIM, DEEP, RUN = 3.0, 16, 6, 6, 8                   # joint, thickness, rim, depth of the plate, how far its side slopes in
HELP = 18                                                    # radius of the ground a helping of salt needs
PULL = (4, 56, -78, -10)                                     # the place lifted out: how far right, how far up (mm), turned by (degrees)
RED_PLACE = PULL[0]
MARK_PLACE, MARK_WIDE, MARK_X, MARK_Y, MARK_TURN = 0, 50, -2, 7, -20
PLACE = [[(-3.8, -115.7), (-138.8, -104.2), (-119.0, 63.9), (-50.2, -21.7)],
         [(-39.6, 132.7), (0.8, 128.7), (-4.9, 16.8), (-28.2, -66.3), (-50.2, -21.7), (-119.0, 63.9), (-117.7, 74.4)],
         [(0.8, 128.7), (100.5, 119.0), (107.1, 90.2), (47.9, 31.1), (-11.5, -6.6), (-4.9, 16.8)],
         [(107.1, 90.2), (142.7, -64.5), (130.1, -73.6), (73.1, -23.5), (13.4, 9.2), (47.9, 31.1)],
         [(130.1, -73.6), (64.6, -121.5), (-3.8, -115.7), (-28.2, -66.3), (-11.5, -6.6), (13.4, 9.2), (73.1, -23.5)]]
CUT = [Polygon(p).buffer(-GAP / 2, join_style=2) for p in PLACE]          # half the joint off every side
TILE = [chip.rounded(p, 2.6) for p in CUT]


DISH = [chip.rounded(p.buffer(-RIM, join_style=2), 5) for p in TILE]          # where the side of the plate begins
FLAT = [p.buffer(-RUN) for p in DISH]                                          # and where it has come down to the flat


def mark_frame(grow=0.0):
    """the ground the mark takes on its place"""
    c = TILE[MARK_PLACE].centroid
    w, h = MARK_WIDE + 2 * grow, MARK_WIDE * MARK_TALL + 2 * grow
    g = affinity.rotate(box(-w / 2, -h / 2, w / 2, h / 2), MARK_TURN, origin=(0, 0))
    return affinity.translate(g, c.x + MARK_X, c.y + MARK_Y)


def helping(i, run=RUN, mark=3.0):
    """where the salt lies on a plate: the middle of the widest free flat, `mark` mm clear of the name, and how far it may reach there"""
    free = DISH[i].buffer(-run)
    free = free.difference(mark_frame(mark)) if i == MARK_PLACE else free
    free = max(getattr(free, "geoms", [free]), key=lambda g: g.area)
    q = polylabel(free, 0.3)
    return q, free.boundary.distance(q)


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


def fall(t):
    """how far the side of a plate has come down at a share of its run: level at both ends"""
    return t * t * (3 - 2 * t)


def drawing():
    """the five plates from above, a section through the one that carries the name, and the outer sizes"""
    page, at = Page(344, 414), (176, 168)

    def draw(g, w=0.35, colour=INK, dash=""):
        page.line(affinity.affine_transform(g, [1, 0, 0, -1, at[0], at[1]]), w, colour, dash)
    for i, tile in enumerate(TILE):
        draw(tile, 0.5)
        draw(DISH[i], 0.25)
        draw(FLAT[i], 0.2, dash="2 1.5")
        q = helping(i)[0]
        page.say(at[0] + q.x, at[1] - q.y + 2.5, str(i + 1), "middle", RED)
    draw(mark_frame(), 0.25, RED, "2 1.5")
    y = helping(MARK_PLACE)[0].y - 9
    cut = LineString([(-200, y), (200, y)])
    page.line([(at[0] - 152, at[1] - y), (at[0] - 134, at[1] - y)], 0.4, RED)
    page.say(at[0] - 160, at[1] - y + 2.5, "A", "end", RED)
    x0, y0, x1, y1 = unary_union(TILE).bounds
    page.across(at[0] + x0, at[0] + x1, at[1] - y0 + 13, f"{x1 - x0:.0f}")
    page.upright(at[0] + x0 - 9, at[1] - y1, at[1] - y0, f"{y1 - y0:.0f}", -1, 0.3)
    page.say(12, 18, "Mâm Ghép. File gốc tỉ lệ 1:1, mm. Số đỏ: tên đĩa trên bản vẽ này.")
    wide = [f"{i + 1}: {g.bounds[2] - g.bounds[0]:.0f} × {g.bounds[3] - g.bounds[1]:.0f}" for i, g in enumerate(TILE)]
    low = page.list(12, at[1] - y0 + 27, ["Từng đĩa, rộng × cao: " + "; ".join(wide), f"Cắt từ một hình, khe {GAP:g} đều ở mọi cạnh. Độ lệch sau nung: thợ gốm xác nhận.",
                                          f"Đĩa {RED_PLACE + 1} men đỏ, bốn đĩa men trắng; cạnh vỡ để mộc. Thợ tính độ co.", f"Nét đứt đen: lòng phẳng. Ô đỏ nét đứt: đề can nung, tên rộng {MARK_WIDE}."])
    outer, dish = (cut.intersection(g).bounds for g in (TILE[MARK_PLACE], DISH[MARK_PLACE]))
    k, left, base = 2.0, 24, low + 50
    px = lambda x: left + (x - outer[0]) * k
    page.say(12, low + 4, f"Mặt cắt A qua đĩa {MARK_PLACE + 1}, tỉ lệ 2:1. Gờ rộng {RIM}, lòng dốc thoải {RUN} rồi phẳng.")
    side = [(RUN * n / 12, TH - DEEP * fall(n / 12)) for n in range(13)]
    page.line([(px(x), base - z * k) for x, z in [(outer[0], 0), (outer[0], TH - 1.2), (outer[0] + 1.2, TH), *[(dish[0] + d, z) for d, z in side], *[(dish[2] - d, z) for d, z in side[::-1]],
                                                  (outer[2] - 1.2, TH), (outer[2], TH - 1.2), (outer[2], 0), (outer[0], 0)]], 0.5)
    page.upright(px(outer[2]) + 8, base - TH * k, base, f"dày {TH}")
    page.upright(px((dish[0] + dish[2]) / 2), base - TH * k, base - (TH - DEEP) * k, f"sâu {DEEP}")
    return page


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
    save(folder / "geometry.json", {"thick": TH, "deep": DEEP, "run": RUN, "red": RED_PLACE, "pull": PULL[1:],
                                    "places": [{"tile": chip.ring(t), "dish": chip.ring(d), "salt": [round(q.x, 2), round(q.y, 2), round(min(r, 26), 2)]}
                                               for t, d, (q, r) in zip(TILE, DISH, map(helping, range(5)))],
                                    "mark": {"at": [c.x, c.y], "turn": MARK_TURN, "place": MARK_PLACE, **sheet}})


def prove():
    slipped = [*CUT[:2], affinity.translate(CUT[2], 0.6, 0), *CUT[3:]]
    room = lambda run: all(helping(i, run)[1] >= HELP for i in range(5))
    q, _ = helping(MARK_PLACE)
    flat = lambda grow: FLAT[MARK_PLACE].contains(mark_frame(grow)) and not mark_frame(grow).intersects(Point(q).buffer(HELP))
    free = lambda share: min(pulled(share).distance(TILE[i]) for i in range(5) if i != RED_PLACE) >= 25
    return proven([(f"the five places come from one shape with one joint of {GAP:g} mm", even(CUT, GAP), even(slipped, GAP)),
                   (f"on every plate a helping {2 * HELP} mm wide lies on the flat, clear of the name", room(RUN), room(RUN + 8)),
                   ("the mark lies on the flat of its plate, clear of the salt", flat(1), flat(9)),
                   ("the red place lies 25 mm or more from the other four", free(1), free(0.5)),
                   ("no lettering on the drawing touches a line", *readable(drawing()))])


if __name__ == "__main__":
    if "--prove" in sys.argv:
        raise SystemExit(0 if prove() else 1)
    folder = BRAND / "mam"
    drawing().write(folder / "tray-drawing.svg")
    geometry(folder, transfer(folder))
    print("room for the salt, radius", [round(helping(i)[1], 1) for i in range(5)])
    raise SystemExit(0 if checked("tray-transfer") else 1)
