"""Thả dây: one tea bag of 3 g. Its string is laced over a card and is the road on it; let one bend go and the bag sinks into the water.

    python source/sachet.py            writes sachet/ and the surfaces sachet-bag and sachet-tag in brand.json
    python source/sachet.py --prove    plants one fault for each check and shows that each check stops

Two printed pieces. The envelope is one sheet folded on its left edge, back beside front. The card hangs on the rim of the glass by its slot.
"""
import math
import sys

from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

from land import (BUD, LEAF, MARGIN, OFF, PAPER, PINE, STAND_IN, Piece, hills, judged, legal, limit, proved, read, smooth, taper, told,
                  turned_over, under, words)

FOLDER, BAG, TAG = "sachet", "sachet-bag", "sachet-tag"

# ---- the card: upright, x = 0 in the middle, z = 0 at its foot ---------------------------------------------------

WIDE_TAG, TALL, ROUND_TAG = 44.0, 43.0, 4.0        # the card: width, height, corner radius; small, like a tea tag
WIDEST_TAG = 46.0                                  # the brand's own choice of how wide the card may be; no law says it
HALF = WIDE_TAG / 2
SLOT, SLOT_WIDE = 10.0, 3.2                      # the slot in the foot sits on the rim of a glass
SLITS = [(-HALF, 26), (HALF, 23), (HALF, 18.5), (-HALF, 16), (-HALF, 11.5), (8, 12)]     # laced from the top down; the last one is the pass
DEEP = 4.4                                       # how far a slit runs in from the edge
CORD = 1.0
HELD = [(x - math.copysign(DEEP, x), z) for x, z in SLITS[:-1]] + SLITS[-1:]     # a pulled string rests at the inner end of its slit
LEAD = 36.6                                      # string between the first slit and the tea bag
SPANS = [math.dist(a, b) for a, b in zip(HELD, HELD[1:])]
FREE = LEAD + SPANS[0]                           # what one bend lets go
FRONT_SPANS = ((0, 1), (2, 3), (4, 5))           # these pieces of string lie on the printed side; the others run behind
CREST = lambda x: 27.6 + 0.9 * math.sin(x / 7 + 1.2) - 0.04 * x
NEAR = lambda x: 9.4 + 1.1 * math.sin(x / 8) - 0.08 * x
TAG_MARK, TAG_MARK_TOP = 25, 3.2                 # one ink: the two greens need a mark twice as wide

# the glass and the bag in it, for the length of the string
GLASS_HIGH, WATER, BAG_IN = 90.0, 51.3, 35.75    # 300 ml glass with 150 ml in it; the bag hangs this far from the middle of the rim
PYRAMID = 60.0
GLASS_FLOOR = 5.0                                # thickness of the foot of the glass: the bag cannot hang into it
SINKS = 12.0                                     # the brand's own choice: letting go lowers the tea bag at least this far, as on the first card


def tag_outline():
    shape = box(-HALF, 0, HALF, TALL).buffer(-ROUND_TAG).buffer(ROUND_TAG, quad_segs=16)
    r = SLOT_WIDE / 2
    return shape.difference(box(-r, -1, r, SLOT - r).union(Point(0, SLOT - r).buffer(r)))


def slit_lines():
    return [*zip(SLITS[:-1], HELD), ((SLITS[-1][0] - 2.2, SLITS[-1][1] + 0.9), (SLITS[-1][0] + 2.2, SLITS[-1][1] - 0.9))]


def tag_road():
    """It lies under the string and turns before the edge, where the string goes round behind."""
    at = lambda a, b, x: (x, HELD[a][1] + (HELD[b][1] - HELD[a][1]) * (x - HELD[a][0]) / (HELD[b][0] - HELD[a][0]))
    out = HALF - 2.6                                            # how far a turn swings, inside the cut edge
    turn = lambda low, high, side: [(side * (out - (high - low) / 2 * (1 - math.sin(a))), (low + high) / 2 - (high - low) / 2 * math.cos(a))
                                    for a in (math.pi * k / 6 for k in range(1, 6))]
    end = HELD[1][0] - 1.0
    low, mid, high = (4, 5), (2, 3), (0, 1)                      # the three pieces of string on the printed side, from the foot up
    return taper(smooth([(HALF + 6, at(*low, 8)[1] + 0.3), at(*low, 8), at(*low, 0), at(*low, -8), at(*low, -end),
                         *turn(at(*low, -end)[1], at(*mid, -end)[1], -1), at(*mid, -end), at(*mid, -6), at(*mid, 6), at(*mid, end),
                         *turn(at(*mid, end)[1], at(*high, end)[1], 1), at(*high, end), at(*high, 6), at(*high, -6), at(*high, -end), (-19.2, 26.2)]), 3.8, 2.3)


