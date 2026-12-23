"""Cối chấm: a low faceted bowl of clear pressed glass and its lid, one red chip that turns over into the dish to dip in.

    python source/coi.py            writes coi/ (maker's drawing, enamel transfer, shapes) and the surface bowl-enamel
    python source/coi.py --prove    plants one fault per check and shows that each is caught
"""
import math
import sys

from shapely import affinity
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import polylabel

import slab
from design_os_brand import typeface
from sheet import BRAND, INK, RED, WHITE, Items, checked, dieline, path_of, proven, record, save, surface

H, WALL, FLOORT, FOOT = 54, 5.5, 7, 0.70        # height, wall, floor, size of the foot against the mouth
RING, RH, LT, PLAY = 4, 5, 6, 1.2               # ring under the lid: width and height; lid thickness; play in the mouth
REACH, SIDES = 51.2, (12, 61, 114, 163, 215, 266, 316)          # the lid: seven uneven sides, all as far from the middle
SALT_ML = 120 / 0.9                             # one pouch at 0.9 g/ml
CORNERS = [(-124, 50), (-56, 52), (-12, 48), (34, 51), (79, 49), (124, 51), (166, 48), (202, 50)]   # mouth: degrees, mm
TURNS = (8, 66, 118, 187, 241, 309)             # six uneven corners of the ring, on one circle
PATCH = [(-23, -10), (-23.8, 8), (-3, 12.5), (22.5, 10), (23.8, -3), (19, -11)]                    # white enamel under the name
MARK_WIDE, MARK_UP = 36, H * 0.52
DISH_AT, DISH_TURN = (112, -26), 152            # where the lid lies on the table when it is a dish


def polar(r, degrees):
    return r * math.cos(math.radians(degrees)), r * math.sin(math.radians(degrees))


def scaled(g, k):
    return affinity.scale(g, k, k, origin=(0, 0))


RIM = Polygon([polar(r, a) for a, r in CORNERS])
MOUTH = slab.rounded(RIM.buffer(-WALL, join_style=2), 4)


def chip(reach, far=200):
    g = box(-far, -far, far, far)
    for a in SIDES:
        g = g.intersection(affinity.rotate(Polygon([(reach, -far), (reach, far), (-far, far), (-far, -far)]), a, origin=(0, 0)))
    return g


LID = slab.rounded(chip(REACH), 2.6)
CENTRE = polylabel(MOUTH, 0.1)
RR = CENTRE.distance(MOUTH.exterior) - PLAY
RINGO = slab.rounded(Polygon([(CENTRE.x + polar(RR, a)[0], CENTRE.y + polar(RR, a)[1]) for a in TURNS]), 2)
DISH = slab.rounded(RINGO.buffer(-RING, join_style=2), 4)


def inside(z):
    k = FOOT + (1 - FOOT) * z / H
    return scaled(MOUTH, k).buffer(-(1 - k) * WALL * 0.2)


def volume(top):
    n = 60
    return sum(inside(FLOORT + (top - FLOORT) * (i + 0.5) / n).area for i in range(n)) * (top - FLOORT) / n / 1000


def level(ml):
    lo, hi = FLOORT, H
    for _ in range(40):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if volume(m) < ml else (lo, m)
    return lo


def as_dish(g):
    """the lid turned over and laid beside the bowl"""
    g = affinity.rotate(affinity.scale(g, -1, 1, origin=(0, 0)), DISH_TURN, origin=(0, 0))
    return affinity.translate(g, *DISH_AT)


def text(x, y, words, size=3.2, anchor="start", fill=INK):
    line = typeface.outline(BRAND / "fonts/BricolageGrotesque-Regular.ttf", words, size)
    shift = {"start": 0, "middle": line.width / 2, "end": line.width}[anchor]
    return f'<path transform="translate({x - shift:.2f} {y:.2f})" d="{line.d}" fill="{fill}"/>'


