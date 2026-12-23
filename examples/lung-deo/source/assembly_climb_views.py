"""Lái lên đèo: the cut through the button, the near views of the play, and the material."""
from shapely.geometry import Point, box as rect

import climb
from assembly_page import PINE, LEAF, CUT, PRINT, SHIM, number


def shims(s, play):
    """(thickness behind the flange, thickness behind the tray): what takes up the room while the cap is pressed."""
    return play["room behind the flange"], s.deep - s.tray_back - climb.T


def section(sheet, b, play, room):
    """The box on its back, cut along the stem: heights run across, depths run down from the front, which is the top."""
    s, page = b.s, sheet.page
    x0, y0, x1, y1 = room
    T = climb.T
    behind, tray_back = shims(s, play)
    across, down = 1.7, 3.9
    zx = lambda z: x0 + 20 + z * across
    front = y0 + 12
    band = lambda away: front + (away + 1.9) * down
    far = lambda away: band(6.4) + (away - (s.tray_back - 0.6)) * down
    end = 31
    depth = climb.away(s)

    def slab(z0, z1, a0, a1, colour="#ffffff", f=band, edge=PINE):
        page.rect(zx(z0), f(a0), zx(z1), f(a1), colour, edge, 0.3)

    top, bottom = s.start[1] + s.flange / 2, s.start[1] - s.flange / 2
    stem = (s.start[1] - s.stem / 2, s.start[1] + s.stem / 2)
    slot = (s.start[1] - s.slot / 2, s.start[1] + s.slot / 2)
    for z0, z1 in ((0, slot[0]), (slot[1], end)):
        slab(z0, z1, -T / 2, T / 2, PRINT)                                  # the front of the sleeve, cut at the road
    for z0, z1 in ((s.floor, slot[0]), (slot[1], end)):
        slab(z0, z1, s.tray_front - T / 2, s.tray_front + T / 2, PRINT)       # the front of the tray, cut at its slit
    slab(1.85, end, s.tray_front + s.cavity - T / 2, s.tray_front + s.cavity + T / 2, PRINT)
    for name in b.discs:
        r = (s.flange if name == "flange" else s.stem if name.startswith("stem") else s.cap) / 2
        slab(s.start[1] - r, s.start[1] + r, depth[name] - T / 2, depth[name] + T / 2, "#ffffff")
    slab(s.floor, end, s.tray_back - T / 2, s.tray_back + T / 2, PRINT, far)
    slab(0, end, s.deep - T / 2, s.deep + T / 2, PRINT, far)
    a0 = depth["flange"] + T / 2
    slab(-4, top - 1, a0, a0 + behind, SHIM)
    slab(-4, end - 4, s.tray_back + T / 2, s.tray_back + T / 2 + tray_back, SHIM, far)
    # the glue between the last stem disc and the cap
    wet = rect(zx(stem[0]), band(depth["stem-1"] - T / 2) - 1.0, zx(stem[1]), band(depth["stem-1"] - T / 2) + 0.4)
    page.hatch(wet, 1.1, 0.35, "#1b1b1b")
    break_y = (band(6.0) + far(s.tray_back - 0.6)) / 2
    page.line([(zx(-1), break_y), (zx(8), break_y - 1.2), (zx(16), break_y + 1.2), (zx(end + 1), break_y)], 0.3, "#8a8a8a")
    page.arrow([(zx(s.start[1]), y0 + 2), (zx(s.start[1]), band(depth["cap-1"] - T / 2) - 0.8)])
    right = zx(end) + 4
    notes = [("mũ", band(depth["cap-1"])), ("vỏ", band(0)), ("khay", band(s.tray_front)), (f"chêm {number(behind, 1)}", band(a0 + behind / 2)),
             ("vách", band(s.tray_front + s.cavity)), (f"chêm {number(tray_back, 1)}", far(s.tray_back + T / 2 + tray_back / 2))]
    y_last = 0
    for words, y in notes:
        put = max(y, y_last + 8.6)
        page.line([(zx(end) + 0.6, y), (right - 1.2, put)], 0.2)
        page.say(right, put + 2.2, words)
        y_last = put
    sheet.record(7, {"sleeve", "tray", *b.discs}, {"sleeve:front", "tray:tray-front", "tray:wall", "stem-1:stem-1", f"cap-{s.cap_discs}:cap-{s.cap_discs}"},
                 {"stem-1:stem-1": 1.0})


