"""Nửa đường: one piece, four glued flaps, two lids and a tongue, drawn from halfway.py."""
from dataclasses import replace

from shapely.geometry import LineString, Polygon

import halfway as h
from assembly_blank import flat
from assembly_page import PINE, LEAF, CUT, PRINT, WHITE, TEA, number
from assembly_sheet import Sheet
from assembly_view import Part, folded
from design_os_brand import fold

LOW_HALF = h.LOW + h.TONGUE
HIGH_HALF = h.HIGH


def tea(box_side):
    """A pouch of tea, as a plain block where the movement checks of halfway.py put its weight."""
    cx, cz = (2 * h.W / 3, h.H / 3 - 8) if box_side == "low" else (-2 * h.H / 3, h.W / 3 - 8)
    x0, x1, y0, y1, z0, z1 = cx - 12, cx + 12, h.D / 2 - 17, h.D / 2 + 17, cz - 10, cz + 10
    faces = [((x0, y0, z1), (1, 0, 0), (0, 1, 0), x1 - x0, y1 - y0), ((x0, y0, z0), (1, 0, 0), (0, 0, 1), x1 - x0, z1 - z0),
             ((x0, y1, z0), (1, 0, 0), (0, 0, 1), x1 - x0, z1 - z0), ((x0, y0, z0), (0, 1, 0), (0, 0, 1), y1 - y0, z1 - z0),
             ((x1, y0, z0), (0, 1, 0), (0, 0, 1), y1 - y0, z1 - z0)]
    out = []
    for n, (zero, across, down, wide, high) in enumerate(faces):
        area = Polygon([(0, 0), (wide, 0), (wide, high), (0, high)])
        out.append(Part("pouch", fold.Placed("pouch", f"{box_side}-{n}", area, zero, across, down), LineString(), (TEA, PINE)))
    return out


def arc(box, keep, name, angles, pose_of, point=None):
    """The way of one panel's far end while its fold turns, as points in space."""
    out = []
    for angle in angles:
        spot = fold.fold(box, pose_of(angle))[name]
        x0, y0, x1, y1 = spot.area.bounds
        out.append(spot.at(*(point(x0, y0, x1, y1) if point else spot.area.centroid.coords[0])))
    return out


def measure():
    """Every play number of this sheet, measured again on the dieline that halfway.py draws."""
    box = h.boxed(*h.blank())[0]
    play = {claim: value for claim, value, *_ in h.movement(box)}
    placed = fold.fold(box, h.stood(0))
    tuck = placed["low-lid-front"]
    play["lid beside its tuck"] = min(tuck.at(*p)[1] for p in tuck.area.exterior.coords) - h.BOARD
    ring = list(box.panels["high-back"].interiors[0].coords)
    play["slit length"] = max(LineString(edge).length for edge in zip(ring, ring[1:]))
    a, b = max(zip(ring, ring[1:]), key=lambda e: LineString(e).length)
    long = LineString([a, b]).length
    across = [((x - a[0]) * (b[0] - a[0]) + (y - a[1]) * (b[1] - a[1])) / long for x, y in box.panels["tongue-tip"].exterior.coords]
    play["tongue width at the shoulder"] = max(across) - min(across)
    return play


def onto(box, pose, flap, away):
    """The way of the hand that presses a flap: from `away` towards the middle of the flap."""
    spot = fold.fold(box, pose)[flap]
    u, v, w = spot.at(*spot.area.centroid.coords[0])
    return [(u + away[0], v + away[1], w + away[2]), (u, v - 3, w)]


NAMES = (("đáy", "base", (0, 0)), ("hông", "right", (0, 0)), ("hông", "left", (0, 0)), ("nóc", "top", (0, 0)), ("vách thấp", "low-back", (0, 0)),
         ("vách cao", "high-front", (0, 0)), ("tai dán", "glue-low-front", (-20, 0)), ("nắp thấp", "low-lid", (0, 0)), ("nắp cao", "high-lid", (0, 0)),
         ("tai nắp", "low-lid-front", (0, 0)), ("lưỡi", "tongue-tip", (24, 6)), ("khe", "hole:high-back", (34, 12)))
EAR = "#86bf6c"                                 # the lid's side ears, told apart on their two drawings
VOCAB = ("đáy", "hông", "nóc", "vách thấp", "vách cao", "tai dán", "nắp thấp", "nắp cao", "tai nắp", "lưỡi", "khe", "gói")
VIEW = (-55, 32)                                  # one camera while the box lies open, so that nothing seems to turn over


