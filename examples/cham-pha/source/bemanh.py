"""Bẻ mảnh: the hang card, the printed film over eight dishes and the drawing of the formed tray.

    python source/bemanh.py 24            writes bemanh24/ and the surfaces slab24-card and slab24-film
    python source/bemanh.py 24 --prove    plants one fault per check and shows that each is caught
"""
import math
import re
import sys

from shapely import affinity
from shapely.geometry import LineString, Point, box
from shapely.ops import unary_union

import slab
from design_os_brand import typeface
from sheet import BRAND, INK, MARK_TALL, RED, WHITE, Items, checked, dieline, path_of, proven, record, save, scene, surface

KINDS = {                                       # pieces printed solid red, and what differs with the chilli share
    24: {"reds": (7, 4), "salt": 62, "energy": 134, "protein": 3, "carbs": 23, "fat": 4, "sodium": "24 400"},
    36: {"reds": (7, 4, 1), "salt": 50, "energy": 150, "protein": 4, "carbs": 26, "fat": 5, "sodium": "19 700"},
}
MARK_AT, MARK_WIDE = (-33, 66.3), 68
NAME_SIZE, AMOUNT_SIZE, SHARE_SIZE = 14.6, 12.2, 14.4      # card and film are one pack: the goods name is the largest required text on both
CARD_LINE = (slab.CARD[0], slab.CARD[-1])      # where the card ends and the first pieces break from it


def dashes(a, b, inside, wide=0.4):
    line = LineString([a, b]).intersection(inside)
    out, at = [], 0.0
    while at < line.length:
        out.append(LineString([line.interpolate(at), line.interpolate(min(at + 1.6, line.length))]).buffer(wide / 2, cap_style="flat"))
        at += 3.0
    return unary_union(out)


def flip(x0, y0, mirrored=False):
    """design mm to sheet mm; the sheet has y down, the back of the card is seen from behind"""
    return lambda g: affinity.affine_transform(g, [-1 if mirrored else 1, 0, 0, -1, x0, y0])


def card(pct, folder):
    kind = KINDS[pct]
    outline = slab.blunt(slab.CARDG)
    left, low, right, top = outline.bounds
    front, back = flip(8 - left, 8 + top), flip(8 + right - left + 12 + right, 8 + top, True)
    hole = slab.hole()
    panels = {"card-front": front(outline.difference(hole)), "card-back": back(outline.difference(hole))}
    size, width, height, faces = dieline(folder / f"slab{pct}-card-dieline.svg", panels)
    items = Items(faces)

    def at(panel, move, x, y):
        p = move(Point(x, y))
        return panel, round(p.x, 3), round(p.y, 3)
    items.mark(*at("card-front", front, *MARK_AT), MARK_WIDE)
    items.words(*at("card-front", front, MARK_AT[0] + MARK_WIDE / 2 + 5.6, 60.2), NAME_SIZE, "Muối ớt giã", label="product-name")
    items.words(*at("card-front", front, MARK_AT[0] - MARK_WIDE / 2, 36.2), AMOUNT_SIZE, "8 mảnh × 15 g = 120 g", label="net-quantity")

    def column(x, y, blocks):
        """x is given as seen on the back, from its middle"""
        for label, lines in blocks:
            more = {"label": label} if label else {}
            items.words(*at("card-back", back, -x, y), 2.6, lines, "stone", "label", leading=1.35, **more)
            y -= 2.6 * 1.35 * len(lines) + 1.0
    column(-76, 76, [("ingredients", [f"Thành phần: muối {kind['salt']}%, ớt {pct}%,", "đường 8%, tỏi 6%"]),
                     ("storage", ["Bảo quản: nơi khô mát, mảnh đã bóc", "thì dùng hết trong một lần"]),
                     ("warnings", ["Cảnh báo: rất mặn và cay, có tỏi"]),
                     ("made-on", ["Ngày sản xuất: in trên thẻ"]),
                     ("best-before", ["Hạn sử dụng: 12 tháng kể từ ngày sản xuất"])])
    column(8, 76, [("responsible", ["Bếp Chấm Phá (tên giả định)", "2 đường Ví Dụ, phường Mẫu, Việt Nam"]),
                   ("origin", ["Sản xuất tại Việt Nam"]),
                   ("nutrition", ["Trong 100 g (số liệu giả định): năng lượng", f"{kind['energy']} kcal, chất đạm {kind['protein']} g, carbohydrat {kind['carbs']} g,",
                                  f"đường tổng số 11 g, chất béo {kind['fat']} g,", f"natri {kind['sodium']} mg"]),
                   (None, ["Mẫu thử của design-os-brand, không phải hàng bán"])])
    entry = surface(f"slab{pct}-card", folder, f"Thẻ treo Bẻ mảnh {pct}%: mặt trước và mặt sau", size, MARK_WIDE,
                    label={"market": "VN", "goods": "food", "net_amount": 120, "net_unit": "g", "nutrition": "shown", "units": {"count": 8, "each": 15}})
    record(entry, {"floods": [{"panels": list(faces), "colour": "paper"}], "items": items.list})
    return {"front": [8 - left, 8 + top], "back_x": 8 + right - left + 12 + right, "outline": slab.ring(outline), "hole": slab.ring(hole), "outline_hinge": CARD_LINE}


