"""Que mảnh: a bamboo card that breaks into eight picks. Cutting paths with the uncut spots, and the print: white under two inks.

    python source/que.py            writes que/ and the surface picks
    python source/que.py --prove    plants one fault per check and shows that each is caught
"""
import math
import sys
from itertools import combinations

from shapely import affinity
from shapely.geometry import Point, Polygon, box
from shapely.ops import polylabel, unary_union

import chip
from drawing import Page, readable
from sheet import BRAND, MARK_TALL, RED, WHITE, Items, checked, dieline, flip, letters, path_of, proven, record, save, scene, surface

K, T, W, KERF, TILT = 0.72, 2.0, 4.4, 0.5, -4       # card against the chip; thickness; shaft width; cut width; lean of the shafts
BRIDGE, OUT_ONE, FAR = 1.0, 2, 300                  # uncut spot; the pick that has left the card
S = math.tan(math.radians(TILT))
MARK_AT, MARK_WIDE, WORDS_AT, WORDS_EM = (-7.6, 48.6), 56, (-36.4, 26.9), 10.4
CARD = affinity.scale(Polygon(chip.OUT), K, K, origin=(0, 0))
INL = [(-37, 40), (-49, 2), (-41, -26), (-12, -90)]          # inner ends of the heads: a crack as well
INR = [(54, 40), (43, -13), (51, -42), (36, -95)]
LEFT = [((-90, 25.5), (-30, 22)), ((-90, -1), (-30, 4.5)), ((-90, -16.5), (-30, -24)), ((-90, -46), (-20, -40)), ((-90, -95), (10, -95))]
RIGHT = [((30, 10), (90, 4)), ((30, -14), (90, -15.5)), ((30, -35.5), (90, -43)), ((30, -63), (90, -57)), ((30, -95), (90, -95))]
SIDEL, SIDER = Polygon([(-FAR, 40), *INL, (-FAR, -90)]), Polygon([(FAR, 40), *INR, (FAR, -95)])
between = lambda up, dn: Polygon([up[0], up[1], dn[1], dn[0]])
OPEN = [SIDEL.intersection(between(LEFT[i], LEFT[i + 1])) for i in range(4)] + [SIDER.intersection(between(RIGHT[i], RIGHT[i + 1])) for i in range(4)]
HEADS = [CARD.intersection(g) for g in OPEN]                 # a head ends in the edge of the card itself; only its other sides are cut
SY = [13, -9.5, -32, -54.5, -4.1, -26.7, -49.1, -71.2]
HOLES = [[(-6, 1), (-1, -4), (5, -1), (3, 5), (-3, 5)], [(-6, -2), (2, -4), (5, 1), (-1, 5)], [(-5, -4), (3, -4), (6, 2), (-1, 4)],
         [(-4, 2), (0, -5), (6, -1), (2, 4)], [(-5, 0), (0, -5), (5, -2), (4, 4)], [(-6, -1), (1, -5), (5, 2), (-2, 4)],
         [(-5, 3), (-3, -4), (5, -3), (4, 3)], [(-6, 0), (0, -4), (5, 0), (1, 4)]]
PRINTED = unary_union([SIDEL, SIDER, Polygon([(-FAR, FAR), (-FAR, 34), LEFT[0][0], LEFT[0][1], RIGHT[0][0], RIGHT[0][1], (FAR, -10), (FAR, FAR)])]).intersection(CARD)
SHEET = chip.rounded(CARD, 2)


def at(line, y):
    for a, b in zip(line, line[1:]):
        if b[1] <= y <= a[1]:
            return a[0] + (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1])


def tip(i):
    y = SY[i] + S * (75 if i < 4 else -80)
    return min(at(INR, y) - 7, 36) if i < 4 else max(at(INL, y) + 7, -37)


TIPX = [tip(i) for i in range(8)]


def axis(i, x):
    return SY[i] + S * (x - (-40 if i < 4 else 45))


def pick(i):
    head, s = HEADS[i], 1 if i < 4 else -1
    hx, e, f = head.centroid.x, TIPX[i], lambda x: axis(i, x)
    shaft = Polygon([(hx, f(hx) - W / 2), (e - s * 13, f(e - s * 13) - W / 2), (e, f(e) - 0.6), (e, f(e) + 0.6), (e - s * 13, f(e - s * 13) + W / 2), (hx, f(hx) + W / 2)])
    g = unary_union([OPEN[i].buffer(-KERF / 2, join_style=2), shaft]).buffer(1.6).buffer(-2.4).buffer(0.8).intersection(SHEET)
    c = polylabel(head, 0.3)
    return g.difference(chip.rounded(affinity.translate(Polygon(HOLES[i]), c.x - s * 0.8, c.y), 0.8))


