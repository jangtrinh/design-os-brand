"""Mười lăm tầng: two trays, a strip of fifteen steps and two ribbons, drawn from levels.py."""
from dataclasses import replace

from shapely.geometry import LineString, Polygon, box as rect

import levels as L
from assembly_levels_views import blanks, fold_near, plays, trays
from assembly_page import PINE, PRINT, WHITE, STRIP_BACK, TEA, number
from assembly_sheet import Sheet
from assembly_view import Part, folded, moved
from design_os_brand import fold

WALLS = ("front", "back")


def two_faces(parts):
    """The strip and the ribbons are printed on both sides: a front tone and a back tone."""
    return [replace(p, tones=(PRINT, STRIP_BACK)) for p in parts]


class Box:
    def __init__(self):
        self.built = L.Built(L.HERE)
        self.strip, self.box = self.built.strip, self.built.box
        self.full = L.lift_out(self.built)

    def packs(self, lift):
        return {p["id"]: p for p in L.pose(lift)["packs"]}

    def final(self):
        out = {}
        for ident, pack in self.packs(self.full).items():
            box = self.box if pack["surface"] == L.BOX else self.strip
            out |= {f"{ident}:{n}": s for n, s in fold.fold(box, pack).items() if n not in pack.get("hide", [])}
        return out

    def part(self, ident, lift, **change):
        pack = {**self.packs(lift)[ident], **change}
        box = self.box if pack["surface"] == L.BOX else self.strip
        return folded(box, pack, piece=ident, hide=pack.get("hide", []), only=change.get("only")) if "only" not in change else folded(
            box, {k: v for k, v in pack.items() if k != "only"}, piece=ident, only=change["only"])

    def strips(self, lift):
        return two_faces(p for ident in ("strip", "strip-low") for p in self.part(ident, lift))

    def ribbons(self, lift):
        return two_faces(p for ident in ("left", "right") for p in self.part(ident, lift))

    def sachets(self, lift):
        """The pressed pouches as flat cards on their steps: on the printed side of an even step, on the back of an odd one."""
        spots = {p.spot.name: p.spot for p in self.strips(lift) if p.spot.name.startswith("step-")}
        out = []
        for name, spot in spots.items():
            n = int(name[5:])
            x0, y0, x1, _ = spot.area.bounds
            x = (x0 + x1) / 2
            area = rect(x - L.SACHET_L / 2, y0 + L.REAR, x + L.SACHET_L / 2, y0 + L.REAR + L.SACHET_D)
            out_by = (L.THICK * 0.8 + L.CARD / 2) * (1 if n % 2 == 0 else -1)
            zero = tuple(z + v * out_by for z, v in zip(spot.zero, spot.printed))
            out.append(Part("sachet", fold.Placed("sachet", name, area, zero, spot.across, spot.down), LineString(), (TEA, PINE)))
        return out


def joints(b):
    glued = [tuple(j) for j in L.pose(0)["glued"]]
    sachets, areas = [], {}
    for n in range(L.STEPS, 0, -1):
        x0, y0, x1, _ = b.strip.panels[f"step-{n}"].bounds
        joint = (f"sachet-{n}:face", f"{'strip' if n >= 8 else 'strip-low'}:step-{n}")
        sachets.append(joint)
        areas[joint] = L.sachet_glue(x0, y0, x1)
    return glued, sachets, areas


def measure():
    """Every play number of this sheet, measured again by levels.py on a freshly read box."""
    return measured(Box())