def film(pct, folder):
    reds = KINDS[pct]["reds"]
    cells = [slab.blunt(c) for c in slab.CELLS]
    left, low, right, top = unary_union(cells).bounds
    move = flip(8 - left, 8 + top + 24)
    panels = {f"film-{i + 1}": move(c) for i, c in enumerate(cells)}
    panels["job-tag"] = box(8, 8, 62, 26)
    size, width, height, faces = dieline(folder / f"slab{pct}-film-dieline.svg", panels)
    under, items = [(faces["job-tag"], WHITE)], Items(faces)
    for i, cell in enumerate(cells):
        red = i in reds
        a, b = slab.seal_line(i)
        if red:
            under += [(move(cell), WHITE), (move(slab.rounded(cell.buffer(-slab.BARE, join_style=2), 1.6)), RED)]
        else:
            under.append((move(cell.difference(slab.FIT[i]["well"])), WHITE))
        under.append((move(dashes(a, b, cell.buffer(-2.0))), WHITE if red else INK))
        f = slab.FIT[i]
        k = f["tablen"] - 4.4
        p = move(Point(f["tip"][0] + f["dirn"][0] * k, f["tip"][1] + f["dirn"][1] * k - 2.5))
        items.words(f"film-{i + 1}", p.x, p.y, 7, str(i + 1), "paper" if red else "stone", align="middle")
    q = move(slab.number_place(reds[0], reds))
    items.words(f"film-{reds[0] + 1}", q.x + 0.2, q.y - 0.32, SHARE_SIZE, f"{pct}%", "paper", align="middle")
    items.words(f"film-{reds[0] + 1}", q.x + 0.2, q.y + 9.56, SHARE_SIZE * 0.743, "ớt", "paper", align="middle")
    items.mark("job-tag", 8 + 4 + 15, 17, 30)
    items.words("job-tag", 44, 19.5, 4.2, f"{pct}%", "stone")
    behind = scene(folder, f"slab{pct}-film-print.svg", under, faces, width, height)
    record(surface(f"slab{pct}-film", folder, f"Màng in Bẻ mảnh {pct}%: dán trên tám khay", size, 30, material="adhesive-label", process="gravure"),
           {"scenes": [behind], "items": items.list})
    printed = unary_union([g for g, _ in under])
    save(folder / f"slab{pct}-film-white-plate.svg", f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width:g} {height:g}" width="{width:g}mm" height="{height:g}mm">'
                                                      f'<path d="{path_of(printed)}" fill="#000000" fill-rule="evenodd"/></svg>\n')
    return {"offset": [8 - left, 8 + top + 24], "windows": [i for i in range(8) if i not in reds]}