def tag_picture():
    area = box(-HALF - OFF, -OFF, HALF + OFF, TALL + OFF)
    road = tag_road().intersection(under(area, lambda x: CREST(x) + 0.6))
    return [*hills(area, [(CREST, BUD, LEAF), (NEAR, PINE, LEAF)], road, gap=4.2, thick=0.9, clear=0.9), (road, PAPER)]


def string_front(cord=CORD):
    """The string that is seen on the printed side, from slit to slit."""
    return [LineString([HELD[a], HELD[b]]).buffer(cord / 2, cap_style="flat") for a, b in FRONT_SPANS]


# ---- the envelope: x = 0 on the fold, front to the right, back to the left ---------------------------------------

WIDE, HIGH, BAND = 82.0, 108.0, 6.0
SEAL = 8.0                                       # words keep out of this rim, where the maker will want to seal
BAG_MARK, BAG_MARK_TOP = 58, 12.0                # the two greens print clean from 57 mm


def blended(front, back):
    """A hill line that is `front` on the front and becomes `back` within 15 mm of the fold."""
    def line(x):
        k = min(1.0, max(0.0, -x / 15))
        k = k * k * (3 - 2 * k)
        return front(x) * (1 - k) + back(x) * k
    return line


RIDGE = blended(lambda x: 33.6 + 1.9 * math.sin(x / 13 + 3.6) + 0.01 * x, lambda x: 24.5 + 1.2 * math.sin(x / 12 + 1))
HILL = blended(lambda x: 24 + 2.6 * math.sin(x / 14 + 1) + 0.05 * x, lambda x: 19 + 1.2 * math.sin(x / 13 + 2.2))
NEAR_HILL = blended(lambda x: 11.5 + 2.4 * math.sin(x / 12 + 2.5) - 0.06 * x, lambda x: 15 + 1.0 * math.sin(x / 11 + 0.5))
DATE = (-WIDE + SEAL, 3.4, 44.0)                 # the white field for date and batch: left, foot, width


def bag_picture():
    area = box(-WIDE - OFF, -OFF, WIDE + OFF, HIGH + OFF)
    way = smooth([(8, -14), (12, -4), (30, 3), (52, 6), (65, 9), (65.5, 15.4), (52, 18.2), (34, 20), (26, 22.8), (28, 26.4), (40, 28), (52, 30.2), (56, 34), (55, 39)])
    road = taper(way, 9.6, 2.4).intersection(under(area, lambda x: RIDGE(x) + 0.1))
    field = box(DATE[0], DATE[1], DATE[0] + DATE[2], DATE[1] + DATE[2] * 13 / 50).buffer(1.2)
    return [*hills(area, [(RIDGE, BUD, LEAF), (HILL, LEAF, BUD), (NEAR_HILL, PINE, LEAF)], road, calm=field), (road, PAPER),
            (box(-WIDE - OFF, HIGH - BAND, WIDE + OFF, HIGH + OFF), PINE)]


def bag_words():
    items = []
    items.append({"panel": "front", "kind": "mark", "x": SEAL + 0.5, "y": BAG_MARK_TOP, "width": BAG_MARK})
    words(items, "front", SEAL + 0.5, HIGH - 55.6, 12.8, "display", "pine", ["Trà xanh"], label="product-name")
    words(items, "front", SEAL + 0.5, HIGH - 40.8, 12.0, "display", "pine", ["3 g"], label="net-quantity")
    words(items, "back", SEAL, 14.5, 5.0, "display", "pine", ["Thả một khúc dây,", "gói trà chìm xuống."], leading=1.2)
    for x, big, small in ((SEAL, "3 g", ["cho 150 ml", "nước"]), (SEAL + 21, "80 °C", ["nước sôi", "để nguội bớt"]), (SEAL + 45, "2 phút", ["rồi kéo", "gói trà lên"])):
        words(items, "back", x, 30.5, 6.4, "display", "pine", [big])
        words(items, "back", x, 34.6, 2.4, "label", "black", small, leading=1.35)
    legal(items, "back", SEAL, 44.2, (
        ("ingredients", ["Thành phần: 100% búp trà xanh"]), ("storage", ["Bảo quản: nơi khô mát, mở ra thì pha ngay"]),
        ("warnings", ["Cảnh báo: không dùng khi trà ẩm, mốc hoặc có mùi lạ"]), ("made-on", ["Ngày sản xuất, số lô: xem ô trắng bên dưới"]),
        ("best-before", ["Hạn sử dụng: 18 tháng kể từ ngày sản xuất"]), ("origin", ["Sản xuất tại Việt Nam"]),
        ("responsible", ["Cơ sở trà Lưng Đèo (tên giả định)", "1 đường Ví Dụ, phường Mẫu, Việt Nam"]),
        (None, ["Mẫu thử của design-os-brand, không phải hàng bán"])), step=1.4, gap=1.0)
    items.append({"panel": "back", "kind": "drawing", "x": SEAL, "y": round(HIGH - DATE[1] - DATE[2] * 13 / 50, 2), "width": DATE[2], "file": "box/date-field.svg"})
    return items


