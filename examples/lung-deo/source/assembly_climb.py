"""Lái lên đèo: how its twelve pieces are glued and put together, drawn from climb.py."""
from dataclasses import replace

from shapely.geometry import Polygon

import climb
from assembly_page import PINE, PRINT, WHITE, TEA, number
from assembly_blank import flat
from assembly_climb_views import plays, section
from assembly_sheet import Sheet
from assembly_view import Part, folded, moved, on_back, view


class Box:
    def __init__(self):
        self.s = climb.Spec()
        self.stand = climb.Stand(self.s)
        self.packs = {p["id"]: p for p in climb.packs(self.s, self.s.start)}
        self.discs = climb.disc_names(self.s)

    def part(self, ident, folds=None, at=None, only=None, hide=()):
        pack = dict(self.packs[ident])
        if folds is not None:
            pack["folds"] = folds
        if at is not None:
            pack["at"] = at
        return folded(self.stand.box, pack, only=only, hide=hide)

    def final(self):
        return {p.key: p.spot for ident in self.packs for p in self.part(ident)}

    def button(self, names, back=0.0, spread=0.0):
        """Discs of the button, moved back from their place, or spread apart along the stem to show the pile."""
        out = []
        for n, name in enumerate(names):
            at = list(self.packs[name]["at"])
            at[1] += back - n * spread
            out += self.part(name, at=at)
        return out


def split(s):
    """The joints of climb.py, shared among the steps that make them."""
    all_ = [tuple(j) for j in climb.joints(s)]
    last = ("stem-1:stem-1", f"cap-{s.cap_discs}:cap-{s.cap_discs}")
    walls = [j for j in all_ if "glue-wall" in j[0]]
    tray = [j for j in all_ if j[0] == "tray:glue-tray"]
    sleeve = [j for j in all_ if j[0] == "sleeve:glue"]
    pile = [j for j in all_ if j != last and j not in walls + tray + sleeve]
    return {1: pile, 3: walls, 4: tray, 5: sleeve, 7: [last]}


def measure():
    """Every play number of this sheet, measured again by climb.py."""
    return {claim: value for claim, value, _, _ in climb.movement(climb.Spec())}


# every part named once on the flat blank: (word, panel, where the word stands from the part, mm)
NAMES = (("vỏ", "front", (0, -34)), ("lưng vỏ", "back", (0, 0)), ("khay", "tray-front", (0, 16)), ("lưng khay", "tray-back", (0, 0)), ("tai mép", "glue-tray", (-10, -30)), ("vách", "wall", (0, 0)), ("tai mép", "glue", (22, 30)),
         ("hông", "tray-left", (0, 14)), ("tai vách", "glue-wall-left", (-14, 42)), ("đáy", "floor", (0, 0)), ("khe", "hole:tray-front", (0, -34)),
         ("tai nắp", "lid-flap", (0, 0)), ("đế", "flange", (24, -4)), ("thân nút", "stem-6", (16, 30)), ("mũ", "cap-1", (22, -12)))
VOCAB = ("lưng vỏ", "lưng khay", "vỏ", "khay", "vách", "tai mép", "tai vách", "hông", "đáy", "khe", "tai nắp", "đế", "thân nút", "mũ")


