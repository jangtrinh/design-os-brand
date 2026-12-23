"""Que mảnh: a bamboo card that breaks into eight picks. Cutting paths with the uncut spots, and the white print.

    python source/que.py            writes que/ and the surface picks
    python source/que.py --prove    plants one fault per check and shows that each is caught
"""
import math
import sys

from shapely import affinity
from shapely.geometry import Point, Polygon, box
from shapely.ops import polylabel, unary_union

import slab
from bemanh import flip, text
from sheet import BRAND, INK, MARK_TALL, RED, WHITE, Items, checked, dieline, path_of, proven, record, rings_of, save, scene, surface

K, T, W, KERF, TILT = 0.72, 2.0, 4.4, 0.5, -4       # card against the slab; thickness; shaft width; cut width; lean of the shafts
BRIDGE, OUT_ONE, FAR = 1.0, 2, 300                  # uncut spot; the pick that has left the card
S = math.tan(math.radians(TILT))
MARK_AT, MARK_WIDE, WORDS_AT, WORDS_EM = (-17.0, 47.4), 60, (-47, 26.7), 10.4
CARD = affinity.scale(Polygon(slab.OUT), K, K, origin=(0, 0))
INL = [(-37, 40), (-49, 2), (-41, -26), (-12, -90)]          # inner ends of the heads: a crack as well
INR = [(54, 40), (43, -13), (51, -42), (36, -95)]
LEFT = [((-90, 25.5), (-30, 22)), ((-90, -1), (-30, 4.5)), ((-90, -16.5), (-30, -24)), ((-90, -46), (-20, -40)), ((-90, -65), (10, -70))]
RIGHT = [((30, 10), (90, 4)), ((30, -14), (90, -15.5)), ((30, -35.5), (90, -43)), ((30, -63), (90, -57)), ((30, -79), (90, -80))]
SIDEL, SIDER = Polygon([(-FAR, 40), *INL, (-FAR, -90)]), Polygon([(FAR, 40), *INR, (FAR, -95)])
between = lambda up, dn: Polygon([up[0], up[1], dn[1], dn[0]])
HEADS = [CARD.intersection(SIDEL).intersection(between(LEFT[i], LEFT[i + 1])) for i in range(4)]
HEADS += [CARD.intersection(SIDER).intersection(between(RIGHT[i], RIGHT[i + 1])) for i in range(4)]
SY = [13, -9.5, -32, -54.5, -4.1, -26.7, -49.1, -71.2]
HOLES = [[(-6, 1), (-1, -4), (5, -1), (3, 5), (-3, 5)], [(-6, -2), (2, -4), (5, 1), (-1, 5)], [(-5, -4), (3, -4), (6, 2), (-1, 4)],
         [(-4, 2), (0, -5), (6, -1), (2, 4)], [(-5, 0), (0, -5), (5, -2), (4, 4)], [(-6, -1), (1, -5), (5, 2), (-2, 4)],
         [(-5, 3), (-3, -4), (5, -3), (4, 3)], [(-6, 0), (0, -4), (5, 0), (1, 4)]]
PRINTED = unary_union([SIDEL, SIDER, Polygon([(-FAR, FAR), (-FAR, 34), LEFT[0][0], LEFT[0][1], RIGHT[0][0], RIGHT[0][1], (FAR, -10), (FAR, FAR)])]).intersection(CARD)
SHEET = slab.rounded(CARD, 2)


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
    g = unary_union([head.buffer(-KERF / 2, join_style=2), shaft]).buffer(1.6).buffer(-2.4).buffer(0.8)
    c = polylabel(head, 0.3)
    return g.difference(slab.rounded(affinity.translate(Polygon(HOLES[i]), c.x - s * 0.8, c.y), 0.8))


PICKS = [pick(i) for i in range(8)]


def spots(i):
    """where the cut is left whole: two places along each shaft, on both sides"""
    s, e = 1 if i < 4 else -1, TIPX[i]
    return [Point(x, axis(i, x) + side * W / 2).buffer(BRIDGE * 0.62) for x in (e - s * 20, e - s * 46) for side in (1, -1)]


def cuts():
    """the paths the laser or router follows, in card mm"""
    lines = [SHEET.exterior]
    for i, g in enumerate(PICKS):
        lines.append(g.exterior.difference(unary_union(spots(i))))
        lines += list(g.interiors)
    return lines


def left_on_card():
    """the card as it lies after the one pick has left it: the slots cut, the spots still holding"""
    slots = [g.exterior.buffer(KERF / 2 + 0.1).difference(unary_union(spots(i))) for i, g in enumerate(PICKS) if i != OUT_ONE]
    holes = [Polygon(h) for i, g in enumerate(PICKS) if i != OUT_ONE for h in g.interiors]
    gone = Polygon(PICKS[OUT_ONE].exterior).buffer(KERF * 0.7)
    out = SHEET.difference(unary_union([*slots, *holes, gone]))
    return max(getattr(out, "geoms", [out]), key=lambda g: g.area)