def build(name, sheet_size):
    box = h.boxed(*h.blank())[0]
    play = measure()
    final = {f"box:{n}": spot for n, spot in fold.fold(box, h.stood(0)).items()}
    sheet = Sheet(name, f"{number(h.W)} × {number(h.D)} × {number(h.H)} mm", final)
    sheet.vocab = VOCAB
    page = sheet.page
    glued = [(f"box:{a}", f"box:{b}") for a, b in h.GLUED]
    low_glue = [j for j in glued if "low" in j[0]]
    high_glue = [j for j in glued if "high" in j[0]]
    flat_folds = {n: 0 for n in h.SHUT}

    # page 1: the material, the flat blank and the first three steps, the box in one piece throughout
    sheet.text(8, 29, f"Bìa {h.GRAMS} g/m², dày {number(h.BOARD)} mm · tờ dao {sheet_size} mm · cắt theo file dao tỉ lệ 1:1 · đơn vị mm · hình không theo tỉ lệ", 384)
    sheet.key(8, 41, ((PRINT, "mặt in"), (WHITE, "mặt trắng"), (TEA, "gói trà")))
    sheet.named.add("gói")
    flat(sheet, box, (36, 45, 364, 138), NAMES)
    cells = ((8, 150, 130, 306), (138, 150, 262, 306), (270, 150, 392, 306))
    pose = lambda folds: {**h.stood(90), "folds": folds}

    low_up = {**flat_folds, "right": 90, "low-front": 55, "low-back": 55, "glue-low-front": 90, "glue-low-back": 90}
    room = sheet.step(1, "Dựng vách thấp, ép tai dán vào đáy", cells[0], low_glue)
    sheet.draw(1, room, folded(box, pose(low_up), "box"), *VIEW, arrows=[onto(box, pose(low_up), "glue-low-front", (20, -48, 46))])

    low_done = {**low_up, "low-front": 90, "low-back": 90}
    high_up = {**low_done, "top": 90, "high-front": 55, "high-back": 55, "glue-high-front": 90, "glue-high-back": 90}
    room = sheet.step(2, "Dựng vách cao, ép tai dán vào nóc", cells[1], high_glue)
    sheet.draw(2, room, folded(box, pose(high_up), "box"), *VIEW, arrows=[onto(box, pose(high_up), "glue-high-front", (10, -52, 42))])

    opened = {**h.stood(90)["folds"], "low-lid": 0, "high-lid": 0, "tongue": 0, "tongue-tip": 0}
    room = sheet.step(3, "Đặt mỗi nửa một gói trà", cells[2], note="25 g trà (chiếm 150 ml)")
    sheet.draw(3, room, folded(box, pose(opened), "box") + tea("low") + tea("high"), VIEW[0], 46,
               arrows=[[(2 * h.W / 3, h.D / 2, 70), (2 * h.W / 3, h.D / 2, 30)], [(-2 * h.H / 3, h.D / 2, 70), (-2 * h.H / 3, h.D / 2, 30)]])

    # page 2: the lids, their ears going down inside the walls, and the tongue
    sheet.turn(1)
    page = sheet.page
    cells = ((8, 29, 130, 174), (138, 29, 262, 174), (270, 29, 392, 174))
    for n, side, words in ((4, "low", "Gập nắp thấp, tai nắp vào vách thấp"), (5, "high", "Gập nắp cao, tai nắp vào vách cao")):
        room = sheet.step(n, words, cells[n - 4], note="Tai nắp nằm phía trong, không keo")
        lid, shut = f"{side}-lid", h.SHUT[f"{side}-lid"]
        half = 76 if side == "low" else 62
        folds = {**opened, lid: half}
        if side == "high":
            folds["low-lid"] = h.SHUT["low-lid"]
        way = lambda angle: {**h.stood(90), "folds": {**folds, lid: angle}}
        end = lambda x0, y0, x1, y1, side=side: ((x1 - 2) if side == "low" else (x0 + 2), (y0 + y1) / 2)
        points = arc(box, None, lid, [half + (shut - half) * k / 5 for k in range(6)], way, end)
        ears = (f"{side}-lid-front", f"{side}-lid-back")
        parts = [replace(p, tones=(EAR, EAR)) if p.spot.name in ears else p for p in folded(box, way(half), "box")]
        got = sheet.draw(n, room, parts + tea("low") + tea("high"), -20, 50, arrows=[points])
        ear = fold.fold(box, way(half))[f"{side}-lid-front"]
        label(page, got["at"](ear.at(*ear.area.centroid.coords[0])), "tai nắp", (cells[n - 4][0] + 22, cells[n - 4][3] - 20), (cells[n - 4][0], cells[n - 4][1] + 24, cells[n - 4][2], cells[n - 4][3] - 14))

    room = sheet.step(6, "Khép hai nửa, cài lưỡi vào khe", cells[2], note="Nhìn từ sau. Lưỡi qua mép, xuống khe")
    way = lambda angle: h.stood(angle)
    spots = [fold.fold(box, way(a))["top"] for a in (40, 28, 16, 6)]
    points = [s.at(s.area.bounds[0] + 4, (s.area.bounds[1] + s.area.bounds[3]) / 2) for s in spots]
    x0, y0, x1, y1 = room
    got = sheet.draw(6, (x0, y0 + 14, x1, y1 - 14), folded(box, way(40), "box"), 160, 26, arrows=[points])
    placed = fold.fold(box, way(40))
    tip = placed["tongue-tip"]
    label(page, got["at"](tip.at(*tip.area.centroid.coords[0])), "lưỡi", (x0 + 14, y1 - 6))
    wall = placed["high-back"]
    label(page, got["at"](wall.at(*wall.area.interiors[0].centroid.coords[0])), "khe", (x1 - 14, y1 - 6))

    plays(sheet, box, play)
    sheet.tests(200, 191, 192, [
        "Cài, rút lưỡi khoá thử 20 lần: không rách.",
        "Đóng hộp có trà, lật úp thử 10 giây: không bung.",
        "Mở hai nắp thử 20 lần: không cọ bản lề.",
        "Đặt mở, lật nắp qua đỉnh thử 5 lần: không đổ.",
        f"Đổ thử 25 g trà ({h.POUCH_ML} ml) vào mỗi nửa: nắp đóng phẳng."])
    sheet.series(8, 282, 384, "Keo nóng trên đồ gá tam giác trước khi vào trà, hoặc đổi keo sang tai khoá cài.")
    late = (1, (folded(box, {**h.stood(90)}, "box", {"base"}), tea("low")))
    return sheet, {"late": late, "introduced": {"box": 1, "pouch": 3},
                   "needs": {1: {"box"}, 2: {"box"}, 3: {"box", "pouch"}, 4: {"box", "pouch"}, 5: {"box", "pouch"}, 6: {"box"}}, "sources": glued}