# ---- positions --------------------------------------------------------------------------------------------------

def flat(points, depth, fill, edge="#235142", layer=1, **more):
    """A plain shape in the plane of the card, `depth` mm in front of it."""
    return {"points": [[round(x, 2), -depth, round(z, 2)] for x, z in points], "fill": fill, "edge": edge, "layer": layer, **more}


def ribbon(a, b, wide=CORD):
    return list(LineString([a, b]).buffer(wide / 2, cap_style="flat").exterior.coords)[:-1]


def tag_positions():
    card = {"surface": TAG, "root": "card", "at": [-HALF, 0, TALL], "across": [1, 0, 0], "down": [0, 0, -1]}
    laced = [flat(ribbon(HELD[a], HELD[b]), 0.4, PAPER) for a, b in FRONT_SPANS]
    pyramid = lambda x, z: [flat([(x, z), (x - 30, z - 49), (x + 4, z - 52)], 0.5, "#eef3e2", LEAF), flat([(x, z), (x + 4, z - 52), (x + 28, z - 44)], 0.5, "#dfe8cf", LEAF)]
    hang = (-BAG_IN, SLOT - drop())
    return [{"name": "Dây còn quấn đủ", "turn": 0, "tilt": 0, "packs": [card], "shapes": [*laced, flat(ribbon(HELD[0], (HELD[0][0], HELD[0][1] - LEAD)), -0.4, PAPER), *pyramid(HELD[0][0], HELD[0][1] - LEAD)]},
            {"name": "Thả khúc đầu", "turn": 0, "tilt": 0, "packs": [card],
             "shapes": [*laced[1:], flat(ribbon(HELD[1], (0, SLOT)), 0.4, PAPER), flat(ribbon((0, SLOT), hang), 0.4, PAPER), *pyramid(*hang)]}]


def bag_positions():
    pack = {"surface": BAG, "root": "front", "at": [0, 0, HIGH], "across": [1, 0, 0], "down": [0, 0, -1], "folds": {"back": 180}}
    glued = [[f"{BAG}:back", f"{BAG}:front"]]
    return [{"name": "Mặt trước", "turn": 0, "tilt": 0, "packs": [pack], "glued": glued}, {"name": "Mặt sau", "turn": 180, "tilt": 0, "packs": [pack], "glued": glued}]


# ---- checks -----------------------------------------------------------------------------------------------------

def drop(free=FREE):
    """How far below the rim the top of the tea bag hangs when one bend is let go."""
    return math.sqrt((free - math.dist(HELD[1], (0, SLOT))) ** 2 - BAG_IN ** 2)


def check_tag(art, cord=CORD, free=FREE, shift=0.0, wide=None, lead=LEAD):
    """Everything the card claims, from its finished artwork. The arguments after the first are faults to plant."""
    panel = art.box.panels["card"]
    middle, foot = (panel.bounds[0] + panel.bounds[2]) / 2, panel.bounds[3]
    page = lambda shape: _moved(turned_over(shape), middle, foot)
    white = Polygon()
    for shape in art.grounds:
        white = white.union(shape.area) if shape.fill == PAPER else white.difference(shape.area)
    pieces = [_moved(page(p), 0, shift) for p in string_front(cord)]
    share = min(p.intersection(white.buffer(0.02)).area / p.area for p in pieces)          # the 0.02 is only for rounding
    ink = unary_union([s.area for shapes in art.content.values() for s in shapes])
    slits = unary_union([page(LineString(s)) for s in slit_lines()])
    apart, need = ink.distance(slits), limit("safe-from-cut", TAG)
    deep = drop(free)
    wet = PYRAMID * 0.816 - (GLASS_HIGH - WATER - deep)
    before = SLOT - HELD[0][1] + lead                      # how far below the rim the bag hangs while all the string is laced
    low = deep + PYRAMID * 0.816
    inner, wide = WIDE - SEAL, wide or panel.bounds[2] - panel.bounds[0]
    return [("the string lies on the printed road", share > 0.9999, f"{100 * share:.1f} % of it at the worst place, all of it is needed"),
            ("the mark stays clear of every slit", apart >= need, f"{apart:.2f} mm, at least {need:g}"),
            ("one bend lets the tea reach the water", 0.5 <= wet / (PYRAMID * 0.816) <= 1 and deep > 0,
             f"{free:.1f} mm of string, top of the bag {deep:.1f} mm below the rim, {wet:.0f} of {PYRAMID * 0.816:.0f} mm in the water; the tea lies in the lower half"),
            ("letting go lowers the tea bag", deep - before >= SINKS,
             f"top of the bag {before:.1f} mm below the rim before, {deep:.1f} after: {deep - before:.1f} mm lower, at least {SINKS:g} by the brand's own choice"),
            ("the tea bag stays off the floor of the glass", low <= GLASS_HIGH - GLASS_FLOOR, f"its foot {low:.1f} mm below the rim, the floor at {GLASS_HIGH - GLASS_FLOOR:g}"),
            ("the card goes into the envelope", wide <= inner, f"{wide:.1f} mm wide, {inner:g} mm between fold and seal"),
            ("the card is no wider than the brand wants", wide <= WIDEST_TAG + 0.01, f"{wide:.1f} mm wide, at most {WIDEST_TAG:g} by the brand's own choice")]


