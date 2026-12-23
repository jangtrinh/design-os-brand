"""Đi tiếp: the refill bag of 50 g. The top rolls down as the tea goes, and at every turn the road on the front runs on over the roll.

    python source/refill.py            writes refill/ and the surface refill-bag in brand.json
    python source/refill.py --prove    plants one fault for each check and shows that each check stops

The bag is one flat sheet: glue, left side, front, right side, back. x = 0 is the left edge of the front and z = 0 the foot of the bag.
What the roll shows is the back of the bag turned upside down, so the back carries six strips, each printed upside down between two folds.
"""
import copy
import math
import sys

from shapely import affinity
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

from land import (BUD, LEAF, OFF, PAPER, PINE, STAND_IN, Piece, bend, corner_angles, hills, judged, legal, limit, proved, read, seen_along, smooth, taper, told,
                  turned_over, under, widest, words)

FOLDER, IDENT = "refill", "refill-bag"
WIDE, DEEP, OPEN, SEALED = 74, 38, 176, 188         # front, side, height after tearing, height as sold
TURN, TURNS, LOW = 16, 6, 80                        # one turn of the roll, how many there are, the lowest fold
UNDER, GLUE = 29, 12                                # paper for the foot and for the long seam; the maker sets both
ROUND = 2 * (WIDE + DEEP)                           # once round the bag
BACK = WIDE + DEEP                                  # where the back begins on the sheet
OVER = 1.0                                          # the back runs this far round the corner, so a fold that is a little off shows no wrong colour
FULL = 300000 / (WIDE * DEEP)                       # 50 g is taken as 300 ml: this high in the bag
STRAIGHT = 1.2                                      # the road stands upright this far above and below a fold, so a roll that sits a little high still joins
MARK, TAB, TAB_HIGH = 38, 11.0, 8.0                 # one ink; the two ends of the bendable strip
fold = lambda n: OPEN - TURN * n                    # height of the n-th fold

ROAD_AT = {-40: 57, 0: 57, 22: 63.8, 46: 63.2, 64: 57, 80: 17, 96: 56, 112: 19, 128: 54, 144: 21, 160: 51}
ROAD_WIDE = {-40: 11.0, 0: 11.0, 22: 9.2, 46: 7.8, 64: 6.8, 80: 6.0, 96: 5.3, 112: 4.7, 128: 4.2, 144: 3.7, 160: 3.3}


def lower(top, foot):
    """A hill line that comes down to the height `foot` on the two sides, before it reaches the back."""
    def line(x):
        k = min(1.0, max(0.0, -x, x - WIDE) / (DEEP - OVER - 1))
        k = k * k * (3 - 2 * k)
        return top(x) * (1 - k) + foot * k
    return line


FOOT = lower(lambda x: 27 + 2.6 * math.sin(x / 13 + 2.6), 4)
HILL = lambda x: 74 + 3.4 * math.sin(x / 17 + 0.6)
FAR = lambda x: 98 + 3.0 * math.sin(x / 13 + 2.2)
HIGH = lambda x: 127 + 3.2 * math.sin(x / 16 + 4.4)
# The white field of the words comes round the left side from the back, and ends in corners. A round end beside the thin road would read as a head
# with a tail.
FIELD = Polygon(smooth([(-46, 4), (-36, 4), (-24, 5.8), (-12, 8.6), (-3, 9.8), (12, 10.6), (28, 11.8), (42, 14), (52, 17)])
                + smooth([(52, 17), (52.6, 27), (52.2, 38), (50.8, 50), (48.6, 61)])
                + smooth([(48.6, 61), (38, 63.6), (24, 65.4), (8, 65.6), (-4, 67), (-15, 70.5), (-26, 76), (-36, 80.5), (-46, 83)])).buffer(0)


# ---- the picture ------------------------------------------------------------------------------------------------

def pass_road(n):
    """What the road does on the roll after n turns, measured from the lower edge of the roll: over the ridge and away. n = 0 is the top of the front."""
    start = fold(n) - TURN if n else fold(1)
    x, wide = ROAD_AT[start], ROAD_WIDE[start]
    over = x + (15 if x < WIDE / 2 else -15)
    ridge = lambda u: 8.9 - 2.4 * math.exp(-((u - over) / 8) ** 2) + 0.8 * math.sin(u / 8 + n)
    return taper(bend((x, -0.01), (x, 5.5), (over, 2.6), (over, 7)), wide, 1.7), ridge


