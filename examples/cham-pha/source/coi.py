"""Cối chấm: a low faceted bowl of clear pressed glass and its lid, one red piece with a well sunk through its middle.
The well hangs in the mouth and centres the lid. Lifted off and set down the same way up, the lid stands on its well and is the dish.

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
from sheet import BRAND, INK, RED, Items, checked, dieline, path_of, proven, record, save, surface

H, WALL, FLOORT, FOOT = 60, 5.5, 7, 0.70        # height, wall, floor, size of the foot against the mouth
LT, DOWN, WT, WF, PLAY = 5, 11, 4, 4, 1.2       # lid: plate, depth of the well under the plate, its wall and floor, play in the mouth
REACH, SIDES = 51.2, (12, 61, 114, 163, 215, 266, 316)          # the lid: seven uneven sides, all as far from the middle
SALT_ML, LOOSE_ML = 120 / 0.9, 120 / 0.8        # one pouch at 0.9 g/ml, and the same salt poured loosely
CLAY, HELD = 2.3, 100                           # fired stoneware, g/ml (assumed); grams the rim must carry at any point (own aim)
CORNERS = [(-124, 50), (-56, 52), (-12, 48), (34, 51), (79, 49), (124, 51), (166, 48), (202, 50)]   # mouth: degrees, mm
PATCH = [(-23, -10), (-23.8, 8), (-3, 12.5), (22.5, 10), (23.8, -3), (19, -11)]                    # white enamel under the name
MARK_WIDE, MARK_UP = 36, H * 0.52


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


LID = slab.rounded(chip(REACH), 2.6)            # its middle is the middle of the well
CENTRE = polylabel(MOUTH, 0.1)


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


def on_bowl(g, turn=0):
    """the lid's own outline, laid on the bowl: its middle over the middle of the mouth"""
    return affinity.translate(affinity.rotate(g, turn, origin=(0, 0)), CENTRE.x, CENTRE.y)


def room(down):
    """the circle free in the glass, so far under the rim"""
    return CENTRE.distance(inside(H - down).exterior)


def well(down):
    """the outside of the well, so far under the plate: the lid's seven sides again, its corners on a circle that fits the glass there"""
    a = [math.radians(v) for v in SIDES]
    widest = max((v - u) % (2 * math.pi) for u, v in zip(a, a[1:] + a[:1])) / 2
    return slab.rounded(chip((room(down) - PLAY) * math.cos(widest)), 2.6)


def dish(up):
    """the inside of the well, so far over its foot"""
    return slab.rounded(well(DOWN - min(up, DOWN)).buffer(-WT, join_style=2), 4)


def grams():
    """what the lid weighs empty"""
    solid = LID.area * LT + sum(well(DOWN * (i + 0.5) / 40).area for i in range(40)) * DOWN / 40
    return (solid - hollow()) * CLAY / 1000


def hollow(up=DOWN + LT):
    n = 40
    return sum(dish(WF + (up - WF) * (i + 0.5) / n).area for i in range(n)) * (up - WF) / n


def tips_at(foot):
    """grams at the worst point of the rim that just lift the far side of the empty lid"""
    reach = lambda g, a: max(x * math.cos(a) + y * math.sin(a) for x, y in g.exterior.coords)
    return min(grams() * reach(foot, a) / (reach(LID, a) - reach(foot, a)) for a in (math.radians(d) for d in range(360)))


TURN = max(range(0, 360, 2), key=lambda a: min(on_bowl(LID, a).exterior.distance(Point(p)) * (1 if on_bowl(LID, a).contains(Point(p)) else -1)
                                               for p in RIM.exterior.coords))          # the turn that covers the glass rim best


def text(x, y, words, size=3.2, anchor="start", fill=INK):
    line = typeface.outline(BRAND / "fonts/BricolageGrotesque-Regular.ttf", words, size)
    shift = {"start": 0, "middle": line.width / 2, "end": line.width}[anchor]
    return f'<path transform="translate({x - shift:.2f} {y:.2f})" d="{line.d}" fill="{fill}"/>'


def comma(v, n=1):
    return f"{v:.{n}f}".rstrip("0").rstrip(".").replace(".", ",") if n else f"{v:.0f}"