def plays(sheet, s, play):
    """Three near views with the measured room, their gaps drawn four times as wide."""
    page = sheet.page
    x0, y0 = 8, 184
    sheet.head(x0, y0 + 6, "Chỗ phải chạy tự do (mm)")
    # the stem in the road: a disc of 5 in a slot of 6
    cx, cy, k = x0 + 18, y0 + 30, 4.2
    gap = sheet.play("stem has room in the road", play["stem has room in the road"])
    other = sheet.play("stem has room in the slit of the tray", play["stem has room in the slit of the tray"])
    for edge in (-s.slot / 2, s.slot / 2):
        page.line([(cx + edge * k, cy - 17), (cx + edge * k, cy + 17)], 0.5, CUT)
    ring = Point(cx, cy).buffer(s.stem / 2 * k, quad_segs=32)
    page.fill(list(ring.exterior.coords), "#ffffff")
    page.say(x0, y0 + 54, f"Thân {number(s.stem)} trong khe {number(s.slot)}")
    page.say(x0, y0 + 64, f"hở mỗi bên {gap}")
    page.say(x0, y0 + 74, f"khe khay {other}")
    # the tray in the sleeve, cut across and seen from above
    ox, oy, k = x0 + 62, y0 + 23, 0.68
    big = 5.0
    side = sheet.play("tray play, left", play["tray play, left"], 1)
    sheet.play("tray play, right", play["tray play, right"], 1)
    front = sheet.play("tray play, front", play["tray play, front"], 1)
    back = sheet.play("tray play, back", play["tray play, back"], 1)
    w, d = s.wide * k, s.deep * k
    page.line([(ox, oy), (ox + w, oy), (ox + w, oy + d), (ox, oy + d), (ox, oy)], 0.8)
    l, r = ox + play["tray play, left"] * big, ox + w - play["tray play, right"] * big
    t, u = oy + play["tray play, back"] * big, oy + d - play["tray play, front"] * big
    page.line([(l, t), (r, t), (r, u), (l, u), (l, t)], 0.5, LEAF)
    page.say(ox + w / 2, oy + d / 2 - 2.5, "khay trong vỏ", "middle")
    page.say(ox + w / 2, oy + d / 2 + 8, "(nhìn từ trên)", "middle")
    page.say(ox + w / 2, oy - 5.5, f"sau {back}, đáy mở {number(shims(s, play)[1])}", "middle")
    page.say(ox + w / 2, oy + d + 8, f"trước {front}", "middle")
    page.say(ox + w / 2, oy + d + 17, f"mỗi hông {side}", "middle")
    # what must stay covered or held
    tx = x0 + 132
    cover = sheet.play("flange covers the slit above and below", play["flange covers the slit above and below"], 1)
    over = sheet.play("cap lies over the card on both sides of the road", play["cap lies over the card on both sides of the road"], 1)
    held = sheet.play("flap is held at the foot", play["flap is held at the foot"], 1)
    out = sheet.play("flap has left the sleeve at the top", play["flap has left the sleeve at the top"], 1)
    rise = sheet.play("lift at the top", play["lift at the top"], 0)
    for k_, words in enumerate([f"Đế che khe {cover}", f"Mũ đè bìa {over}", f"Khay lên {rise}", f"Tai nắp giữ {held}", f"Ở đỉnh hở {out}"]):
        page.say(tx, y0 + 20 + k_ * 11, words)