def build(name, sheet_size):
    b = Box()
    glued, sachets, areas = joints(b)
    size = f"{number(L.WIDE)} × {number(L.DEEP)} × {number(L.HIGH)} mm"
    sheet = Sheet(name, size, b.final())
    sheet.given = areas
    sheet.vocab = VOCAB
    page = sheet.page
    of = lambda *starts: [j for j in glued if j[0].startswith(starts)]
    corners = of("body:", "lid:")
    ribbons = of("left:", "right:")
    join = [j for j in glued if j[0] == "strip:glue-join"]
    roof = [j for j in glued if j[0] == "strip:glue-roof"]

    # page 1: the material, both flat blanks and the first three steps
    sheet.text(8, 29, [f"Hộp: bìa 350–400 g/m², {number(L.BOARD)} mm · dải và dây: 230 g/m², {number(L.CARD)} mm · cắt theo file dao tỉ lệ 1:1 · đơn vị mm",
                       f"Tờ hộp {sheet_size[0]} mm · tờ dải {sheet_size[1]} mm · hình không theo tỉ lệ"], 384)
    sheet.key(8, 51, ((PRINT, "mặt in (dải: mặt trước)"), (WHITE, "mặt trắng"), (STRIP_BACK, "dải: mặt sau"), (TEA, "gói")))
    sheet.named.add("gói")
    blanks(sheet, b)
    cells = ((8, 174, 130, 306), (138, 174, 262, 306), (270, 174, 392, 306))
    trays(sheet, b, corners, cells[0])

    # 2 the flap of the upper piece goes under step 8
    room = sheet.step(2, "Dán mép nối vào dưới bậc 8", cells[1], join)
    flat = {"surface": L.STRIP, "at": [0, 0, 0], "across": [1, 0, 0], "down": [0, -1, 0], "folds": {}}
    upper_piece = two_faces(folded(b.strip, {**flat, "root": "step-9"}, piece="strip", only={"step-9", "bend-8", "glue-join"}))
    tab = next(p.spot for p in upper_piece if p.spot.name == "glue-join")
    left = min(tab.at(*q)[0] for q in tab.area.exterior.coords)
    low = two_faces(folded(b.strip, {**flat, "root": "step-8", "at": [left, 0, 34]}, piece="strip-low", only={"step-8", "bend-7"}))
    x = left + 12
    x0, y0, x1, y1 = room
    got = sheet.draw(2, (x0, y0, x1, y1 - 10), upper_piece + low, -10, 46, arrows=[[(x + 26, -30, 34), (x + 26, -30, 4)]])
    for number_, parts in ((9, upper_piece), (8, low)):
        spot = next(p.spot for p in parts if p.spot.name == f"step-{number_}")
        u, v = got["at"](spot.at(*spot.area.centroid.coords[0]))
        since = len(page.notes)
        page.say(u, y1 - 1, f"bậc {number_}", "middle")
        page.block(since)

    # 3 a sachet on every step, seen on four of each side
    room = sheet.step(3, "Dán gói lên bậc, hai mặt dải", cells[2], sachets)
    x0, y0, x1, y1 = room
    upper = {f"step-{n}" for n in (12, 11, 10, 9)} | {f"bend-{n}" for n in (11, 10, 9)}
    lower = {f"step-{n}" for n in (6, 5, 4, 3)} | {f"bend-{n}" for n in (5, 4, 3)}
    front = two_faces(folded(b.strip, {**flat, "root": "step-12"}, piece="strip", only=upper))
    back = [replace(p, tones=(PRINT, STRIP_BACK)) for p in folded(b.strip, {**flat, "root": "step-6", "down": [0, 1, 0]}, piece="strip-low", only=lower)]
    half = (y1 - y0) / 2
    for parts, steps, odd, label, top in ((front, (12, 11, 10, 9), 0, "trước: bậc chẵn", y0), (back, (6, 5, 4, 3), 1, "sau: bậc lẻ", y0 + half + 2)):
        hatch = {f"{parts[0].piece}:step-{n}": sheet.given[next(j for j in sachets if j[1].endswith(f"step-{n}"))] for n in steps if n % 2 == odd}
        arrows, pouch = [], []
        if not odd:                                          # one sachet on its way down to its step
            spot = next(p.spot for p in front if p.spot.name == "step-10")
            u, v, w = spot.at(*spot.area.centroid.coords[0])
            pouch = [flat_sachet((u, v + 88, w))]
            arrows = [[(u, v + 62, w), (u, v + 8, w)]]
        sheet.draw(3, (x0, top, x1, top + half - 11), parts + pouch, 0, 90, hatch=hatch, arrows=arrows)
        since = len(page.notes)
        page.say((x0 + x1) / 2, top + half - 2, label, "middle")
        page.block(since)

    # page 2
    sheet.turn(1)
    page = sheet.page
    cells = ((8, 29, 90, 174), (98, 29, 236, 174), (242, 29, 314, 174), (320, 29, 392, 174))

    room = sheet.step(4, "Gấp dải thành chồng, ép xuống", cells[0], note=f"Không keo. Chồng cao {number(L.STEPS * L.PITCH, 1)}")
    lift = L.OPEN * 0.45
    stack = b.strips(lift) + b.sachets(lift)
    tip = (L.WIDE / 2, L.BACK_EDGE - 30, L.HIGH + lift + 34)
    sheet.draw(4, room, stack, -16, 20, arrows=[[tip, (tip[0], tip[1], tip[2] - 30)]])

    room = sheet.step(5, "Mở dải, dán hai dây, từ trên", cells[1], ribbons, note="Chờ keo khô mới hạ dải")
    lift = L.OPEN * 0.34
    areas_on = {j[0]: sheet.glue_area(j)[0] for j in ribbons}
    every = b.strips(lift) + b.sachets(lift) + b.ribbons(lift)
    x0, y0, x1, y1 = room
    got = sheet.draw(5, (x0, y0, x0 + 48, y1), every, -38, 16, hatch={})
    since = len(page.notes)
    page.say(x0 + 92, y0 + 8, "hai dây, trái và phải", "middle")
    page.block(since)
    near = top_of(every, 12)
    sheet.draw(5, (x0 + 52, y0 + 12, x1, y0 + 62), near, -38, 16, hatch=areas_on)
    fold_near(sheet, b, ribbons, (x0 + 52, y0 + 66, x1, y1))

    room = sheet.step(6, "Dán thẻ mái vào mặt trong nắp", cells[2], roof)
    stack = b.strips(0) + b.ribbons(0) + b.sachets(0)
    lid = moved(b.part("lid", 0), by=(0, 0, 96))
    mid = (-24, 8, L.HIGH + 66)
    sheet.draw(6, room, stack + lid, -28, 20, arrows=[[(mid[0], mid[1], L.HIGH + 62), (mid[0], mid[1], L.HIGH + 2)]])

    room = sheet.step(7, "Chờ keo khô, rồi hạ chồng vào thân", cells[3], note="Úp nắp xuống")
    raised = 175
    high = moved(b.strips(0) + b.ribbons(0) + b.sachets(0) + b.part("lid", 0), by=(0, 0, raised))
    sheet.draw(7, room, b.part("body", 0) + high, -30, 18, arrows=[[(-30, 20, raised + 40), (-30, 20, 70)]])

    play = measured(b)
    plays(sheet, b, play)
    sheet.tests(200, 191, 192, [
        f"Nhấc nắp: 15 bậc mở đều, mỗi bậc hạ {number(L.DROP)} mm.",
        "Nhấc, hạ thử 20 lần: không kẹt, không rách.",
        "Xé thử 1 bậc: dây đi theo, bậc còn lại đều.",
        "Cân 3 g trà thật, đong 1 gói: vừa gói đã ép.",
        "Treo nắp đầy thử 10 phút: dây không bong."])
    sheet.series(8, 281, 384, "Đồ gá có rãnh giữ dải mở; miếng băng keo hai mặt một cỡ 7 × 12 mm thay 17 chỗ keo ướt của hai dây.")
    core = {"strip", "strip-low"}
    stack = core | {"sachet"}
    hung = stack | {"left", "right"}
    early = b.ribbons(L.OPEN / 3)
    late = (2, (upper_piece + low, early))
    return sheet, {"late": late, "introduced": {"body": 1, "lid": 1, "strip": 2, "strip-low": 2, "sachet": 3, "left": 5, "right": 5},
                   "needs": {1: {"body", "lid"}, 2: core, 3: {"strip", "sachet"}, 4: stack, 5: hung, 6: hung | {"lid"}, 7: hung | {"lid", "body"}},
                   "sources": glued + sachets}


