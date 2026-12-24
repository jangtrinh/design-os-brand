"""Cối chấm: a low faceted bowl of clear pressed glass and its lid, one piece of glazed stoneware, cream inside and red outside.
The lid closes the glass in one position. Lifted off and set down the same way up, it is the dish.

    python source/coi.py            writes coi/ (maker's drawing, enamel transfer, shapes) and the surface bowl-enamel
    python source/coi.py --prove    plants one fault per check and shows that each is caught
"""
import json
import math
import sys

from shapely import affinity
from shapely.geometry import LineString, Point, Polygon, box

import chip
import glass
import lid
from drawing import Page, readable
from sheet import BRAND, MARK_TALL, RED, Items, checked, dieline, path_of, proven, record, save, surface

PATCH = [(-20.4, -9.8), (-22.2, 7.8), (-3, 12.2), (21, 10), (21, -0.5), (17.9, -10.8)]                    # white enamel under the name
MARK_WIDE, MARK_UP = 34, 33
LEFT, TOP = 8 - PATCH[1][0], 8 + PATCH[2][1]                                                             # the middle of the name on the transfer sheet
CLAY, CREAM = "#e9d8bd", "#f7eede"                                                                       # how the drawing shows bare clay and cream glaze


def comma(v, n=1):
    return f"{v:.{n}f}".rstrip("0").rstrip(".") if n else f"{v:.0f}"


def cut(g):
    """an outline cut through the middle of the mouth: its left and its right end"""
    return lid.here(g).intersection(LineString([(-200, 0), (200, 0)])).bounds[::2]


def lid_cut():
    """the lid cut through its middle: a closed outline and, as an open line, the glaze of the well"""
    half = lid.STEPS // 2
    side = lambda rows, k: [(r[k], z) for z, r in rows]
    crown = lambda k: [(lid.LIP[k] - lid.WALL / 2 - lid.WALL / 2 * math.cos(math.pi * n / 8), lid.TOP - 1.4 + 1.4 * math.sin(math.pi * n / 8)) for n in range(1, 8)]
    ring = [(lid.FOOT, 0), (lid.FOOT - lid.RING, 0), (lid.FOOT - lid.RING - 1.8, lid.HOLLOW)]
    right, left = ([*side(lid.inner(), k)[::-1], *crown(k), *side(lid.outer(), k), *ring] for k in (0, half))
    mirrored = lambda row: [(-r, z) for r, z in row]
    well = mirrored(side(lid.inner(), half)) + side(lid.inner(), 0)[::-1]
    return Polygon(right + mirrored(left)[::-1]), well