def text(x, y, words, size=3.2, anchor="start", fill=INK):
    words = re.sub(r"(\d)\.(\d)", r"\1,\2", words)
    line = typeface.outline(BRAND / "fonts/BricolageGrotesque-Regular.ttf", words, size)
    shift = {"start": 0, "middle": line.width / 2, "end": line.width}[anchor]
    return f'<path transform="translate({x - shift:.2f} {y:.2f})" d="{line.d}" fill="{fill}"/>'


def tray_drawing(folder):
    """plan of the formed tray with the depth of each dish, the snap lines, and a section through one dish"""
    move = flip(120, 135)

    def draw(g, w=0.25, dash="", colour=INK, fill="none"):
        extra = f' stroke-dasharray="{dash}"' if dash else ""
        return f'<path d="{path_of(move(g))}" fill="{fill}" stroke="{colour}" stroke-width="{w}"{extra}/>'
    out = [draw(slab.blunt(slab.CARDG), 0.25, "4 2", "#888888")]
    for i, f in enumerate(slab.FIT):
        t = slab.tray_outline(i)
        out += [draw(t, 0.5), draw(t.buffer(-slab.BEND, join_style=2), 0.15, colour="#888888"), draw(f["well"], 0.35), draw(slab.floor(f["well"], f["depth"]), 0.15, "1.2 1")]
        p = move(f["well"].representative_point())
        out += [text(p.x, p.y - 1, f"{i + 1}", 5, "middle"), text(p.x, p.y + 4.5, f"sâu {f['depth']:.1f}", 3.2, "middle"),
                text(p.x, p.y + 8.8, f"đáy {slab.floor(f['well'], f['depth']).area / 100:.1f} cm²", 2.6, "middle")]
    for i, a in enumerate(slab.CELLS):
        for other in [*slab.CELLS[i + 1:], slab.CARDG]:
            shared = a.buffer(0.05).intersection(other.boundary)
            for part in getattr(shared, "geoms", [shared]):
                if part.length > 4:
                    c = [move(Point(q)) for q in part.coords]
                    out.append(f'<path d="M{"L".join(f"{q.x:.2f} {q.y:.2f}" for q in c)}" fill="none" stroke="{RED}" stroke-width="0.6" stroke-dasharray="3 1.5"/>')
    d = max(f["depth"] for f in slab.FIT)
    sx, sy, k = 250, 90, 2.2                   # section, 2.2 to 1: flange, turned edge, wall at 8 degrees, floor
    in_ = d * slab.DRAFT
    pts = [(-slab.SEAL - slab.BEND, slab.RIMD), (-slab.SEAL, 0), (0, 0), (in_, d), (40 - in_, d), (40, 0), (40 + slab.SEAL, 0), (40 + slab.SEAL + slab.BEND, slab.RIMD)]
    out.append(f'<path d="M{"L".join(f"{sx + x * k:.2f} {sy + y * k:.2f}" for x, y in pts)}" fill="none" stroke="{INK}" stroke-width="0.8"/>')
    out.append(f'<path d="M{sx - 2 * k} {sy - 1.4}H{sx + 42 * k}" stroke="{RED}" stroke-width="0.8"/>')
    out += [text(sx - 17, sy - 9, "Mặt cắt khay sâu nhất, tỉ lệ 2,2 : 1", 4), text(sx + 44, sy - 4, "màng in, hàn quanh miệng khay", 3, "middle", RED),
            text(sx - 17, sy + d * k + 9, f"sâu {d:.1f} mm; thành nghiêng 8°", 3.2),
            text(sx - 17, sy + d * k + 14, f"mép gập xuống {slab.RIMD} mm trên dải rộng {slab.BEND} mm", 3.2),
            text(sx - 17, sy + d * k + 19, f"viền {slab.SEAL} mm: 1,5 mm trần, 4 mm hàn", 3.2),
            text(8, 12, "Khay định hình, nhìn từ trên; mm. Đường đỏ đứt: khía bẻ, sâu nửa bề dày tấm.", 4),
            text(8, 18, "Đường xám đứt: thẻ treo, dải khay 12 mm chạy lên sau thẻ. Tấm rPET 0,6 mm (giả định, xưởng ép nhiệt xác nhận).", 3.2),
            text(8, 23.5, "Dưới đầu mỗi tai, khay lùi vào 6,5 mm để màng thò ra một mình. Góc bo 2,6 mm.", 3.2)]
    save(folder / "tray.svg", '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 370 270" width="370mm" height="270mm"><path d="M0 0H370V270H0Z" fill="#ffffff"/>' + "".join(out) + "</svg>\n")