PICKS = [pick(i) for i in range(8)]


def spots(i):
    """where the cut is left whole: two places along each shaft, on both sides"""
    s, e = 1 if i < 4 else -1, TIPX[i]
    return [Point(x, axis(i, x) + side * W / 2).buffer(BRIDGE * 0.62) for x in (e - s * 20, e - s * 46) for side in (1, -1)]


def cuts():
    """the paths the laser or router follows, in card mm"""
    lines, edge = [SHEET.exterior], SHEET.exterior.buffer(0.02)
    for i, g in enumerate(PICKS):
        lines.append(g.exterior.difference(unary_union([edge, *spots(i)])))
        lines += list(g.interiors)
    return lines


def left_on_card(gone=(OUT_ONE,), wear=0.0):
    """what is still one with the card after some picks have left it: the slots cut, the spots still holding. wear: taken off every edge, to find thin necks"""
    slots = [g.exterior.buffer(KERF / 2 + 0.1).difference(unary_union(spots(i))) for i, g in enumerate(PICKS) if i not in gone]
    holes = [Polygon(h) for i, g in enumerate(PICKS) if i not in gone for h in g.interiors]
    out = SHEET.difference(unary_union([*slots, *holes, *(Polygon(PICKS[i].exterior).buffer(KERF * 0.7) for i in gone)])).buffer(-wear)
    return [g for g in getattr(out, "geoms", [out]) if g.area > 2]


def one_sheet(spine=True):
    """whichever picks have left, and in whichever order, the rest is one part. spine: False cuts the way round the tip of one pick, as a planted fault"""
    slit = Polygon() if spine else box(TIPX[1] - 3, axis(1, TIPX[1]) - 1, 200, axis(1, TIPX[1]) + 1)
    for many in range(1, 9):
        for gone in combinations(range(8), many):
            parts = unary_union(left_on_card(gone)).difference(slit)
            if len([g for g in getattr(parts, "geoms", [parts]) if g.area > 2]) != 1:
                return False
    return True


def neck():
    """the narrowest wood that still ties the card together when all eight picks are gone"""
    low, high = 0.0, 20.0
    while high - low > 0.05:
        middle = (low + high) / 2
        low, high = (middle, high) if len(left_on_card(range(8), middle / 2)) == 1 else (low, middle)
    return low


def printed_words():
    """the ground of the name and of the words under it"""
    tall = MARK_WIDE * MARK_TALL
    x0, y0, x1, y1 = letters("8 que tre", WORDS_EM).bounds
    return unary_union([box(MARK_AT[0] - MARK_WIDE / 2, MARK_AT[1] - tall / 2, MARK_AT[0] + MARK_WIDE / 2, MARK_AT[1] + tall / 2),
                        box(WORDS_AT[0] + x0, WORDS_AT[1] - y1, WORDS_AT[0] + x1, WORDS_AT[1] - y0)])