def drawing():
    """plan of the glass, the shut bowl cut through, the lid from above, the lid standing as a dish, and the enamel patch; full size, mm"""
    page = Page(520, 312)
    size = lambda g: tuple(b - a for a, b in zip(g.bounds[:2], g.bounds[2:]))
    solid, well = lid_cut()

    def plan(g, at, w=0.35, dash=""):
        page.line(affinity.affine_transform(g, [1, 0, 0, -1, at[0], at[1]]), w, dash=dash)

    def section(x, y):
        """the lid cut through its middle, its foot at y"""
        page.line(affinity.affine_transform(solid, [1, 0, 0, -1, x, y]), 0.4, fill=CLAY)
        page.line([(x + a, y - b) for a, b in well], 0.9)
    one, two, three, high, deep = 90, 262, 434, 98, 226
    page.list(12, 18, ["Cối Chấm. File gốc tỉ lệ 1:1, mm. Thủy tinh ép trong, nắp gốm một mảnh, nhấc ra là đĩa. Kích thước sau nung; thợ tính độ co.",
                       "Men kem trong lòng (nét đậm), men đỏ mặt ngoài. Để mộc: chân nắp và gờ tựa lên kính."])
    # the glass from above
    rim, foot = glass.outside(glass.H), glass.outside(0)
    plan(rim, (one, high), 0.5)
    plan(glass.MOUTH, (one, high))
    plan(foot, (one, high), 0.2, "2 1.5")
    page.across(one + rim.bounds[0], one + rim.bounds[2], high - rim.bounds[1] + 11, comma(size(rim)[0], 0))
    page.upright(one + rim.bounds[0] - 8, high - rim.bounds[3], high - rim.bounds[1], comma(size(rim)[1], 0), -1)
    page.list(one, 172, [f"Cối nhìn từ trên, cạnh đứng bo {glass.EDGE:g} ở miệng", f"Lòng {size(glass.MOUTH)[0]:.0f}, đế bằng {glass.FOOT:.0%} miệng"], anchor="middle")
    # the lid from above
    lip, inner = lid.ring(lid.LIP), lid.ring([r - lid.WALL for r in lid.LIP])
    plan(lip, (three, high), 0.5)
    plan(inner, (three, high))
    plan(Point(0, 0).buffer(lid.ROUND * 0.38), (three, high), 0.2)
    plan(Point(0, 0).buffer(lid.FOOT), (three, high), 0.25, "2 1.5")
    page.across(three + lip.bounds[0], three + lip.bounds[2], high - lip.bounds[1] + 11, comma(size(lip)[0], 0))
    page.upright(three + lip.bounds[2] + 8, high - lip.bounds[3], high - lip.bounds[1], comma(size(lip)[1], 0))
    page.list(three, 172, [f"Nắp nhìn từ trên: vành {comma(lid.WALL)}, chờm kính {comma(lid.OVER)}", f"Tám cạnh theo kính, chỉ khít một chiều; hở {comma(lid.PLAY)}"], anchor="middle")
    # the shut bowl
    z, base = glass.level(glass.SALT_ML), 134
    ends = lambda h, inside: cut(glass.inside(h) if inside else glass.outside(h))
    outer, hole = [(h, ends(h, False)) for h in (0, glass.H)], [(h, ends(h, True)) for h in (glass.H, glass.FLOOR + glass.BEND, glass.FLOOR + 0.9, glass.FLOOR)]
    page.line(Polygon([(two + e[0], base - h) for h, e in outer] + [(two + e[0], base - h) for h, e in hole] + [(two + e[1], base - h) for h, e in hole[::-1]]
                      + [(two + e[1], base - h) for h, e in outer[::-1]]), 0.5)
    wet = ends(z, True)
    page.line([(two + wet[0], base - z), (two + wet[1], base - z)], 0.5, RED)
    section(two, base - glass.H + lid.LEDGE)
    page.upright(two + outer[1][1][1] + 13, base - lid.SHUT, base, comma(lid.SHUT))
    page.upright(two - 22, base - z, base - glass.FLOOR, f"muối {comma(z - glass.FLOOR, 0)}")
    free = lambda ml: comma(glass.H - lid.LEDGE - glass.level(ml))
    page.list(two, 172, [f"Đậy nắp: kính cao {glass.H}, thành {comma(glass.WALL)}, đáy {glass.FLOOR}, miệng bo tròn",
                         f"Vạch đỏ: 120 g muối, cách chân nắp {free(glass.SALT_ML)} (muối xốp: {free(glass.LOOSE_ML)})"], anchor="middle")
    # the lid as a dish
    top, edge = deep - lid.TOP, two + lid.LIP[0]
    section(two, deep)
    page.line([(two - 74, deep), (two + 86, deep)], 0.3)
    page.upright(edge + 14, top, deep, comma(lid.TOP))
    page.upright(two - 62, deep - lid.LEDGE, deep, f"hở {comma(lid.LEDGE)}", -1)
    page.upright(two, top, deep - lid.FLOOR, f"sâu {comma(lid.TOP - lid.FLOOR)}")
    page.line([(edge - 1.5, top - 12), (edge - 1.5, top - 1.5)], 0.5, RED)
    page.line([(edge - 3.1, top - 4.5), (edge - 1.5, top - 1.2), (edge + 0.1, top - 4.5)], 0.5, RED)
    page.say(edge + 3, top - 5, f"nghiêng từ {lid.tips():.0f} g", colour=RED)
    page.list(two, deep + 13, [f"Nhấc nắp, đặt xuống: thành đĩa. Vòng chân rộng {2 * lid.FOOT:.0f}", f"Chỗ mỏng nhất {comma(lid.wall())}; chứa {lid.holds(lid.TOP):.0f} ml; nặng khoảng {lid.grams():.0f} g"], anchor="middle")
    # the enamel patch
    patch = Polygon(PATCH)
    plan(patch, (one, deep - 6))
    page.across(one + patch.bounds[0], one + patch.bounds[2], deep + 17, comma(size(patch)[0]))
    page.upright(one + patch.bounds[0] - 7, deep - 6 - patch.bounds[3], deep - 6 - patch.bounds[1], comma(size(patch)[1]), -1)
    page.list(one, deep + 30, ["Mảng men trắng dưới tên,", f"tâm cao {MARK_UP}, nằm trên phần phẳng"], "#2b2523", "middle")
    page.list(12, 286, ["Hai men và thủy tinh chạm thức ăn: phải có kết quả thử thôi nhiễm trước khi bán. Nắp không kín hơi.",
                        f"Số tính với muối 0,9 g/ml, muối xốp 0,8; gốm {lid.CLAY} g/ml. Độ khít giữa gốm và kính: xưởng xác nhận."], RED)
    return page


