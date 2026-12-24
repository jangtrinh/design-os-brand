"""Túi đổ đầy (120 g) and Gói mảnh (8 g): flat printed webs, front and back, with seal edges and the red corner that tears off
from a notch at either end of its tear line. The front is a broken white plate: fine grey crack lines, red pieces that count the chilli, few clear windows.

    python source/tui.py            writes tui/ and the surfaces pouch and sachet
    python source/tui.py --prove    plants one fault per check and shows that each is caught
"""
import math
import sys

from shapely import affinity
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import linemerge, polylabel, unary_union

import chip
from drawing import Page, readable
from design_os_brand import typeface
from sheet import BRAND, MARK_TALL, RED, WHITE, Items, checked, dieline, flip, ink_of, proven, record, save, scene, surface, white_plate

GAP, BLEED, NOTCH = 2.6, 2.0, 1.6       # between windows; bleed of the film; width of a tear notch at the edge
SOFT = {"pouch": 9, "sachet": 6}        # radius of the corners of the bag
LEAD = 1.3                              # line to line on the back, in type sizes
RECIPE = {24: {"salt": 62, "energy": 134, "protein": 3, "carbs": 23, "fat": 4, "sodium": "24 400"},          # assumed, by the share of chilli
          36: {"salt": 50, "energy": 150, "protein": 4, "carbs": 26, "fat": 5, "sodium": "19 700"}}
FONT = BRAND / "fonts/BricolageGrotesque-Bold.ttf"


def parallel_chip():
    """the chip with its right side made parallel to the left, as film edges are"""
    p = list(chip.OUT)
    a, b = p[0], p[1]
    t = math.atan2(b[1] - a[1], b[0] - a[0])
    y = p[4][1]
    p[4] = (p[3][0] + (y - p[3][1]) / math.tan(t), y)
    return p


CHIP = parallel_chip()
BAGS = {
    "pouch": {"pct": 24, "amount": 120, "k": 0.62, "seal": 7, "notch": 3, "tear": 19, "mark": (48, -5.5, 42.0),
              "windows": (2, 3), "line": 0.6, "keep": ["Bảo quản: nơi khô mát,", "mở rồi thì cất trong hũ kín"], "name": (8.3, -30.0, 21.4), "qty": (8.2, None), "number": (8.1, 6.5, 0.1, 4.4, 0), "em": 3.0, "gap": 1.0, "margin": 5, "back": (2, 37)},
    "sachet": {"pct": 36, "amount": 8, "k": 0.40, "seal": 4, "notch": 2, "tear": 12.5, "mark": (30, -9.0, 26.25),
               "windows": (0,), "line": 0.45, "keep": ["Bảo quản: nơi khô mát,", "mở rồi thì dùng hết"], "name": (9.2, -24.5, 9.4), "qty": (9.0, (9.0, -3.0)), "number": (9.0, 7.1, 7.2, 0.4, -0.45), "em": 2.0, "gap": 0.5, "margin": 3, "back": (0, 24)},
}


def scaled(g, k):
    return affinity.scale(g, k, k, origin=(0, 0))


def notch(at, other, deep):
    """a V cut into the edge at one end of the tear line, its point on that line; returns the V and its point"""
    long = math.dist(at, other)
    d = ((other[0] - at[0]) / long, (other[1] - at[1]) / long)
    point, out, half = (at[0] + d[0] * deep, at[1] + d[1] * deep), (at[0] - d[0], at[1] - d[1]), NOTCH / 2 * (deep + 1) / deep
    return Polygon([point, (out[0] - d[1] * half, out[1] + d[0] * half), (out[0] + d[1] * half, out[1] - d[0] * half)]), point