def geometry(pct, folder, card_at, film_at):
    """the shapes the studio builds the object from, in design mm"""
    cells = []
    for i, f in enumerate(slab.FIT):
        cells.append({"red": i in KINDS[pct]["reds"], "film": slab.ring(slab.blunt(slab.CELLS[i])), "tray": slab.ring(slab.tray_outline(i)),
                      "well": slab.ring(f["well"]), "floor": slab.ring(slab.floor(f["well"], f["depth"])), "depth": round(f["depth"], 3),
                      "tip": f["tip"], "dirn": f["dirn"], "tablen": f["tablen"], "seal": slab.seal_line(i)})
    save(folder / "geometry.json", {"cells": cells, "card": card_at, "film": film_at, "share": pct / 100})


def prove(pct):
    reds = KINDS[pct]["reds"]
    holds = lambda i, depth: slab.volume(slab.FIT[i]["well"], depth) >= slab.VOL * 0.999
    ordered = lambda depths: all(a[1] >= b[1] for a, b in zip(sorted(depths), sorted(depths)[1:]))
    pairs = [(f["well"].area, f["depth"]) for f in slab.FIT]
    def tiled(cells):
        parts = [*cells, slab.CARDG]
        covered = unary_union([c.buffer(0.02) for c in parts])
        overlap = sum(a.intersection(b).area for i, a in enumerate(parts) for b in parts[i + 1:])
        outside = covered.symmetric_difference(slab.WHOLE).area
        return outside < 60 and overlap < 10          # the drawn corners are rounded to 0.1 mm
    proud = lambda cut: min(slab.blunt(slab.CELLS[i]).difference(slab.blunt(slab.CELLS[i]).intersection(slab.beyond(f["tip"], f["dirn"], f["tablen"] - slab.tab_length(i) + cut)))
                            .distance(slab.beyond(f["tip"], f["dirn"], f["tablen"] - slab.tab_length(i) + cut)) == 0 and cut for i, f in enumerate(slab.FIT))
    swapped = [(pairs[0][0], pairs[-1][1]), *pairs[1:-1], (pairs[-1][0], pairs[0][1])]
    moved = [affinity.translate(slab.CELLS[0], 6, 0), *slab.CELLS[1:]]
    return proven([
        ("every dish holds 15 g at 85 % full", all(holds(i, f["depth"]) for i, f in enumerate(slab.FIT)), all(holds(i, f["depth"] - 1) for i, f in enumerate(slab.FIT))),
        ("solid red pieces x 12 is the number printed", len(reds) * 12 == pct, (len(reds) - 1) * 12 == pct),
        ("the goods name is larger than the amount and the chilli share", NAME_SIZE > max(AMOUNT_SIZE, SHARE_SIZE), NAME_SIZE > max(AMOUNT_SIZE, 17.5)),
        ("a larger well is never deeper", ordered(pairs), ordered(swapped)),
        ("card and eight pieces tile the chip", tiled(slab.CELLS), tiled(moved)),
        ("the film tab stands 6 mm or more past the tray", proud(slab.LIFT) >= 6, proud(0.0) >= 6),
    ])


def main(pct):
    folder = BRAND / f"bemanh{pct}"
    card_at = card(pct, folder)
    film_at = film(pct, folder)
    tray_drawing(folder)
    geometry(pct, folder, card_at, film_at)
    print("depths", [round(f["depth"], 1) for f in slab.FIT])
    checked(f"slab{pct}-card", f"slab{pct}-film")


if __name__ == "__main__":
    chilli = int(sys.argv[1]) if len(sys.argv) > 1 else 24
    if "--prove" in sys.argv:
        raise SystemExit(0 if prove(chilli) else 1)
    main(chilli)