def mark_box():
    tall = MARK_WIDE * MARK_TALL
    return box(MARK_AT[0] - MARK_WIDE / 2, MARK_AT[1] - tall / 2, MARK_AT[0] + MARK_WIDE / 2, MARK_AT[1] + tall / 2)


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
    record(surface("picks", folder, "Tấm que tre: in trắng, chừa phần que (giới hạn mượn của nhãn dán; tre chưa có số)", size, MARK_WIDE, material="adhesive-label", process="digital"),
           {"scenes": [behind], "items": items.list})
    page = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width:g} {height:g}" width="{width:g}mm" height="{height:g}mm">'
    save(folder / "picks-white-plate.svg", page + f'<path d="{path_of(under[0][0])}" fill="#000000" fill-rule="evenodd"/></svg>\n')
    drawn = lambda g, colour, w: "".join(f'<path d="M{"L".join(f"{x:.2f} {y:.2f}" for x, y in part.coords)}" fill="none" stroke="{colour}" stroke-width="{w}"/>'
                                         for part in getattr(g, "geoms", [g]))
    save(folder / "picks-cut.svg", page + "".join(drawn(move(g), RED, 0.1) for g in cuts()) + "</svg>\n")
    marks = "".join(f'<circle cx="{c.x:.2f}" cy="{c.y:.2f}" r="1.4" fill="none" stroke="{RED}" stroke-width="0.25"/>'
                    for i in range(8) for c in (move(s.centroid) for s in spots(i)))
    notes = [text(8, height + 6, f"Thẻ tre {right - left:.0f} × {top - low:.0f} × {T:g} mm, tỉ lệ 1:1. Đường cắt rộng {str(KERF).replace('.', ',')} mm.", 3.4),
             text(8, height + 11, "Vòng đỏ: điểm chừa không cắt, 1 mm, bốn điểm mỗi que.", 3.4),
             text(8, height + 16, "Thớ tre dọc theo que. Xưởng cắt xác nhận độ rộng tia cắt và lực bẻ.", 3.4)]
    save(folder / "picks-drawing.svg", f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width:g} {height + 20:g}" width="{width:g}mm" height="{height + 20:g}mm">'
         f'<path d="M0 0H{width:g}V{height + 20:g}H0Z" fill="#ffffff"/>' + "".join(drawn(move(g), INK, 0.25) for g in cuts()) + marks + "".join(notes) + "</svg>\n")
    centre = SHEET.centroid
    shift = lambda g: affinity.translate(g, -centre.x, -centre.y)
    served = PICKS[OUT_ONE]
    e = TIPX[OUT_ONE]
    level = lambda g: affinity.translate(affinity.rotate(g, -TILT, origin=(e, axis(OUT_ONE, e))), -e, -axis(OUT_ONE, e))
    card = shift(left_on_card())
    ink = shift(PRINTED).intersection(card)
    one = lambda g: {"ring": slab.ring(g), "holes": [slab.ring(Polygon(h)) for h in g.interiors]}
    save(folder / "geometry.json", {"thick": T, "page": [8 - left + centre.x, 8 + top - centre.y], "tilt": TILT,
                                    "card": one(card), "ink": [one(g) for g in getattr(ink, "geoms", [ink]) if g.area > 1], "pick": one(level(served)),
                                    "pick_ink": [one(g) for g in getattr(served.intersection(PRINTED), "geoms", [served.intersection(PRINTED)]) if g.area > 1
                                                 for g in [level(g)]]})
    lengths = [max(math.dist(r[0], r[1]), math.dist(r[1], r[2])) for r in (list(g.minimum_rotated_rectangle.exterior.coords) for g in PICKS)]
    print("card", [round(right - left), round(top - low)], "picks", [round(v) for v in lengths])


def prove():
    apart = lambda gap: min(a.distance(b) for i, a in enumerate(PICKS) for b in PICKS[:i]) >= gap
    held = lambda grow: all(sum(s.intersects(affinity.scale(g, grow, grow).exterior) for s in spots(i)) == 4 for i, g in enumerate(PICKS))
    free = lambda up: not any(mark_box().intersects(affinity.translate(g, 0, up)) for g in PICKS)
    bare = lambda reach: all(not PRINTED.contains(Point(TIPX[i] - (1 if i < 4 else -1) * d, axis(i, TIPX[i] - (1 if i < 4 else -1) * d)))
                             for i in range(8) for d in range(1, reach))
    return proven([("neighbouring picks leave at least the cut width between them", apart(KERF - 0.01), apart(4)),
                   ("each pick is held by four uncut spots on its outline", held(1.0), held(1.2)),
                   ("the mark is clear of every cut", free(0), free(30)),
                   ("no white ink on the last 30 mm of any shaft, which touches fruit", bare(31), bare(90))])


if __name__ == "__main__":
    if "--prove" in sys.argv:
        raise SystemExit(0 if prove() else 1)
    folder = BRAND / "que"
    build(folder)
    checked("picks")