def cracks(k):
    """the lines along which the pieces of the pouch part, each run on past the edge of the bag"""
    edge = Polygon(chip.OUT).exterior
    lines = linemerge(unary_union([c.exterior for c in chip.CELLS]).difference(edge.buffer(0.3)))
    out = []
    for line in getattr(lines, "geoms", [lines]):
        p = list(line.coords)
        for a, b in ((p[0], p[1]), (p[-1], p[-2])):
            if edge.distance(Point(a)) < 0.5:
                long = math.dist(a, b)
                out.append(LineString([b, (a[0] + (a[0] - b[0]) / long * 40, a[1] + (a[1] - b[1]) / long * 40)]))
        out.append(line)
    return scaled(unary_union(out), k)


SACHET_CRACKS = unary_union([LineString(p) for p in ([(4.5, -16.9), (-13.4, -84)], [(6.0, -8.4), (90, -3.6)], [(4.5, -16.9), (-90, -21.7)], [(1.6, 8.5), (-90, 6.1)])])


def shapes(kind, deep=None):
    """outline with its two notches, rest, torn corner, tear line from notch to notch, and the pieces of one bag: red, clear and white; in mm with y up"""
    bag = BAGS[kind]
    k, g = bag["k"], Polygon(CHIP)
    a, b = CHIP[2], CHIP[3]
    long = math.dist(a, b)
    n = ((a[1] - b[1]) / long, (b[0] - a[0]) / long)
    n = n if n[0] * 50 + n[1] * 50 > 0 else (-n[0], -n[1])
    t = bag["tear"] / k
    far = chip.beyond(a, (-n[0], -n[1]), t)
    cut = LineString([(a[0] - n[0] * t - n[1] * 300, a[1] - n[1] * t + n[0] * 300), (a[0] - n[0] * t + n[1] * 300, a[1] - n[1] * t - n[0] * 300)])
    ends = g.exterior.intersection(cut.buffer(0.02))
    ends = sorted((q.centroid.x * k, q.centroid.y * k) for q in ends.geoms)
    (v1, p1), (v2, p2) = notch(*ends, deep or bag["notch"]), notch(*ends[::-1], deep or bag["notch"])
    ends = [p1, p2]
    outline = chip.rounded(scaled(g, k), SOFT[kind]).difference(unary_union([v1, v2]))
    rest, corner = outline.intersection(scaled(far, k)), outline.difference(scaled(far, k))
    inner = scaled(g, k).buffer(-bag["seal"], join_style=2)
    if kind == "pouch":
        cells = {i: scaled(c.buffer(-GAP / 2, join_style=2), k) for i, c in enumerate(chip.CELLS)}
    else:
        cells = {7: Polygon([(-60, 5.6), (1.6, 7.2), (4.6, -15.2), (-60, -18.2)]), 4: Polygon([(-60, -20.8), (3, -17.6), (-11, -70), (-60, -70)]),
                 0: Polygon([(7.4, -7.6), (70, -4), (70, -70), (-8.2, -70), (5.9, -17.4)])}
    cells = {i: chip.rounded(c.intersection(inner.buffer(-1.2)).difference(corner.buffer(1.5)), 1.4) for i, c in cells.items()}
    reds = (7,) if kind == "pouch" else (7, 4)
    red, windows = {i: cells[i] for i in reds}, [cells[i] for i in bag["windows"]]
    lines = (cracks(k) if kind == "pouch" else SACHET_CRACKS).buffer(bag["line"] / 2, cap_style=2, join_style=2)
    lines = lines.difference(unary_union([*red.values(), *windows]).buffer(GAP * k * 1.5))          # beside a red or a clear piece the white gap itself is the crack
    lines = lines.intersection(outline).difference(corner.buffer(1.5))
    lines = unary_union([g for g in getattr(lines, "geoms", [lines]) if g.area > 3.4 * bag["line"]])
    past = lines.buffer(0.01).intersection(outline.exterior).buffer(BLEED + 0.6, cap_style=2)          # past the cut each line runs on square to the edge, so a shifted knife never shows its end
    lines = lines.union(past.difference(outline))
    return {"outline": outline, "rest": rest, "corner": corner, "ends": ends, "n": n, "inner": inner, "red": red, "windows": windows, "lines": lines,
            "brow": max(c.bounds[3] for c in cells.values())}