def strip(n):
    """The picture on the roll after n turns, upright: white sky, one ridge, the road over it."""
    road, ridge = pass_road(n)
    start = fold(n) - TURN
    ground, ink = next((g, i) for top, g, i in ((HILL, LEAF, BUD), (FAR, BUD, LEAF), (HIGH, LEAF, BUD), (lambda x: 999, BUD, LEAF)) if start < top(ROAD_AT[start]))
    area = box(-OFF, 0, WIDE + OVER, TURN)
    road = road.intersection(under(area, ridge))
    return [(area, PAPER), *hills(area, [(ridge, ground, ink)], road, gap=3.2, thick=0.85), (road, PAPER)]


def upside_down(shape, n):
    """From the roll after n turns to its place on the sheet: half a turn about a point, not a mirror image."""
    return affinity.translate(affinity.scale(shape, -1, -1, origin=(0, 0)), BACK + WIDE, fold(n) + TURN)


def front_road():
    heights = sorted(ROAD_AT)
    pieces = []
    for a, b in zip(heights, heights[1:]):
        c, d = a + STRAIGHT, b - STRAIGHT
        h = (d - c) * 0.62
        pieces.append(taper([(ROAD_AT[a], a), *bend((ROAD_AT[a], c), (ROAD_AT[a], c + h), (ROAD_AT[b], d - h), (ROAD_AT[b], d)), (ROAD_AT[b], b)], ROAD_WIDE[a], ROAD_WIDE[b]))
    road, ridge = pass_road(0)
    top = lambda x: fold(1) + ridge(x)
    area = box(-DEEP, -UNDER - OFF, BACK, OPEN)
    return unary_union([*pieces, affinity.translate(road, 0, fold(1))]).intersection(under(area, top)), top


def picture():
    road, top = front_road()
    around = box(-DEEP + OVER, -UNDER - OFF, BACK - OVER, OPEN)
    land = hills(around, [(top, BUD, LEAF), (HIGH, LEAF, BUD), (FAR, BUD, LEAF), (HILL, LEAF, BUD), (FOOT, PINE, LEAF)], road, gap=3.8,
                 calm=FIELD.buffer(1.3), floor=-UNDER)
    behind = box(BACK - OVER, -UNDER - OFF, BACK + WIDE + OFF, OPEN)
    back = [(behind, PAPER), (behind.intersection(box(0, -99, 999, 4)), PINE)]
    back += [(upside_down(shape, n), ink) for n in range(1, TURNS + 1) for shape, ink in strip(n)]
    again = [(affinity.translate(shape, -ROUND, 0).intersection(box(-DEEP - GLUE - OFF, -99, -DEEP + OVER, 999)), ink) for shape, ink in back]
    lid = box(-DEEP - GLUE - OFF, OPEN, BACK + WIDE + OFF, SEALED + OFF)
    return [s for s in [*land, (FIELD.intersection(box(-DEEP + OVER, 0, WIDE, 99)), PAPER), (road, PAPER), *back, *again, (lid, PINE)] if not s[0].is_empty]


def lettering():
    items = [{"panel": "front-0", "kind": "mark", "x": 6, "y": round(LOW - 57.6, 2), "width": MARK}]
    words(items, "front-0", 6, LOW - 31.4, 10.8, "display", "pine", ["Trà xanh"], label="product-name")
    words(items, "front-0", 6, LOW - 18.6, 10.2, "display", "pine", ["50 g"], label="net-quantity")
    words(items, "back-0", 6, 9.4, 4.4, "display", "pine", ["Cuộn miệng túi xuống,", "gập hai đầu giữ lại."], leading=1.2)
    for x, big, small in ((6, "3 g", ["cho 150 ml", "nước"]), (26, "80 °C", ["nước sôi", "để nguội bớt"]), (48, "2 phút", ["ủ, rồi", "rót cạn"])):
        words(items, "back-0", x, 24.4, 6.0, "display", "pine", [big])
        words(items, "back-0", x, 28.4, 2.4, "label", "black", small, leading=1.35)
    legal(items, "back-0", 6, 38.4, (
        ("ingredients", ["Thành phần: 100% búp trà xanh"]), ("storage", ["Bảo quản: nơi khô mát, cuộn kín sau khi mở"]),
        ("warnings", ["Cảnh báo: không dùng khi trà ẩm, mốc hoặc có mùi lạ"]), ("made-on", ["Ngày sản xuất, số lô: xem ở đáy túi"]),
        ("best-before", ["Hạn sử dụng: 18 tháng kể từ ngày sản xuất"]), ("origin", ["Sản xuất tại Việt Nam"]),
        ("responsible", ["Cơ sở trà Lưng Đèo (tên giả định)", "1 đường Ví Dụ, phường Mẫu, Việt Nam"]),
        (None, ["Mẫu thử của design-os-brand, không phải hàng bán"])), step=1.35, gap=0.9)
    items.append({"panel": "back-foot", "kind": "drawing", "x": 15, "y": 8.8, "width": 44, "file": "box/date-field.svg"})
    return items