def build(name, sheet_size):
    b = Box()
    s = b.s
    play = measure()
    size = f"{number(s.wide)} × {number(s.deep)} × {number(s.high)} mm"
    sheet = Sheet(name, size, b.final())
    sheet.vocab = VOCAB
    page = sheet.page
    glued = split(s)
    stems = [n for n in b.discs if n.startswith("stem")]
    caps = [n for n in b.discs if n.startswith("cap")]
    loose = ["flange", *reversed(stems)]

    # page 1: the material, the flat blank and the first four steps
    sheet.text(8, 29, f"Bìa 375 g/m², dày 0,5 mm · tờ dao {sheet_size} mm · cắt theo file dao tỉ lệ 1:1 · đơn vị mm · hình không theo tỉ lệ", 384)
    sheet.key(8, 41, ((PRINT, "mặt in"), (WHITE, "mặt trắng")))
    flat(sheet, b.stand.box, (10, 50, 150, 302), NAMES)
    cells = ((158, 48, 272, 170), (278, 48, 392, 170), (158, 182, 272, 306), (278, 182, 392, 306))

    # 1 two piles, each with its own way of building
    room = sheet.step(1, "Chồng thân nút lên đế, dán mũ riêng", cells[0], glued[1])
    x0, y0, x1, y1 = room
    mid = y0 + (y1 - y0) * 0.56
    hatch = {}
    for one, two in glued[1]:
        back, front = (one, two) if one.startswith("cap") or two == "flange:flange" else (two, one)
        if two == "flange:flange":
            back, front = two, one
        hatch[back] = sheet.glue_area((back, front))[0]
    sheet.draw(1, (x0, y0, x1, mid - 8), b.button(loose, spread=5.0), -62, 14, hatch={k: v for k, v in hatch.items() if not k.startswith("cap")})
    page.arrow([(x0 + 60, mid - 3), (x0 + 2, mid - 3)])
    sheet.draw(1, (x0, mid + 3, x0 + 40, y1 - 8), b.button(list(reversed(caps)), spread=5.0), -62, 14, hatch={k: v for k, v in hatch.items() if k.startswith("cap")})
    page.arrow([(x0 + 36, y1 - 3), (x0 + 4, y1 - 3)])
    since = len(page.notes)
    page.say(x0 + 46, mid + 19, "mũ: để riêng,")
    page.say(x0 + 46, mid + 28.6, "dán sau cùng")
    page.block(since)

    # 2 the button enters from the white side while the tray is still flat; a near side view shows the stem
    room = sheet.step(2, "Luồn nút qua khe từ mặt trắng", cells[1], note="Khay còn phẳng")
    x0, y0, x1, y1 = room
    z_top = 30
    tray_flat = low(b.part("tray", folds={}, only={"tray-front"}), s, z_top)
    pile = b.button(loose, back=20.0)
    sheet.draw(2, (x0, y0, x1, y1 - 46), tray_flat + pile, 250, 16,
               arrows=[[(s.start[0], s.tray_front + 17, s.start[1]), (s.start[0], s.tray_front + 4, s.start[1])]])
    stem_side(sheet, b, (x0, y1 - 42, x1, y1))

    # 3 the sides stand up first, then the wall comes down behind the button, its flaps inside the sides
    room = sheet.step(3, "Dựng hông, gập vách, ép tai vách", cells[2], glued[3], note="Tai vách nằm trong hông")
    x0, y0, x1, y1 = room
    gone = ("lid", "lid-flap", "tray-back", "tray-floor", "tray-floor-tuck", "tray-dust-left", "tray-dust-right")
    half = (x0 + x1) / 2
    for k, (wall, tabs, left, right) in enumerate(((-4, 0, x0, half - 3), (58, -75, half + 3, x1))):
        folds = {**climb.TRAY, "tray-back": 0, "lid": 0, "lid-flap": 0, "rim": climb.TRAY["rim"] if k else 20, "wall": climb.TRAY["wall"] if k else 0,
                 "glue-wall-left": tabs, "glue-wall-right": tabs}
        if k:
            folds |= {"rim": 90, "wall": 40}
        tray = b.part("tray", folds=folds, hide=gone)
        way = [(s.wide / 2, 44, s.high + 20), (s.wide / 2, 30, s.high - 26)] if k else [(-30, -6, 70), (-4, -20, 70)]
        if not k:                                    # the hand ends on the side it stands up
            side = next(p.spot for p in tray if p.spot.name == "tray-left")
            u, v, w = side.at(*side.area.centroid.coords[0])
            way = [(u - 30, v, w), (u, v, w)]
        sheet.draw(3, (left, y0, right, y1 - 9), tray + b.button(loose), 215, 30, arrows=[way])
        since = len(page.notes)
        page.say((left + right) / 2, y1 - 1, "gập vách" if k else "hông trước", "middle")
        page.block(since)

    # 4 the seam of the tray
    room = sheet.step(4, "Phết keo tai mép, khép lưng khay", cells[3], glued[4])
    open_floor = {"tray-floor": 0, "tray-floor-tuck": 0, "tray-dust-left": 0, "tray-dust-right": 0}
    tray = b.part("tray", folds={**climb.TRAY, **open_floor, "tray-back": 42, "lid": 0, "lid-flap": 0}, hide=("lid", "lid-flap"))
    sheet.draw(4, room, tray + b.button(loose), 228, 30, arrows=[[(30, s.tray_back + 36, 80), (36, s.tray_back + 6, 80)]])

    # page 2
    sheet.turn(1)
    page = sheet.page
    cells = ((8, 29, 130, 174), (138, 29, 262, 174), (270, 29, 392, 174))

    room = sheet.step(5, "Phết keo tai mép, khép lưng vỏ", cells[0], glued[5])
    sleeve = b.part("sleeve", folds={**climb.SLEEVE, "back": 40, "floor": 0, "floor-tuck": 0, "dust-left": 0, "dust-right": 0})
    sheet.draw(5, room, sleeve, 222, 26, arrows=[[(30, s.deep + 36, 84), (32, s.deep + 4, 84)]])

    # 6 the tray slides in while the sleeve lies on its back; a shim then lifts the stem into the road
    room = sheet.step(6, "Vỏ ngửa, luồn khay, chêm thân vào khe", cells[1], note="Đẩy chêm 2 sau đế qua đáy mở, lắc cho thân vào khe")
    x0, y0, x1, y1 = room
    sleeve = moved(b.part("sleeve", folds={**climb.SLEEVE, "floor": 0, "floor-tuck": 0}), turn=on_back)
    lift = 150
    inside = b.part("tray", folds={**climb.TRAY, "lid": 0, "lid-flap": 0, "tray-floor": 0, "tray-floor-tuck": 0}) + b.button(loose, back=play["room behind the flange"])
    inside = moved(moved(inside, by=(0, 0, lift)), turn=on_back)
    a, c = on_back((s.wide / 2, -4, s.high + 62)), on_back((s.wide / 2, -4, s.high - 6))
    got = sheet.draw(6, (x0, y0 + 8, x1, y1 - 8), sleeve + inside, -34, 40, arrows=[[a, c]])
    for words, spot, place in (("đầu hở", (0, 0, s.high), (x0 + 18, y1 - 6)), ("đáy mở", (s.wide, 0, 0), (x1 - 18, y0 + 12))):
        label(page, got["at"](on_back(spot)), words, place)

    # 7 the cap goes on last, with two shims behind, seen as a cut through the button; then the floors are locked
    room = sheet.step(7, "Dán mũ, chờ khô, rút chêm, gài đáy", cells[2], glued[7], note="Chêm bìa vụn: 2 là bốn lớp, 1,5 là ba lớp")
    x0, y0, x1, y1 = room
    section(sheet, b, play, (x0, y0, x1, y1 - 40))
    closed = b.part("sleeve", folds={**climb.SLEEVE, "floor": 55, "floor-tuck": 80, "dust-left": 90, "dust-right": 90}, only=None)
    floor = [p for p in low(closed, s, 0.6)] + [p for p in closed if p.spot.name in ("floor", "floor-tuck", "dust-left", "dust-right")]
    base = low(closed, s, 30)
    got = sheet.draw(7, (x0, y1 - 29, x0 + 66, y1), base + [p for p in floor if p.spot.name.startswith(("floor", "dust"))], -30, -38, hatch={},
                     arrows=[[(s.wide / 2, -16, -34), (s.wide / 2, -2, -14)]])
    since = len(page.notes)
    page.say(x0 + 82, y1 - 18, "đáy khay,")
    page.say(x0 + 82, y1 - 8.4, "rồi đáy vỏ")
    page.block(since)

    plays(sheet, s, play)
    sheet.tests(200, 191, 192, [
        "Rút chêm, đẩy nút thử 1 lần: mũ không dính vỏ.",
        "Đẩy nút lên đỉnh và về, thử 20 lần: không kẹt.",
        "Buông tay ở 3 chỗ, thử 10 giây: nút đứng yên.",
        f"Ở đỉnh, tai nắp ra khỏi vỏ {number(play['flap has left the sleeve at the top'], 1)} mm.",
        "Kéo mũ nút thử 20 lần: mũ không bong."])
    sheet.series(8, 281, 384, "Đinh nhựa bấm thay đĩa thân, keo mũ, chêm: khay vào vỏ rồi đẩy đinh từ mặt trước qua hai khe, mũ bìa dán sẵn trên đầu. Kẹp 3, đuôi dưới 2,5, ngạnh rộng trên 6.")
    order = {**{n: 1 for n in b.discs}, "tray": 2, "sleeve": 5}
    late = (2, (tray_flat, b.part("sleeve", folds=climb.SLEEVE)))
    return sheet, {"late": late, "introduced": order, "needs": {1: set(b.discs), 2: {"tray", *loose}, 3: {"tray", *loose}, 4: {"tray", *loose},
                                                                 5: {"sleeve"}, 6: {"sleeve", "tray", *loose}, 7: {"sleeve", "tray", *b.discs}},
                   "sources": [tuple(j) for j in climb.joints(s)]}