def small_print(kind, s):
    """the legal lines of the back with their places, the flake of the white ground that is kept free for them, and the ground they need with the blank for the date,
    all as seen through the front. Every side of the flake runs along a side of the bag."""
    bag, recipe = BAGS[kind], RECIPE[BAGS[kind]["pct"]]
    pct, em, gap = bag["pct"], bag["em"], bag["gap"]
    said = [("ingredients", [f"Thành phần: muối {recipe['salt']}%, ớt {pct}%,", "đường 8%, tỏi 6%"]),
            ("storage", bag["keep"]), ("warnings", ["Cảnh báo: rất mặn và cay, có tỏi"]),
            ("best-before", ["Hạn sử dụng: 12 tháng", "kể từ ngày sản xuất"]),
            ("responsible", ["Bếp Chấm Phá (tên giả định)", "2 đường Ví Dụ, phường Mẫu,", "Việt Nam"]), ("origin", ["Sản xuất tại Việt Nam"]),
            ("nutrition", ["Trong 100 g (số liệu giả định):", f"{recipe['energy']} kcal, chất đạm {recipe['protein']} g,",
                           f"carbohydrat {recipe['carbs']} g, đường 11 g,", f"chất béo {recipe['fat']} g, natri {recipe['sodium']} mg"]),
            (None, ["Mẫu thử, không phải hàng bán"]), ("made-on", ["Ngày sản xuất: in dưới dòng này"])]
    x, y = bag["back"]
    blocks, there = [], []
    for label, lines in said:
        blocks.append(((x, y), label, lines))
        for line in lines:
            half = typeface.outline(FONT.with_name("BricolageGrotesque-Regular.ttf"), line, em).width / 2
            there.append(box(x - half, y - 0.25 * em, x + half, y + 0.9 * em))
            y -= em * LEAD
        y -= gap
    date = box(x - 7 * em, y - 0.6 * em, x + 7 * em, y + 0.9 * em)
    words, flake, heart = unary_union([*there, date]), box(-200, -200, 200, 200), Polygon(CHIP).centroid
    for a, b in zip(CHIP, CHIP[1:] + CHIP[:1]):
        out = ((b[1] - a[1]) / math.dist(a, b), (a[0] - b[0]) / math.dist(a, b))
        if out[0] * (a[0] - heart.x) + out[1] * (a[1] - heart.y) < 0:
            out = (-out[0], -out[1])
        far = max(p[0] * out[0] + p[1] * out[1] for p in words.convex_hull.exterior.coords) + bag["margin"]
        flake = flake.intersection(chip.beyond((0, 0), (-out[0], -out[1]), -far))
    return chip.rounded(flake, 1.4), blocks, words