def build(folder):
    left, low, right, top = SHEET.bounds
    move = flip(8 - left, 8 + top)
    size, width, height, faces = dieline(folder / "picks-dieline.svg", {"card": move(SHEET)})
    under = [(move(PRINTED.intersection(SHEET)), WHITE)]
    items = Items(faces)
    p = move(Point(MARK_AT))
    items.mark("card", p.x, p.y, MARK_WIDE)
    p = move(Point(WORDS_AT))
    items.words("card", p.x, p.y, WORDS_EM, "8 que tre")
    behind = scene(folder, "picks-print.svg", under, faces, width, height)
    record(surface("picks", folder, "Tấm que tre: mực trắng lót và hai mực pha, chừa phần que (giới hạn mượn của nhãn dán; tre chưa có số)", size, MARK_WIDE, material="adhesive-label", process="digital"),
           {"scenes": [behind], "items": items.list})
    page = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width:g} {height:g}" width="{width:g}mm" height="{height:g}mm">'
    save(folder / "picks-white-plate.svg", page + f'<path d="{path_of(under[0][0])}" fill="#000000" fill-rule="evenodd"/></svg>\n')
    drawn = lambda g, colour, w: "".join(f'<path d="M{"L".join(f"{x:.2f} {y:.2f}" for x, y in part.coords)}" fill="none" stroke="{colour}" stroke-width="{w}"/>'
                                         for part in getattr(g, "geoms", [g]))
    save(folder / "picks-cut.svg", page + "".join(drawn(move(g), RED, 0.1) for g in cuts()) + "</svg>\n")
    drawing().write(folder / "picks-drawing.svg")
    centre = SHEET.centroid
    shift = lambda g: affinity.translate(g, -centre.x, -centre.y)
    served = PICKS[OUT_ONE]
    e = TIPX[OUT_ONE]
    level = lambda g: affinity.translate(affinity.rotate(g, -TILT, origin=(e, axis(OUT_ONE, e))), -e, -axis(OUT_ONE, e))
    card = shift(left_on_card()[0])
    ink = shift(PRINTED).intersection(card)
    one = lambda g: {"ring": chip.ring(g), "holes": [chip.ring(Polygon(h)) for h in g.interiors]}
    save(folder / "geometry.json", {"thick": T, "page": [8 - left + centre.x, 8 + top - centre.y], "tilt": TILT,
                                    "card": one(card), "ink": [one(g) for g in getattr(ink, "geoms", [ink]) if g.area > 1], "pick": one(level(served)),
                                    "pick_ink": [one(g) for g in getattr(served.intersection(PRINTED), "geoms", [served.intersection(PRINTED)]) if g.area > 1
                                                 for g in [level(g)]]})
    lengths = [max(math.dist(r[0], r[1]), math.dist(r[1], r[2])) for r in (list(g.minimum_rotated_rectangle.exterior.coords) for g in PICKS)]
    print("card", [round(right - left), round(top - low)], "picks", [round(v) for v in lengths])


def drawing():
    """the card with every cut, the uncut spots ringed, and its outer sizes"""
    left, low, right, top = SHEET.bounds
    page, move = Page(196, 254), flip(28 - left, 34 + top)
    for g in cuts():
        page.line(move(g), 0.25)
    for i in range(8):
        for s in spots(i):
            page.line(move(s.centroid).buffer(1.4), 0.25, RED)
    x0, y0, x1, y1 = move(SHEET).bounds
    page.across(x0, x1, y1 + 12, f"{x1 - x0:.0f}")
    page.upright(x0 - 7, y0, y1, f"{y1 - y0:.0f}", -1)
    page.say(12, 14, f"Tấm que tre, dày {T:g}. File gốc tỉ lệ 1:1, mm.")
    page.say(12, 23, f"Đường cắt rộng {KERF}. Thớ tre chạy dọc que.")
    page.say(12, y1 + 24, "Vòng đỏ: chỗ chừa không cắt, rộng 1; mỗi que bốn chỗ.", colour=RED)
    page.list(12, y1 + 32, [f"Rút que nào trước cũng được: gỗ giữa các que là một dải liền,", f"chỗ hẹp nhất {neck():.1f}. Xưởng cắt thử lực bẻ và độ rộng tia cắt."])
    return page


def prove():
    apart = lambda gap: min(a.distance(b) for i, a in enumerate(PICKS) for b in PICKS[:i]) >= gap
    held = lambda grow: all(sum(s.intersects(affinity.scale(g, grow, grow).exterior) for s in spots(i)) == 4 for i, g in enumerate(PICKS))
    free = lambda up: not any(printed_words().distance(affinity.translate(g, 0, up)) < 1.5 for g in PICKS)
    bare = lambda reach: all(not PRINTED.contains(Point(TIPX[i] - (1 if i < 4 else -1) * d, axis(i, TIPX[i] - (1 if i < 4 else -1) * d)))
                             for i in range(8) for d in range(1, reach))
    return proven([("neighbouring picks leave at least the cut width between them", apart(KERF - 0.01), apart(4)),
                   ("each pick is held by four uncut spots on its outline", held(1.0), held(1.2)),
                   ("the name and the words are clear of every cut", free(0), free(12)),
                   ("whichever picks have left, the rest stays one sheet", one_sheet(), one_sheet(False)),
                   ("the wood that ties the card together is 3.5 mm or wider everywhere", neck() >= 3.5, len(left_on_card(range(8), 2.5)) == 1),
                   ("no lettering on the drawing touches a line", *readable(drawing())),
                   ("no white ink on the last 30 mm of any shaft, which touches fruit", bare(31), bare(90))])


if __name__ == "__main__":
    if "--prove" in sys.argv:
        raise SystemExit(0 if prove() else 1)
    folder = BRAND / "que"
    build(folder)
    raise SystemExit(0 if checked("picks") else 1)