def drawing(folder):
    """plan of the glass, the shut bowl cut through, the lid from above, and the lid standing on the table as a dish; full size, mm"""
    def plan(g, at, w=0.35, dash=""):
        g = affinity.affine_transform(g, [1, 0, 0, -1, at[0], at[1]])
        extra = f' stroke-dasharray="{dash}"' if dash else ""
        return f'<path d="{path_of(g)}" fill="none" stroke="{INK}" stroke-width="{w}"{extra}/>'

    def line(points, w=0.5, colour=INK, fill="none", dash=""):
        extra = f' stroke-dasharray="{dash}"' if dash else ""
        return f'<path d="M{"L".join(f"{x:.2f} {y:.2f}" for x, y in points)}" fill="{fill}" stroke="{colour}" stroke-width="{w}"{extra}/>'

    def tall(x, y0, y1, words, side=1):
        """a height with its two ticks"""
        return line([(x, y0), (x, y1)], 0.2) + "".join(line([(x - 1.4, y), (x + 1.4, y)], 0.2) for y in (y0, y1)) + text(
            x + 2.4 * side, (y0 + y1) / 2 + 1.1, words, 3.2, "start" if side > 0 else "end")
    cut = lambda g: g.intersection(LineString([(-200, 0), (200, 0)])).bounds
    here = lambda g: affinity.translate(g, -CENTRE.x, -CENTRE.y)          # the glass, seen from the middle of its mouth

    def lid(x, y):
        """the lid cut through its middle, its foot at y"""
        out, foot, top, low = cut(LID), cut(well(DOWN)), cut(dish(DOWN + LT)), cut(dish(WF))
        neck = cut(well(0))
        return [(x + a, y - b) for a, b in ((foot[0], 0), (neck[0], DOWN), (out[0], DOWN), (out[0], DOWN + LT), (top[0], DOWN + LT), (low[0], WF), (low[2], WF),
                                            (top[2], DOWN + LT), (out[2], DOWN + LT), (out[2], DOWN), (neck[2], DOWN), (foot[2], 0), (foot[0], 0))]
    z, free = level(SALT_ML), H - DOWN - level(SALT_ML)
    out = [plan(RIM, (70, 80), 0.5), plan(MOUTH, (70, 80)), plan(scaled(RIM, FOOT), (70, 80), 0.2, "2 1.5"), plan(Polygon(PATCH), (70, 178), 0.35)]
    # the shut bowl
    r, m, f, floor = (cut(here(g)) for g in (RIM, MOUTH, scaled(RIM, FOOT), inside(FLOORT)))
    cx, base = 210, 110
    out.append(line([(cx + r[0], base - H), (cx + f[0], base), (cx + f[2], base), (cx + r[2], base - H), (cx + m[2], base - H),
                     (cx + floor[2], base - FLOORT), (cx + floor[0], base - FLOORT), (cx + m[0], base - H), (cx + r[0], base - H)]))
    wet = cut(here(inside(z)))
    out += [line([(cx + wet[0], base - z), (cx + wet[2], base - z)], 0.5, RED), line(lid(cx, base - H + DOWN), 0.5, INK, "#f6cfc8"),
            tall(cx + r[2] + 12, base, base - H - LT, f"{H + LT}"), tall(cx, base - z, base - H + DOWN, f"trống {comma(free)}"), tall(cx - 24, base - FLOORT, base - z, f"muối {comma(z - FLOORT, 0)}")]
    # the lid from above
    px, py = 370, 80
    out += [plan(LID, (px, py), 0.5), plan(dish(DOWN + LT), (px, py)), plan(dish(WF), (px, py), 0.2), plan(well(DOWN), (px, py), 0.25, "2 1.5")]
    # the lid as a dish
    dx, dy = 290, 196
    out += [line(lid(dx, dy), 0.5, INK, "#f6cfc8"), line([(dx - 70, dy), (dx + 70, dy)], 0.3), tall(dx + 58, dy, dy - DOWN - LT, f"{DOWN + LT}"),
            tall(dx - 58, dy, dy - DOWN, f"hở {DOWN}", -1), tall(dx, dy - WF, dy - DOWN - LT, f"lòng sâu {DOWN + LT - WF}")]
    force = tips_at(well(DOWN))
    tip = dx + cut(LID)[2] - 1.5
    out += [line([(tip, dy - DOWN - LT - 12), (tip, dy - DOWN - LT - 1.5)], 0.5, RED), line([(tip - 1.6, dy - DOWN - LT - 4.5), (tip, dy - DOWN - LT - 1.2), (tip + 1.6, dy - DOWN - LT - 4.5)], 0.5, RED),
            text(tip + 3, dy - DOWN - LT - 8, f"bắt đầu nghiêng: {comma(force / 1000 * 9.81)} N ({force:.0f} g)", 3.2, fill=RED)]
    size = lambda g: tuple(b - a for a, b in zip(g.bounds[:2], g.bounds[2:]))
    lw, lh = size(LID)
    fw, fh = size(well(DOWN))
    out += [text(20, 14, "Cối chấm, tỉ lệ 1:1, mm. Thủy tinh ép; nắp gốm men đỏ một mảnh. Kích thước sau nung, thợ tính độ co.", 4.4),
            text(70, 142, f"Miệng ngoài {size(RIM)[0]:.0f}, lòng {size(MOUTH)[0]:.0f}; đế bằng {FOOT:.0%} miệng", 3.4, "middle"),
            text(70, 196, "Mảng men trắng dưới tên (mặt trước)", 3.4, "middle"),
            text(cx, base + 9, f"Đậy: cối cao {H}, thành {comma(WALL)}, đáy {FLOORT}. Vạch đỏ: 120 g muối (0,9 g/ml)", 3.4, "middle"),
            text(cx, base + 15, f"Đáy hốc cách muối {comma(free)}; muối xốp 0,8 g/ml còn cách {comma(H - DOWN - level(LOOSE_ML))}", 3.4, "middle"),
            text(px, 142, f"Nắp nhìn từ trên: {lw:.0f} × {lh:.0f}, dày {LT}; bảy cạnh đều cách tâm {comma(REACH)}", 3.4, "middle"),
            text(px, 148, f"Hốc: thành {WT}, đáy {WF}; hở {comma(PLAY)} so với lòng cối; xoay chiều nào cũng đậy được", 3.4, "middle"),
            text(dx, dy + 9, f"Nhấc nắp, đặt xuống cùng chiều: thành đĩa. Đứng trên đáy hốc {fw:.0f} × {fh:.0f}; nắp nặng khoảng {grams():.0f} g (gốm 2,3 g/ml)", 3.4, "middle"),
            text(dx, dy + 15, "Men đỏ chạm thức ăn: phải có kết quả thử thôi nhiễm trước khi bán. Vành chân 3 mm để mộc để kê lò.", 3.4, "middle", RED)]
    save(folder / "bowl-drawing.svg", '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 450 222" width="450mm" height="222mm"><path d="M0 0H450V222H0Z" fill="#ffffff"/>' + "".join(out) + "</svg>\n")