VOCAB = ("thân", "nắp", "hông", "tai góc", "dải", "bậc", "mép nối", "thẻ mái", "dây", "gói")


def top_of(parts, lowest):
    """The upper steps of the stack with their pieces of ribbon, near enough to see."""
    height = lambda p: p.spot.at(*p.spot.area.centroid.coords[0])[2]
    floor = min(height(p) for p in parts if p.spot.name == f"step-{lowest}") - 1
    return [p for p in parts if height(p) >= floor]


def flat_sachet(centre):
    """A pressed sachet lying flat, seen from above."""
    area = rect(-L.SACHET_L / 2, -L.SACHET_D / 2, L.SACHET_L / 2, L.SACHET_D / 2)
    spot = fold.Placed("sachet", "loose", area, centre, (1, 0, 0), (0, -1, 0))
    return Part("sachet", spot, LineString(), (TEA, PINE))


def measured(b):
    """The room that levels.py itself measures on the folded box."""
    lid, depth = L.check_lid(b.built), L.check_depth(b.built)
    _, corner = L.check_movement(b.built)
    return {"lid over body": lid["play"], "overlap": lid["overlap"], "free above the stack": lid["head"], "lid may lean": lid["lean"],
            "strip to front and back wall": depth["card"], "sachet ends to front and back wall": depth["film"],
            "steps past the corner flaps": corner, "corner flaps behind the cut": lid["flaps"]}