def label(page, spot, words, place, inside=None):
    """A part named on a drawing: the word in a free corner and a leader to the part."""
    x, y = page.free(*place, words, inside=inside, on=True)
    since = len(page.notes)
    page.say(x, y, words, "middle", on=True)
    page.block(since)
    page.leader(spot)


def stem_side(sheet, b, room):
    """The button seen from its side and much larger: the foot and the stack that goes through the slit."""
    page, s = sheet.page, b.s
    x, mid, across, down = room[0] + 6, (room[1] + room[3]) / 2, 8.0, 1.8
    deep = climb.T * across
    for k in range(s.stem_discs + 1):
        wide = (s.flange if k == 0 else s.stem) * down
        page.rect(x + k * deep, mid - wide / 2, x + (k + 1) * deep, mid + wide / 2, PRINT, PINE, 0.3)
    sheet.record(2, {"flange", *(n for n in b.discs if n.startswith("stem"))}, {"flange:flange", *(f"{n}:{n}" for n in b.discs if n.startswith("stem"))}, {})
    since = len(page.notes)
    page.say(room[0] + 40, room[1] + 16, "nút nhìn ngang:")
    page.say(room[0] + 40, room[1] + 25.6, f"thân {number(s.stem_discs * climb.T)}, đế {number(climb.T)}")
    page.block(since)


def low(parts, s, z_top):
    """Only the foot of the panels, up to a height: a near view of where the button sits."""
    out = []
    for p in parts:
        spot = p.spot
        corners = [spot.flat(q)[:2] for q in ((-99, spot.at(0, 0)[1], -99), (199, spot.at(0, 0)[1], -99), (199, spot.at(0, 0)[1], z_top),
                                              (-99, spot.at(0, 0)[1], z_top))]
        area = spot.area.intersection(Polygon(corners))
        if not area.is_empty:
            out.append(Part(p.piece, replace(spot, area=max(getattr(area, "geoms", [area]), key=lambda g: g.area)), p.creases))
    return out