def _moved(shape, x, y):
    from shapely.affinity import translate
    return translate(shape, x, y)


def check_bag(art, rim=SEAL):
    """Words, mark and date field keep out of the rim that will be sealed. The fold needs no seal."""
    rows = []
    for name, sealed in (("front", "right"), ("back", "left")):
        left, top, right, foot = art.box.panels[name].bounds
        free = box(left + (rim if sealed == "left" else 0), top + rim, right - (rim if sealed == "right" else 0), foot)
        ink = unary_union([s.area for s in art.content[name]])
        rows.append((f"words on the {name} stay out of the seal", ink.within(free.buffer(0.02)), f"{ink.distance(free.exterior) if ink.within(free) else 0:.1f} mm to spare beside a rim of {rim:g} mm"))
    return rows


def prove():
    tag, bag = read(TAG), read(BAG)
    return proved([*check_tag(tag), *check_bag(bag)], [("the string is laced 1.6 mm lower than the road is printed", "the string lies on the printed road", check_tag(tag, shift=1.6)),
                   ("the mark is printed 18 mm lower", "the mark stays clear of every slit", check_tag(_lower_mark(tag, 18))),
                   ("the string is 12 mm shorter", "one bend lets the tea reach the water", check_tag(tag, free=FREE - 12)),
                   ("the bag already hangs 8 mm lower before the string is let go", "letting go lowers the tea bag", check_tag(tag, lead=LEAD + 8)),
                   ("the string is 4 mm longer", "the tea bag stays off the floor of the glass", check_tag(tag, free=FREE + 4)),
                   ("the card is 76 mm wide", "the card goes into the envelope", check_tag(tag, wide=76)),
                   ("the card is 48 mm wide", "the card is no wider than the brand wants", check_tag(tag, wide=48)),
                   ("the maker seals a rim of 13 mm", "words on the front stay out of the seal", check_bag(bag, 13)),
                   ("the maker seals a rim of 10 mm", "words on the back stay out of the seal", check_bag(bag, 10))])


def _lower_mark(art, by):
    import copy
    art = copy.copy(art)
    art.content = {n: [type("Shape", (), {"area": _moved(s.area, 0, by), "data": s.data, "fill": s.fill, "groups": s.groups}) for s in shapes] for n, shapes in art.content.items()}
    return art


# ---- write ------------------------------------------------------------------------------------------------------

def main():
    lay = lambda shapes: [(turned_over(shape), ink) for shape, ink in shapes]
    bag = Piece(FOLDER, BAG, "bag-", {"front": turned_over(box(0, 0, WIDE, HIGH)), "back": turned_over(box(-WIDE, 0, 0, HIGH))})
    bag.write("Túi ngoài của gói trà Thả dây 3 g, giấy ghép màng, gấp cạnh trái; giới hạn in tạm theo bìa tráng", BAG_MARK, lay(bag_picture()), bag_words(),
              label={"net_amount": 3}, positions=bag_positions(), condition=STAND_IN)
    tag = Piece(FOLDER, TAG, "tag-", {"card": turned_over(tag_outline())}, slits=[[(x, -z) for x, z in s] for s in slit_lines()])
    tag.write("Thẻ treo miệng ly của gói trà Thả dây, dây trà quấn qua năm khe", TAG_MARK, lay(tag_picture()),
              [{"panel": "card", "kind": "mark", "x": round(HALF - TAG_MARK / 2, 2), "y": TAG_MARK_TOP, "width": TAG_MARK}],
              positions=tag_positions(), form="one-ink")
    return len([*told(BAG), *told(TAG), *judged([*check_tag(read(TAG)), *check_bag(read(BAG))])])


if __name__ == "__main__":
    raise SystemExit(1 if (prove() if "--prove" in sys.argv else main()) else 0)
