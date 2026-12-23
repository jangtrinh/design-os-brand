"""Túi đổ đầy (120 g) and Gói mảnh (8 g): flat printed webs, front and back, with seal edges and the red corner that tears off
from a notch at either end of its tear line.

    python source/tui.py            writes tui/ and the surfaces pouch and sachet
    python source/tui.py --prove    plants one fault per check and shows that each is caught
"""
import math
import sys

from shapely import affinity
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import polylabel, unary_union

import slab
from bemanh import KINDS, flip, text
from design_os_brand import typeface
from sheet import BRAND, RED, WHITE, Items, checked, dieline, path_of, proven, record, save, scene, surface

GAP, BLEED, NOTCH = 2.6, 2.0, 1.6       # between windows; bleed of the film; width of a tear notch at the edge
FONT = BRAND / "fonts/BricolageGrotesque-Bold.ttf"


def parallel_chip():
    """the chip of the slab with its right side made parallel to the left, as film edges are"""
    p = list(slab.OUT)
    a, b = p[0], p[1]
    t = math.atan2(b[1] - a[1], b[0] - a[0])
    y = p[4][1]
    p[4] = (p[3][0] + (y - p[3][1]) / math.tan(t), y)
    return p


CHIP = parallel_chip()
BAGS = {
    "pouch": {"pct": 24, "amount": 120, "k": 0.62, "seal": 7, "notch": 3, "tear": 19, "mark": (50, -13.0, 41.85),
              "name": (8.3, -38.0, 22.6), "qty": (8.2, None), "number": (8.1, 6.5, 0.1, 4.4, 0)},
    "sachet": {"pct": 36, "amount": 8, "k": 0.40, "seal": 4, "notch": 2, "tear": 12.5, "mark": (32, -12.0, 26.2),
               "name": (9.7, -33.0, 9.4), "qty": (9.6, (9.0, -3.0)), "number": (9.5, 7.1, 7.2, 0.4, -0.45)},
}


def scaled(g, k):
    return affinity.scale(g, k, k, origin=(0, 0))


def notch(at, other, deep):
    """a V cut into the edge at one end of the tear line, its point on that line; returns the V and its point"""
    long = math.dist(at, other)
    d = ((other[0] - at[0]) / long, (other[1] - at[1]) / long)
    point, out, half = (at[0] + d[0] * deep, at[1] + d[1] * deep), (at[0] - d[0], at[1] - d[1]), NOTCH / 2 * (deep + 1) / deep
    return Polygon([point, (out[0] - d[1] * half, out[1] + d[0] * half), (out[0] + d[1] * half, out[1] - d[0] * half)]), point


def shapes(kind, deep=None):
    """outline with its two notches, rest, torn corner, tear line from notch to notch, and windows of one bag, in mm with y up"""
    bag = BAGS[kind]
    k, g = bag["k"], Polygon(CHIP)
    a, b = CHIP[2], CHIP[3]
    long = math.dist(a, b)
    n = ((a[1] - b[1]) / long, (b[0] - a[0]) / long)
    n = n if n[0] * 50 + n[1] * 50 > 0 else (-n[0], -n[1])
    t = bag["tear"] / k
    far = slab.beyond(a, (-n[0], -n[1]), t)
    cut = LineString([(a[0] - n[0] * t - n[1] * 300, a[1] - n[1] * t + n[0] * 300), (a[0] - n[0] * t + n[1] * 300, a[1] - n[1] * t - n[0] * 300)])
    ends = g.exterior.intersection(cut.buffer(0.02))
    ends = sorted((q.centroid.x * k, q.centroid.y * k) for q in ends.geoms)
    (v1, p1), (v2, p2) = notch(*ends, deep or bag["notch"]), notch(*ends[::-1], deep or bag["notch"])
    ends = [p1, p2]
    outline = slab.blunt(scaled(g, k)).difference(unary_union([v1, v2]))
    rest, corner = outline.intersection(scaled(far, k)), outline.difference(scaled(far, k))
    inner = scaled(g, k).buffer(-bag["seal"], join_style=2)
    if kind == "pouch":
        cells = {i: scaled(c.buffer(-GAP / 2, join_style=2), k) for i, c in enumerate(slab.CELLS)}
    else:
        cells = {7: Polygon([(-60, 5.6), (1.6, 7.2), (4.6, -15.2), (-60, -18.2)]), 4: Polygon([(-60, -20.8), (3, -17.6), (-11, -70), (-60, -70)]),
                 0: Polygon([(7.4, -7.6), (70, -4), (70, -70), (-8.2, -70), (5.9, -17.4)])}
    cells = {i: slab.rounded(c.intersection(inner.buffer(-1.2)).difference(corner.buffer(1.5)), 1.4) for i, c in cells.items()}
    reds = (7,) if kind == "pouch" else (7, 4)
    return {"outline": outline, "rest": rest, "corner": corner, "ends": ends, "n": n, "inner": inner,
            "red": {i: c for i, c in cells.items() if i in reds}, "windows": [c for i, c in cells.items() if i not in reds and c.area > 8]}