def build(kind, folder):
    bag, s = BAGS[kind], shapes(kind)
    pct, recipe = bag["pct"], RECIPE[bag["pct"]]
    left, low, right, top = s["outline"].bounds
    front, back = flip(8 - left, 8 + top), flip(8 + right - left + 10 + right, 8 + top, True)
    panels = {"front": front(s["outline"]), "back": back(s["outline"])}
    size, width, height, faces = dieline(folder / f"{kind}-dieline.svg", panels)
    score(folder / f"{kind}-score.svg", [front(LineString(s["ends"])), back(LineString(s["ends"]))], width, height)
    clear = unary_union(s["windows"]).buffer(0)
    # one white ground out past the edge on both sides; on it the crack lines, the red pieces and the red corner
    ground = s["outline"].buffer(BLEED, join_style=2, mitre_limit=1.5).buffer(0)
    corner = s["corner"].buffer(BLEED, join_style=2, mitre_limit=1.5).buffer(0).difference(s["rest"])
    plate, blocks, _ = small_print(kind, s)
    under = [(front(ground.difference(clear)), WHITE), (back(ground), WHITE), (front(s["lines"]), ink_of("crack")), (front(corner), RED), (back(corner), RED)]
    under += [(front(c), RED) for c in s["red"].values()]
    items = Items(faces)

    def at(panel, move, x, y):
        p = move(Point(x, y))
        return panel, round(p.x, 3), round(p.y, 3)
    wide, mx, my = bag["mark"]
    items.mark(*at("front", front, mx, my), wide)
    name_size, nx, ny = bag["name"]
    items.words(*at("front", front, nx, ny), name_size, "Muối ớt giã", "stone", label="product-name")
    qty_size, spot = bag["qty"]
    if spot is None:
        spot = (nx + typeface.outline(FONT, "Muối ớt giã", name_size).width + name_size * 0.3, ny)
    items.words(*at("front", front, *spot), qty_size, f"{bag['amount']} g", "stone", label="net-quantity")
    p = polylabel(s["red"][7].buffer(-1), 0.3)
    big, small, dx, dy, shift = bag["number"]
    items.words(*at("front", front, p.x + dx, p.y + dy), big, f"{pct}%", "paper", align="middle")
    items.words(*at("front", front, p.x + dx + shift, p.y + dy - small * 0.92), small, "ớt", "paper", align="middle")

    for (x, y), label, lines in blocks:
        more = {"label": label} if label else {}
        items.words(*at("back", back, x, y), bag["em"], lines, "stone", "label", leading=LEAD, align="middle", **more)
    behind = scene(folder, f"{kind}-print.svg", under, faces, width, height)
    entry = surface(kind, folder, f"{'Túi' if kind == 'pouch' else 'Gói'} {bag['amount']} g: tấm trước và tấm sau", size, wide,
                    material="adhesive-label", process="gravure",
                    label={"market": "VN", "goods": "food", "net_amount": bag["amount"], "net_unit": "g", "nutrition": "shown"})
    record(entry, {"scenes": [behind], "items": items.list})
    white_plate(folder / f"{kind}-white-plate.svg", unary_union([g for g, _ in under]), front(clear), width, height)
    save(folder / f"{kind}-geometry.json", {
        "outline": chip.ring(s["outline"]), "rest": chip.ring(s["rest"]), "corner": chip.ring(s["corner"]), "ends": s["ends"], "n": s["n"],
        "inner": chip.ring(s["inner"].difference(scaled_corner(s))), "seal": bag["seal"], "front": [8 - left, 8 + top],
        "windows": [chip.ring(w) for w in s["windows"]], "red": [chip.ring(w) for w in s["red"].values()], "brow": round(s["brow"], 2), "share": pct / 100,
        "name": [mx - wide / 2, ny - 2, max(mx + wide / 2, nx + typeface.outline(FONT, "Muối ớt giã" + (f" {bag['amount']} g" if spot[1] == ny else ""), name_size).width), my + wide * MARK_TALL / 2]})
    cut = math.dist(*s["ends"])
    drawing(kind, s).write(folder / f"{kind}-drawing.svg")
    print(kind, "size", [round(right - left), round(top - low)], "tear line", round(cut, 1), "between the seals", round(cut - 2 * bag["seal"], 1))


def scaled_corner(s):
    """the torn corner without its notches, so the inside of the bag ends in one straight line"""
    return s["corner"].convex_hull


def score(path, lines, width, height):
    """the tear line for the maker who scores the film; a scored line is not a cut, so it is not in the dieline"""
    drawn = "".join(f'<path d="M{a[0]:.3f} {a[1]:.3f}L{b[0]:.3f} {b[1]:.3f}" fill="none" stroke="{RED}" stroke-width="0.25"/>' for a, b in (list(t.coords) for t in lines))
    save(path, f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width:g} {height:g}" width="{width:g}mm" height="{height:g}mm">{drawn}</svg>\n')