def transfer(folder):
    """the white enamel patch with the name on it, to be made as a fired transfer"""
    move = lambda g: affinity.affine_transform(g, [1, 0, 0, -1, 8 + 23.8, 8 + 12.5])
    size, width, height, faces = dieline(folder / "bowl-enamel-dieline.svg", {"patch": move(slab.rounded(Polygon(PATCH), 1.6))})
    items = Items(faces)
    p = move(Point(0, 0))
    items.mark("patch", p.x, p.y, MARK_WIDE)
    record(surface("bowl-enamel", folder, "Đề can nung cối thủy tinh: tên trên mảng men trắng", size, MARK_WIDE, material="adhesive-label", process="digital"),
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
        "lid": {"plate": slab.ring(LID), "well": [slab.ring(well(0)), slab.ring(well(DOWN))], "dish": [slab.ring(dish(DOWN + LT)), slab.ring(dish(WF))],
                "thick": LT, "down": DOWN, "floor": WF, "at": [CENTRE.x, CENTRE.y], "turn": TURN}})


def prove():
    turned = lambda g: (affinity.rotate(g, a, origin=(0, 0)) for a in range(0, 360, 5))
    fits = lambda grow: all(here.contains(g) for d in range(DOWN + 1) for here in [affinity.translate(inside(H - d), -CENTRE.x, -CENTRE.y)]
                            for g in turned(well(d).buffer(grow)))
    covers = lambda reach: on_bowl(chip(reach), TURN).contains(RIM) and all(g.contains(affinity.translate(MOUTH, -CENTRE.x, -CENTRE.y).buffer(PLAY)) for g in turned(chip(reach)))
    dry = lambda down: H - down - level(SALT_ML) >= 5 and H - down - level(LOOSE_ML) >= 1
    over = lambda less: well(DOWN).buffer(-less, join_style=2).contains(dish(DOWN + LT))
    steady = lambda less: tips_at(well(DOWN).buffer(-less, join_style=2)) >= HELD
    floats = lambda down: down >= 10 and down + LT <= 25          # a fingertip goes under the rim; shallower than 25 mm, as ware is graded
    helping = lambda up: hollow(up) / 1000 >= 15 / 0.9
    patch = lambda wide: Polygon(PATCH).contains(box(-wide / 2, -wide * 0.19, wide / 2, wide * 0.19))
    return proven([("the well goes down into the tapering glass at any turn", fits(0), fits(PLAY + 0.5)),
                   ("the well hangs clear of 120 g of salt, also when it is poured loosely", dry(DOWN), dry(DOWN + 5)),
                   ("the lid covers the glass rim as drawn and the mouth at any turn", covers(REACH), covers(REACH - 4)),
                   ("a push anywhere in the well lies over the foot and cannot tip the dish", over(0), over(4)),
                   (f"the rim carries {HELD} g at its worst point before the dish tips", steady(0), steady(9)),
                   ("as a dish the rim floats high enough for a fingertip", floats(DOWN), floats(4)),
                   ("a helping of 15 g lies 3 mm or more below the rim of the dish", helping(DOWN + LT - 3), helping(WF + 4)),
                   ("the name lies inside its white patch", patch(MARK_WIDE), patch(MARK_WIDE + 12))])


if __name__ == "__main__":
    if "--prove" in sys.argv:
        raise SystemExit(0 if prove() else 1)
    folder = BRAND / "coi"
    drawing(folder)
    transfer(folder)
    geometry(folder)
    print("salt", round(level(SALT_ML), 1), "free under the well", round(H - DOWN - level(SALT_ML), 1), "loose", round(H - DOWN - level(LOOSE_ML), 1), "well holds", round(hollow() / 1000, 1),
          "ml, lid", round(grams()), "g, tips at", round(tips_at(well(DOWN))), "g, turn", TURN, "foot", [round(b - a, 1) for a, b in zip(well(DOWN).bounds[:2], well(DOWN).bounds[2:])])
    checked("bowl-enamel")