def drawing(folder):
    """plan of the glass, section, and the lid seen from below with its section; full size, mm"""
    def plan(g, at, w=0.35, dash=""):
        g = affinity.affine_transform(g, [1, 0, 0, -1, at[0], at[1]])
        extra = f' stroke-dasharray="{dash}"' if dash else ""
        return f'<path d="{path_of(g)}" fill="none" stroke="{INK}" stroke-width="{w}"{extra}/>'

    def line(points, w=0.5, colour=INK):
        return f'<path d="M{"L".join(f"{x:.2f} {y:.2f}" for x, y in points)}" fill="none" stroke="{colour}" stroke-width="{w}"/>'
    out = [plan(RIM, (80, 90), 0.5), plan(MOUTH, (80, 90)), plan(scaled(RIM, FOOT), (80, 90), 0.2, "2 1.5"), plan(affinity.translate(Polygon(PATCH), 0, 0), (80, 180), 0.35)]
    cut = lambda g: g.intersection(LineString([(-200, 0), (200, 0)])).bounds
    r, m, f, floor = cut(RIM), cut(MOUTH), cut(scaled(RIM, FOOT)), cut(inside(FLOORT))
    cx, base = 220, 120
    out.append(line([(cx + r[0], base - H), (cx + f[0], base), (cx + f[2], base), (cx + r[2], base - H), (cx + m[2], base - H),
                     (cx + floor[2], base - FLOORT), (cx + floor[0], base - FLOORT), (cx + m[0], base - H), (cx + r[0], base - H)]))
    z = level(SALT_ML)
    wet = cut(inside(z))
    out.append(line([(cx + wet[0], base - z), (cx + wet[2], base - z)], 0.4, RED))
    out += [plan(LID, (390, 90), 0.5), plan(affinity.scale(RINGO, 1, 1, origin=(0, 0)), (390, 90)), plan(DISH, (390, 90))]
    lid, ring, dish = cut(LID), cut(RINGO), cut(DISH)
    lx, ly = 390, 190
    out.append(line([(lx + lid[0], ly), (lx + lid[2], ly), (lx + lid[2], ly - LT), (lx + ring[2], ly - LT), (lx + ring[2], ly - LT - RH),
                     (lx + dish[2], ly - LT - RH), (lx + dish[2], ly - LT), (lx + dish[0], ly - LT), (lx + dish[0], ly - LT - RH),
                     (lx + ring[0], ly - LT - RH), (lx + ring[0], ly - LT), (lx + lid[0], ly - LT), (lx + lid[0], ly)]))
    mouth_w, rim_w, lid_b = MOUTH.bounds[2] - MOUTH.bounds[0], RIM.bounds[2] - RIM.bounds[0], LID.bounds
    out += [text(20, 14, "Cối chấm, tỉ lệ 1:1, mm. Thủy tinh ép; nắp gốm men. Kích thước lấy từ hình vẽ, thợ xác nhận co ngót.", 4.4),
            text(80, 152, f"Mặt bằng: miệng ngoài {rim_w:.0f}, lòng {mouth_w:.0f}; đế bằng {FOOT:.0%} miệng".replace(".", ","), 3.4, "middle"),
            text(80, 198, "Mảng men trắng dưới tên (mặt trước)", 3.4, "middle"),
            text(cx, base + 9, f"Mặt cắt: cao {H}, thành {str(WALL).replace('.', ',')}, đáy {FLOORT}", 3.4, "middle"),
            text(cx, base + 15, f"vạch đỏ: 120 g muối (0,9 g/ml) cao {z:.0f}; tới vòng nắp chứa {volume(H - RH):.0f} ml", 3.4, "middle"),
            text(390, 152, f"Nắp nhìn từ dưới: {lid_b[2] - lid_b[0]:.0f} × {lid_b[3] - lid_b[1]:.0f}; men đỏ, lòng đĩa men trắng", 3.4, "middle"),
            text(390, ly + 9, f"Nắp dày {LT}; vòng rộng {RING}, cao {RH}; sáu góc trên vòng tròn bán kính {RR:.1f}".replace(".", ","), 3.4, "middle"),
            text(390, ly + 15, f"khe hở so với lòng cối {str(PLAY).replace('.', ',')}; xoay chiều nào cũng đậy được", 3.4, "middle")]
    save(folder / "bowl-drawing.svg", '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 480 220" width="480mm" height="220mm"><path d="M0 0H480V220H0Z" fill="#ffffff"/>' + "".join(out) + "</svg>\n")