# ---- the sheet and its positions ----------------------------------------------------------------------------------

COLUMNS = {"glue": (-DEEP - GLUE, -DEEP), "left-b": (-DEEP, -DEEP / 2), "left-a": (-DEEP / 2, 0), "front": (0, WIDE),
           "right-a": (WIDE, WIDE + DEEP / 2), "right-b": (WIDE + DEEP / 2, BACK), "back": (BACK, BACK + WIDE)}
ROWS = {"foot": (-UNDER, 0), "0": (0, LOW), **{str(z): (z, z + TURN) for z in range(LOW, OPEN, TURN)}, "top": (OPEN, SEALED)}
PANELS = {f"{c}-{r}": box(a, low, b, high) for r, (low, high) in ROWS.items() for c, (a, b) in COLUMNS.items()}


def angles(n):
    """The angle of every panel after n turns, in the order in which the tool walks from the front. The sides are always folded in."""
    names, folds, seen, waiting = list(PANELS), {}, {"front-0"}, ["front-0"]
    while waiting:
        here = waiting.pop(0)
        for other in names:
            edge = PANELS[here].intersection(PANELS[other])
            if other in seen or edge.length < 1:
                continue
            flat = edge.bounds[3] - edge.bounds[1] < 1e-6
            if not flat or fold(n) - 1e-6 <= edge.bounds[1] < OPEN and n:
                folds[other] = 180
            seen.add(other)
            waiting.append(other)
    return folds


def bar(left, right, low, high, off):
    return {"points": [[left, -off, low], [right, -off, low], [right, -off, high], [left, -off, high]], "fill": PINE, "edge": "#173a2c", "layer": 5}


def position(name, n, behind=False):
    """The bag with n turns, from the finished artwork: the front below the roll, and the strip of the back that the last fold brings to the front."""
    high = fold(n) - TURN if n else SEALED
    column = "back" if behind else "front"
    shown = {f"{column}-{r}" for r, (low, top) in ROWS.items() if r != "foot" and top <= (fold(n) if behind and n else high)}
    if n and not behind:
        shown.add(f"back-{fold(n)}")
    pack = {"surface": IDENT, "root": "front-0", "at": [0, 0, LOW], "across": [1, 0, 0], "down": [0, 0, -1], "folds": angles(n), "hide": [p for p in PANELS if p not in shown]}
    low = (fold(n) - TURN if n else fold(1)) + (TURN - TAB_HIGH) / 2
    ends = [] if behind else [bar(0, TAB, low, low + TAB_HIGH, 1), bar(WIDE - TAB, WIDE, low, low + TAB_HIGH, 1)] if n else [bar(-TAB, WIDE + TAB, low, low + TAB_HIGH, 1)]
    return {"name": name, "turn": 180 if behind else 0, "tilt": 0, "packs": [pack], "shapes": ends}


def positions():
    return [position("Chưa mở", 0), position("Cuộn một vòng", 1), position("Cuộn ba vòng", 3), position("Cuộn năm vòng", 5), position("Mặt sau, chưa mở", 0, True)]


def most_tea(n):
    """With n turns the roll must come down to the middle of the bag. Grams that still fit, when 50 g is 300 ml."""
    return min(50, math.floor((fold(n) - 2 - DEEP / 2 - 1.5) / FULL * 50))


# ---- checks, read from the finished artwork ------------------------------------------------------------------------

def white_at(art, z, left, right):
    """The widest white stretch of the finished sheet at one height, between two places. In sheet millimetres."""
    x0, y0 = art.box.panels["front-0"].bounds[0], art.box.panels["front-0"].bounds[3]
    p, q = widest(seen_along(art.grounds, LineString([(x0 + left, y0 - z), (x0 + right, y0 - z)])))
    return left + p, left + q