def transfer(folder):
    """the white enamel patch with the name on it, to be made as a fired transfer"""
    move = lambda g: affinity.affine_transform(g, [1, 0, 0, -1, LEFT, TOP])
    size, width, height, faces = dieline(folder / "bowl-enamel-dieline.svg", {"patch": move(chip.rounded(Polygon(PATCH), 1.6))})
    items = Items(faces)
    p = move(Point(0, 0))
    items.mark("patch", p.x, p.y, MARK_WIDE)
    record(surface("bowl-enamel", folder, "Đề can nung cối thủy tinh: tên trên mảng men trắng", size, MARK_WIDE, material="adhesive-label", process="digital"),
           {"floods": [{"panels": ["patch"], "colour": "paper"}], "items": items.list})
    save(folder / "bowl-enamel-white-plate.svg", f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width:g} {height:g}" width="{width:g}mm" height="{height:g}mm">'
                                                 f'<path d="{path_of(faces["patch"])}" fill="#000000"/></svg>\n')


def geometry(folder):
    """what the studio builds from: skins as heights with 720 radii each, the glass round its own middle and the lid round the middle of the mouth"""
    rows = lambda skin, n=3: [[round(z, 3), [round(v, n) for v in radii]] for z, radii in skin]
    z, corners = glass.level(glass.SALT_ML), [glass.polar(r, a) for a, r in glass.CORNERS]
    salt = [glass.FLOOR, glass.FLOOR + 0.9, glass.FLOOR + glass.BEND, *[glass.FLOOR + glass.BEND + (z - glass.FLOOR - glass.BEND) * n / 3 for n in (1, 2, 3)]]
    save(folder / "geometry.json", json.dumps({
        "height": glass.H, "glass": rows(glass.skin(), 4), "side": [corners[0], corners[1]], "foot": glass.FOOT, "salt": rows([v, glass.around(glass.inside(v))] for v in salt),
        "patch": chip.ring(chip.rounded(Polygon(PATCH), 1.6)), "patch_at": [LEFT, TOP], "mark_up": MARK_UP,
        "lid": {"inner": rows(lid.inner()), "outer": rows(lid.outer()), "lip": [round(v, 3) for v in lid.LIP], "wall": lid.WALL, "top": lid.TOP, "ledge": lid.LEDGE,
                "floor": lid.FLOOR, "hollow": lid.HOLLOW, "foot": lid.FOOT, "at": [glass.CENTRE.x, glass.CENTRE.y], "mound": [round(lid.mound(), 2), 33.0]}}) + "\n")


def prove():
    patch = lambda wide: Polygon(PATCH).contains(box(-wide / 2, -wide * MARK_TALL * 0.5, wide / 2, wide * MARK_TALL * 0.5))
    flat = lambda down: glass.facet().buffer(-0.4).contains(affinity.translate(Polygon(PATCH), 0, MARK_UP - down))
    return proven([*lid.claims(), ("the name lies inside its white patch", patch(MARK_WIDE), patch(MARK_WIDE + 12)),
                   ("the patch lies on the flat of the glass, clear of its rounded edges", flat(0), flat(8)),
                   ("no lettering on the drawing touches a line", *readable(drawing()))])


if __name__ == "__main__":
    if "--prove" in sys.argv:
        raise SystemExit(0 if prove() else 1)
    folder = BRAND / "coi"
    drawing().write(folder / "bowl-drawing.svg")
    transfer(folder)
    geometry(folder)
    print("salt", round(glass.level(glass.SALT_ML), 1), "shut", round(lid.SHUT, 1), "lid holds", round(lid.holds(lid.TOP), 1), "ml, weighs", round(lid.grams()), "g, tips at", round(lid.tips()),
          "g, thinnest wall", round(lid.wall(), 2), "widest", [round(2 * v) for v in (min(lid.LIP), max(lid.LIP))])
    raise SystemExit(0 if checked("bowl-enamel") else 1)