def label(page, spot, words, place, inside=None):
    """A part named on a drawing: the word in a free corner and a leader to the part."""
    x, y = page.free(*place, words, inside=inside, on=True)
    since = len(page.notes)
    page.say(x, y, words, "middle", on=True)
    page.block(since)
    page.leader(spot)


def plays(sheet, box, play):
    """The shut block seen from the front with the two lids inside it; the room that must be free, and the tongue that must not be."""
    page = sheet.page
    x0, y0 = 8, 185
    sheet.head(x0, y0 + 6, "Chỗ phải chạy tự do (mm)")
    placed = fold.fold(box, h.stood(0))
    k = 0.45
    ox, oy = x0 + 2, y0 + 68
    at = lambda x, z: (ox + x * k, oy - z * k)
    page.line([at(0, 0), at(h.W, 0), at(h.W, h.H), at(0, h.H), at(0, 0)], 0.6)
    for lid in ("low-lid", "high-lid"):
        pts = list(h.thick(placed, lid).exterior.coords)
        page.line([at(*p) for p in pts], 0.35, LEAF)
    low = sheet.play("the low lid ends above the board of the hinge by", play["the low lid ends above the board of the hinge by"])
    high = sheet.play("the high lid ends above the board of the hinge by", play["the high lid ends above the board of the hinge by"])
    side = sheet.play("lid beside its tuck", play["lid beside its tuck"])
    air = sheet.play("shut, air between the two lids", play["shut, air between the two lids"])
    sheet.text(x0 + 42, y0 + 18, [f"Hai nắp cách nhau {air}", f"Tai nắp hở {side}", f"Hở bản lề: thấp {low}, cao {high}"], 150)
    wide = sheet.play("tongue width at the shoulder", play["tongue width at the shoulder"])
    slit = sheet.play("slit length", play["slit length"])
    bow = sheet.play("the tongue is wider than its slit on one side, and must bow, by", play["the tongue is wider than its slit on one side, and must bow, by"])
    sheet.head(x0 + 42, y0 + 57, "Lưỡi phải uốn để qua khe")
    sheet.text(x0 + 42, y0 + 68, [f"Lưỡi {wide}, khe {slit}:", f"một đầu uốn {bow}"], 150)