def drawing(kind, s):
    """the finished bag from the front: seals, tear line, the two notches it starts from, and its outer sizes"""
    bag, (left, low, right, top) = BAGS[kind], s["outline"].bounds
    wide, high = right - left, top - low
    page, move = Page(max(186, wide + 46), high + 97), flip(30 - left, 30 + top)
    page.line(move(s["outline"]), 0.5)
    page.line(move(s["inner"]), 0.2, dash="2 1.5")
    for w in [*s["windows"], *s["red"].values()]:
        page.line(move(w), 0.2)
    page.line(move(LineString(s["ends"])), 0.5, RED, "3 1.5")
    page.across(30, 30 + wide, 30 + high + 11, f"{wide:.0f}")
    page.upright(23, 30, 30 + high, f"{high:.0f}", -1)
    page.say(12, 14, f"{'Túi' if kind == 'pouch' else 'Gói'} {bag['amount']} g, mặt trước. File gốc tỉ lệ 1:1, mm.")
    page.list(12, 30 + high + 24, [f"Nét đứt đen: mép hàn nhiệt rộng {bag['seal']}.", f"Nét đứt đỏ: đường xé dài {math.dist(*s['ends']):.0f}, nối hai khía mồi chữ V.",
                                   f"Khía sâu {bag['notch']}, rộng {NOTCH}, xé từ đầu nào cũng được.", "Mực trắng lót nằm dưới mọi mực, lùi 0,2 ở mép ô trong.", "Lực hàn, lực xé, độ sâu khía: nhà làm màng xác nhận."])
    return page


def prove():
    made = {k: shapes(k) for k in BAGS}
    sealed = lambda s, grow: all(s["inner"].buffer(1e-6).covers(w.buffer(grow)) for w in [*s["windows"], *s["red"].values()])
    count = lambda k, extra: (len(made[k]["red"]) + extra) * 12 == BAGS[k]["pct"]
    shut = lambda more: all(shapes(k, BAGS[k]["notch"] + more)["inner"].distance(Point(p)) >= 1.5 for k in BAGS for p in shapes(k, BAGS[k]["notch"] + more)["ends"])
    few = lambda k, more: len(made[k]["windows"]) + more <= {"pouch": 2, "sachet": 1}[k]
    fine = {k: small_print(k, made[k]) for k in BAGS}
    white = lambda shift: all(plate.buffer(-1.5).covers(affinity.translate(words, shift)) and made[k]["inner"].difference(made[k]["corner"]).covers(plate)
                              for k, (plate, _, words) in fine.items())
    clear = lambda s, shift: all(not w.intersects(affinity.translate(s["corner"], -shift, -shift)) for w in s["windows"])
    return proven([("every window and red piece lies inside the seals", all(sealed(s, 0) for s in made.values()), all(sealed(s, 2) for s in made.values())),
                   ("red pieces plus the torn corner, x 12, is the number", all(count(k, 1) for k in BAGS), all(count(k, 0) for k in BAGS)),
                   ("the pouch has two clear windows at most, the sachet one", all(few(k, 0) for k in BAGS), all(few(k, 1) for k in BAGS)),
                   ("both tear notches end in the weld, 1.5 mm or more before the salt", shut(0), shut(3)),
                   ("no window reaches the torn corner", all(clear(s, 0) for s in made.values()), all(clear(s, 9) for s in made.values())),
                   ("the small print and the blank for the date stand on their flake, and the flake between the welds", white(0), white(9)),
                   *[(f"no lettering on the drawing of the {k} touches a line", *readable(drawing(k, made[k]))) for k in BAGS]])


if __name__ == "__main__":
    if "--prove" in sys.argv:
        raise SystemExit(0 if prove() else 1)
    folder = BRAND / "tui"
    for kind in BAGS:
        build(kind, folder)
    raise SystemExit(0 if checked("pouch", "sachet") else 1)