def build(kind, folder):
    bag, s = BAGS[kind], shapes(kind)
    pct, recipe = bag["pct"], KINDS[bag["pct"]]
    left, low, right, top = s["outline"].bounds
    front, back = flip(8 - left, 8 + top), flip(8 + right - left + 10 + right, 8 + top, True)
    panels = {"front": front(s["outline"]), "back": back(s["outline"])}
    size, width, height, faces = dieline(folder / f"{kind}-dieline.svg", panels)
    score(folder / f"{kind}-score.svg", [front(LineString(s["ends"])), back(LineString(s["ends"]))], width, height)
    clear = unary_union(s["windows"])
    under = [(front(s["rest"].difference(clear)), WHITE), (back(s["rest"]), WHITE),
             (front(s["corner"].buffer(BLEED, join_style=2).difference(s["rest"])), RED),
             (back(s["corner"].buffer(BLEED, join_style=2).difference(s["rest"])), RED)]
    under += [(front(c), RED) for c in s["red"].values()]
    items = Items(faces)

    def at(panel, move, x, y):
        p = move(Point(x, y))
        return panel, round(p.x, 3), round(p.y, 3)
    wide, mx, my = bag["mark"]
    items.mark(*at("front", front, mx, my), wide)
    name_size, nx, ny = bag["name"]
    items.words(*at("front", front, nx, ny), name_size, "Muối ớt giã", label="product-name")
    qty_size, spot = bag["qty"]
    if spot is None:
        spot = (nx + typeface.outline(FONT, "Muối ớt giã", name_size).width + name_size * 0.3, ny)
    items.words(*at("front", front, *spot), qty_size, f"{bag['amount']} g", label="net-quantity")
    p = polylabel(s["red"][7].buffer(-1), 0.3)
    big, small, dx, dy, shift = bag["number"]
    items.words(*at("front", front, p.x + dx, p.y + dy), big, f"{pct}%", "paper", align="middle")
    items.words(*at("front", front, p.x + dx + shift, p.y + dy - small * 0.92), small, "ớt", "paper", align="middle")

    blocks = [("ingredients", [f"Thành phần: muối {recipe['salt']}%, ớt {pct}%,", "đường 8%, tỏi 6%"]),
              ("storage", ["Bảo quản: nơi khô mát,", "đậy kín sau khi mở"]), ("warnings", ["Cảnh báo: rất mặn và cay, có tỏi"]),
              ("made-on", ["Ngày sản xuất: in trên mép hàn"]), ("best-before", ["Hạn sử dụng: 12 tháng", "kể từ ngày sản xuất"]),
              ("responsible", ["Bếp Chấm Phá (tên giả định)", "2 đường Ví Dụ, phường Mẫu,", "Việt Nam"]), ("origin", ["Sản xuất tại Việt Nam"]),
              ("nutrition", ["Trong 100 g (số liệu giả định):", f"{recipe['energy']} kcal, chất đạm {recipe['protein']} g,",
                             f"carbohydrat {recipe['carbs']} g, đường 11 g,", f"chất béo {recipe['fat']} g, natri {recipe['sodium']} mg"]),
              (None, ["Mẫu thử, không phải hàng bán"])]
    em, lead, gap = (3.0, 1.3, 1.0) if kind == "pouch" else (2.0, 1.2, 0.35)
    tall = sum(em * lead * len(lines) + gap for _, lines in blocks)
    middle = scaled(Polygon(CHIP), bag["k"]).centroid.x
    y = min(top - bag["seal"] - (26 if kind == "pouch" else 17), (top + low) / 2 + tall / 2)
    for label, lines in blocks:
        more = {"label": label} if label else {}
        items.words(*at("back", back, middle, y), em, lines, "stone", "label", leading=lead, align="middle", **more)
        y -= em * lead * len(lines) + gap
    behind = scene(folder, f"{kind}-print.svg", under, faces, width, height)
    entry = surface(kind, folder, f"{'Túi' if kind == 'pouch' else 'Gói'} {bag['amount']} g: tấm trước và tấm sau", size, wide,
                    material="adhesive-label", process="gravure",
                    label={"market": "VN", "goods": "food", "net_amount": bag["amount"], "net_unit": "g", "nutrition": "shown"})
    record(entry, {"scenes": [behind], "items": items.list})
    white = unary_union([g for g, _ in under]).intersection(unary_union(list(faces.values())).buffer(BLEED, join_style=2))
    save(folder / f"{kind}-white-plate.svg", f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width:g} {height:g}" width="{width:g}mm" height="{height:g}mm">'
                                             f'<path d="{path_of(white)}" fill="#000000" fill-rule="evenodd"/></svg>\n')
    save(folder / f"{kind}-geometry.json", {
        "outline": slab.ring(s["outline"]), "rest": slab.ring(s["rest"]), "corner": slab.ring(s["corner"]), "ends": s["ends"], "n": s["n"],
        "inner": slab.ring(s["inner"].difference(scaled_corner(s))), "seal": bag["seal"], "front": [8 - left, 8 + top],
        "windows": [slab.ring(w) for w in s["windows"]], "red": [slab.ring(w) for w in s["red"].values()], "share": pct / 100})
    cut = math.dist(*s["ends"])
    drawing(kind, folder, s, bag, cut)
    print(kind, "size", [round(right - left), round(top - low)], "tear line", round(cut, 1), "between the seals", round(cut - 2 * bag["seal"], 1))