def gaps(art, slip=0.0, aside=0.0, mirrored=False):
    """After each turn, how far the road on the roll stands from the road under it. `slip` is a roll that sits so much too high."""
    out = []
    for n in range(1, TURNS + 1):
        low = fold(n) - TURN
        a, b = white_at(art, low + slip - 0.06, 50 if low < 68 else 1, WIDE - 1)          # beside the lowest roll the white field shows too; the road is right of it
        p, q = white_at(art, low + 2 * TURN - 0.06, BACK + 1, BACK + WIDE - 1)
        p, q = (p - BACK, q - BACK) if mirrored else (BACK + WIDE - q, BACK + WIDE - p)
        out.append(max(abs(a - p - aside), abs(b - q - aside)))
    return out


def check(art, long=TAB, **fault):
    rows, fine = [], limit("smallest-gap", IDENT)                # a step narrower than the finest gap that prints is not seen as a step
    out = gaps(art, **fault)
    rows.append(("the road goes on over every turn", max(out) <= fine, f"largest step {max(out):.2f} mm in {len(out)} turns, {fine:g} at most"))
    out = [g for slip in (-1, 1) for g in gaps(art, slip=slip + fault.get("slip", 0))]
    rows.append(("a roll that sits 1 mm high or low still joins", max(out) <= fine, f"largest step {max(out):.2f} mm, {fine:g} at most"))
    ends = [box(0, 4, long, 12), box(WIDE - long, 4, WIDE, 12)]
    apart = min(strip(n)[-1][0].distance(e) for n in range(1, TURNS + 1) for e in ends)
    rows.append(("the folded ends do not cover the road", apart >= fine, f"{apart:.1f} mm between them, {fine:g} at least"))
    turns = [round(a) for a, (x, y) in field_corners(art) if a > 60]
    rows.append(("the white field ends in corners", len(turns) >= 2, f"{turns} degrees on its right side, two above 60 at least"))
    return rows


def field_corners(art):
    left, _, _, foot = art.box.panels["front-0"].bounds
    shape = next(s.area for s in reversed(art.grounds) if s.fill == PAPER and s.area.contains(Point(left + 30, foot - 50)))
    part = next(p for p in getattr(shape, "geoms", [shape]) if p.contains(Point(left + 30, foot - 50))).simplify(0.05)
    return [(a, (x - left, foot - y)) for a, (x, y) in corner_angles(list(part.exterior.coords[:-1])) if 44 < x - left < 70]


def prove():
    art = read(IDENT)
    blunt = copy.copy(art)
    blunt.grounds = [type("Shape", (), {"area": s.area.buffer(-9).buffer(9), "fill": s.fill}) if s.fill == PAPER and s.area.contains(Point(*_spot(art))) else s for s in art.grounds]
    return proved(check(art), [("the back is printed 2 mm to the side", "the road goes on over every turn", check(art, aside=2)),
                   ("the strips are printed as mirror images", "the road goes on over every turn", check(art, mirrored=True)),
                   ("the roll sits 5 mm too high", "a roll that sits 1 mm high or low still joins", check(art, slip=5)),
                   ("the folded ends are 16 mm long", "the folded ends do not cover the road", check(art, long=16)),
                   ("the white field has round ends", "the white field ends in corners", check(blunt))])


def _spot(art):
    left, _, _, foot = art.box.panels["front-0"].bounds
    return left + 30, foot - 50


def main():
    piece = Piece(FOLDER, IDENT, "", {n: turned_over(p) for n, p in PANELS.items()}, torn=[-OPEN])
    piece.write("Túi trà Đi tiếp 50 g, giấy ghép màng, đáy phẳng, tờ phẳng chưa gấp; giới hạn in tạm theo bìa tráng", MARK,
                [(turned_over(shape), ink) for shape, ink in picture()], lettering(), label={"net_amount": 50}, positions=positions(), condition=STAND_IN, form="one-ink")
    print("turns, height, most tea in g:", [(n, fold(n), most_tea(n)) for n in range(1, TURNS + 1)])
    return len([*told(IDENT), *judged(check(read(IDENT)))])


if __name__ == "__main__":
    raise SystemExit(1 if (prove() if "--prove" in sys.argv else main()) else 0)