def transfer(folder):
    """the white enamel patch with the name on it, to be made as a fired transfer"""
    move = lambda g: affinity.affine_transform(g, [1, 0, 0, -1, 8 + 23.8, 8 + 12.5])
    size, width, height, faces = dieline(folder / "bowl-enamel-dieline.svg", {"patch": move(slab.rounded(Polygon(PATCH), 1.6))})
    items = Items(faces)
    p = move(Point(0, 0))
    items.mark("patch", p.x, p.y, MARK_WIDE)
    record(surface("bowl-enamel", folder, "Đề can nung: tên trên mảng men trắng của cối thủy tinh", size, MARK_WIDE, material="adhesive-label", process="digital"),
           {"floods": [{"panels": ["patch"], "colour": "paper"}], "items": items.list})
    save(folder / "bowl-enamel-white-plate.svg", f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width:g} {height:g}" width="{width:g}mm" height="{height:g}mm">'
                                                 f'<path d="{path_of(faces["patch"])}" fill="#000000"/></svg>\n')


def geometry(folder):
    base = scaled(RIM, FOOT)
    zs = [FLOORT, FLOORT + 3, *[FLOORT + (H - FLOORT) * k / 4 for k in range(1, 5)]]
    save(folder / "geometry.json", {
        "rim": [list(p) for p in RIM.exterior.coords[:-1]], "base": [list(p) for p in base.exterior.coords[:-1]], "height": H, "floor": FLOORT,
        "inside": [[z, slab.ring(inside(z))] for z in zs], "salt": level(SALT_ML), "salt_rings": [[z, slab.ring(inside(z))] for z in (FLOORT, (FLOORT + level(SALT_ML)) / 2, level(SALT_ML))],
        "patch": slab.ring(slab.rounded(Polygon(PATCH), 1.6)), "mark_up": MARK_UP,
        "lid": slab.ring(as_dish(LID)), "ring": slab.ring(as_dish(RINGO)), "dish": slab.ring(as_dish(DISH)), "lt": LT, "rh": RH})


def prove():
    fits = lambda r: MOUTH.contains(CENTRE.buffer(r))
    covers = lambda reach: chip(reach).contains(RIM)
    holds = lambda ml: volume(H - RH) >= ml
    patch = lambda wide: Polygon(PATCH).contains(box(-wide / 2, -wide * 0.19, wide / 2, wide * 0.19))
    return proven([("the ring goes into the mouth at any turn", fits(RR), fits(RR + 2)),
                   ("one 120 g pouch lies below the ring", holds(SALT_ML), holds(200 / 0.9)),
                   ("the lid covers the rim as drawn and the mouth at any turn", covers(REACH) and all(chip(REACH).contains(affinity.rotate(MOUTH, a, origin=CENTRE)) for a in range(0, 360, 5)), covers(40)),
                   ("the name lies inside its white patch", patch(MARK_WIDE), patch(MARK_WIDE + 12))])


if __name__ == "__main__":
    if "--prove" in sys.argv:
        raise SystemExit(0 if prove() else 1)
    folder = BRAND / "coi"
    drawing(folder)
    transfer(folder)
    geometry(folder)
    print("salt up to", round(level(SALT_ML), 1), "ml to the ring", round(volume(H - RH)), "lid", [round(b - a) for a, b in zip(LID.bounds[:2], LID.bounds[2:])], "ring radius", round(RR, 1))
    checked("bowl-enamel")