def scaled_corner(s):
    """the torn corner without its notches, so the inside of the bag ends in one straight line"""
    return s["corner"].convex_hull


def score(path, lines, width, height):
    """the tear line for the maker who scores the film; a scored line is not a cut, so it is not in the dieline"""
    drawn = "".join(f'<path d="M{a[0]:.3f} {a[1]:.3f}L{b[0]:.3f} {b[1]:.3f}" fill="none" stroke="{RED}" stroke-width="0.25"/>' for a, b in (list(t.coords) for t in lines))
    save(path, f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width:g} {height:g}" width="{width:g}mm" height="{height:g}mm">{drawn}</svg>\n')


def drawing(kind, folder, s, bag, cut):
    """the finished bag from the front: seals, tear line and the two notches it starts from"""
    left, low, right, top = s["outline"].bounds
    move = flip(10 - left, 16 + top)

    def draw(g, w=0.3, dash="", colour="#2b2523"):
        extra = f' stroke-dasharray="{dash}"' if dash else ""
        return f'<path d="{path_of(move(g))}" fill="none" stroke="{colour}" stroke-width="{w}"{extra}/>'
    out = [draw(s["outline"], 0.5), draw(s["inner"], 0.2, "2 1.5")]
    out += [draw(w, 0.2) for w in [*s["windows"], *s["red"].values()]]
    a, b = (move(Point(p)) for p in s["ends"])
    out.append(f'<path d="M{a.x:.2f} {a.y:.2f}L{b.x:.2f} {b.y:.2f}" fill="none" stroke="{RED}" stroke-width="0.5" stroke-dasharray="3 1.5"/>')
    wide, high = right - left + 80, top - low + 39
    out += [text(10, 7, f"{'Túi' if kind == 'pouch' else 'Gói'} {bag['amount']} g, mặt trước; mm. Hàn nhiệt {bag['seal']} mm (nét đứt).", 3.2),
            text(10, high - 14, f"Đường xé (đỏ) dài {round(cut)}, nối hai khía mồi. Rộng {right - left:.0f}, cao {top - low:.0f}.", 3.2),
            text(10, high - 9, f"Khía mồi chữ V ở hai đầu: sâu {bag['notch']}, rộng {str(NOTCH).replace('.', ',')}, nằm trong mép hàn; xé từ đầu nào cũng được.", 3.2),
            text(10, high - 4, "Lực hàn, lực xé và độ sâu khía: nhà làm màng xác nhận.", 3.2)]
    save(folder / f"{kind}-drawing.svg", f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {wide:.0f} {high:.0f}" width="{wide:.0f}mm" height="{high:.0f}mm">'
                                         f'<path d="M0 0H{wide:.0f}V{high:.0f}H0Z" fill="#ffffff"/>{"".join(out)}</svg>\n')


def prove():
    made = {k: shapes(k) for k in BAGS}
    sealed = lambda s, grow: all(s["inner"].buffer(1e-6).covers(w.buffer(grow)) for w in [*s["windows"], *s["red"].values()])
    count = lambda k, extra: (len(made[k]["red"]) + extra) * 12 == BAGS[k]["pct"]
    shut = lambda more: all(shapes(k, BAGS[k]["notch"] + more)["inner"].distance(Point(p)) >= 1.5 for k in BAGS for p in shapes(k, BAGS[k]["notch"] + more)["ends"])
    clear = lambda s, shift: all(not w.intersects(affinity.translate(s["corner"], -shift, -shift)) for w in s["windows"])
    return proven([("every window and red piece lies inside the seals", all(sealed(s, 0) for s in made.values()), all(sealed(s, 2) for s in made.values())),
                   ("red pieces plus the torn corner, x 12, is the number", all(count(k, 1) for k in BAGS), all(count(k, 0) for k in BAGS)),
                   ("both tear notches end in the weld, 1.5 mm or more before the salt", shut(0), shut(3)),
                   ("no window reaches the torn corner", all(clear(s, 0) for s in made.values()), all(clear(s, 9) for s in made.values()))])


if __name__ == "__main__":
    if "--prove" in sys.argv:
        raise SystemExit(0 if prove() else 1)
    folder = BRAND / "tui"
    for kind in BAGS:
        build(kind, folder)
    checked("pouch", "sachet")
