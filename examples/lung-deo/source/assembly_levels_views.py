"""Mười lăm tầng: the two flat blanks, one fold with its glue near by, and the cut through the shut box."""
from shapely.geometry import box as rect
from shapely.ops import unary_union

import levels as L
from assembly_blank import flat
from assembly_page import PINE, CUT, PRINT, STRIP_BACK, TEA, number
from assembly_view import moved, overlap


def blanks(sheet, b):
    """The box blank at the left, the strip with its ribbons at the right, and the sachet that is bought ready."""
    flat(sheet, b.box, (10, 58, 160, 162), (("thân", "base", (0, 0)), ("nắp", "top", (0, 0)), ("hông", "body-left", (0, 0)),
                                             ("tai góc", "glue-body-front-l", (-16, -30))))
    ribbon = next(n for n in b.strip.panels if n.startswith("left-") and n.endswith("-a"))
    flat(sheet, b.strip, (168, 66, 390, 140), (("bậc 15", "step-15", (0, 0)), ("bậc 8", "step-8", (0, 0)), ("bậc 1", "step-1", (0, 0)),
                                                ("thẻ mái", "glue-roof", (-2, -18)), ("mép nối", "glue-join", (-14, -18)), ("dây", ribbon, (0, 14))))
    sheet.named |= {"bậc", "dải"}
    since = len(sheet.page.notes)
    sheet.page.say(279, 154, "dải 15 bậc và hai dây, hai mặt in", "middle")
    sheet.page.block(since)


def fold_near(sheet, b, ribbons, room):
    """One fold of the strip laid flat: the bend between two steps, the ribbon across it and the place that takes the glue."""
    page = sheet.page
    x0, y0, x1, y1 = room
    joint = next(j for j in ribbons if j[1].endswith("bend-12"))
    glue = overlap(sheet.final[joint[0]], sheet.final[joint[1]])[1]
    bend = b.strip.panels["bend-12"]
    a0, b0, a1, b1 = bend.bounds
    gx0, gy0, gx1, gy1 = glue.bounds
    window = rect(a0 - 10, gy0 - 5, a1 + 10, gy1 + 5)
    k = min((x1 - x0 - 42) / (window.bounds[2] - window.bounds[0]), (y1 - y0 - 12) / (window.bounds[3] - window.bounds[1]))
    at = lambda p: (x0 + 2 + k * (p[0] - window.bounds[0]), y0 + 2 + k * (p[1] - window.bounds[1]))
    for name in ("step-12", "bend-12", "step-13"):
        part = b.strip.panels[name].intersection(window)
        if not part.is_empty:
            d = "M" + "L".join(f"{u:.2f} {v:.2f}" for u, v in map(at, part.exterior.coords)) + "Z"
            page.raw(f'<path d="{d}" fill="{PRINT}"/>')
    band = rect(*[*at((window.bounds[0], gy0)), *at((window.bounds[2], gy1))])
    page.raw(f'<path d="M' + "L".join(f"{u:.2f} {v:.2f}" for u, v in band.exterior.coords) + f'Z" fill="{STRIP_BACK}"/>')
    for x in (a0, a1):
        page.line([at((x, window.bounds[1])), at((x, window.bounds[3]))], 0.3, "#0077c8", "1.6 1")
    for y in (gy0, gy1):
        page.line([at((window.bounds[0], y)), at((window.bounds[2], y))], 0.3, CUT)
    wet = rect(*[*at((gx0, gy0)), *at((gx1, gy1))])
    page.hatch(wet, 1.4)
    page.line(list(wet.exterior.coords), 0.55, PINE)
    right = at((window.bounds[2], 0))[0] + 5
    for words, spot, y in (("gấp", at((a1, window.bounds[1] + 2)), y0 + 7), ("dây", at((window.bounds[2] - 3, (gy0 + gy1) / 2)), y0 + 21),
                           (f"keo {int(gx1 - gx0 + 0.5)} × {int(gy1 - gy0 + 0.5)}", (wet.bounds[2], wet.bounds[3] - 1), y1 - 1)):
        since = len(page.notes)
        page.say(right, y, words)
        page.block(since)
        page.line([spot, (right - 1.2, y - 2)], 0.25, "#1b1b1b")


def plays(sheet, b, play):
    """The shut box cut from left to right, as levels.py folds it, with the measured room."""
    page = sheet.page
    x0, y0 = 8, 185
    sheet.head(x0, y0 + 6, "Chỗ phải chạy tự do (mm)")
    parts, *_ = L.section(b.built, 0)
    k = 0.5
    at = lambda x, z: (x0 + 4 + x * k, y0 + 76 - z * k)
    for name, shape in parts.items():
        if shape.is_empty:
            continue
        ring = list(shape.exterior.coords)
        page.fill([at(*p) for p in ring], TEA if name.startswith("sachet") else "#ffffff",
                  CUT if name.startswith(("left-", "right-", "glue-ribbon")) else PINE, 0.2)
    rows = [("Nắp quanh thân, mỗi bên", "lid over body"), ("Nắp phủ xuống thân", "overlap"), ("Hở trên chồng", "free above the stack"),
            ("Nắp được nghiêng", "lid may lean"), ("Bậc cách trước, sau", "strip to front and back wall"),
            ("Mép gói cách vách", "sachet ends to front and back wall"), ("Bậc qua tai góc", "steps past the corner flaps")]
    sheet.text(x0 + 68, y0 + 18, [f"{words}: {sheet.play(claim, play[claim])}" for words, claim in rows], 122, step=9.6)


def trays(sheet, b, corners, cell):
    """Step 1: body and lid alike, the end walls still leaning out so that their flaps are seen."""
    room = sheet.step(1, "Ép tai góc vào hông thân, nắp", cell, corners)
    x0, y0, x1, y1 = room
    hatch = {j[0]: sheet.glue_area(j)[0] for j in corners}
    for who, x_from, x_to, turn in (("body", x0, (x0 + x1) / 2 - 3, None), ("lid", (x0 + x1) / 2 + 3, x1, lambda v: (v[0], -v[1], -v[2]))):
        folds = dict(b.packs(0)[who]["folds"])
        folds |= {f"{who}-front": 50, f"{who}-back": 50}
        parts = b.part(who, 0, folds=folds)
        if turn:
            parts = moved(parts, turn=turn)
        push = [[(-52, 6, 66), (-14, 14, 66)]] if who == "body" else []
        sheet.draw(1, (x_from, y0, x_to, y1 - 11), parts, -24, 52, hatch={k: v for k, v in hatch.items() if k.startswith(f"{who}:")}, arrows=push)
        since = len(sheet.page.notes)
        sheet.page.say((x_from + x_to) / 2, y1 - 1, "thân" if who == "body" else "nắp", "middle")
        sheet.page.block(since)
