"""One sheet an owner can approve from: the flat artwork on its dieline, the folded pack from the same file, and the numbers."""
from xml.sax.saxutils import escape

from design_os_brand import artwork, colour, dieline, folded, mark, poses, record as rec, svg, typeface
from design_os_brand.compose import find_surface, hex_of

WIDE, EDGE = 420, 14
INK, QUIET, LINE, BAD, GOOD, WAIT = "#1c211e", "#5a635d", "#d3d9d5", "#b3141c", "#1d6b43", "#8a5200"
CUT, FOLD, TEAR = "#d6007f", "#007fb8", "#c2570c"
SWATCH = 34
WORDS = {
    "vi": {"pass": "Đạt mọi phép kiểm", "fail": "chỗ phải sửa", "cut": "đường cắt", "fold": "đường gấp", "tear": "đường xé",
           "colours": "Màu: màn hình | bản in", "numbers": "Sát giới hạn nhất", "text": "Chữ nhỏ nhất", "net": "Chữ khối lượng tịnh", "tone": "Tương phản thấp nhất",
           "part": "Nét mảnh nhất của logo", "gap": "Khe hẹp nhất của logo", "ink": "Tổng mực cao nhất", "shift": "Lệch màu lớn nhất",
           "blank": "Đạt phép kiểm, còn {} ô trống", "least": "tối thiểu", "most": "tối đa", "note": "Bản xem thử, chưa phải bản in thử của nhà in.", "unknown": "chưa đo được",
           "spot": "mực pha", "off": "lệch", "mark": "Logo ở cỡ in trên bao bì"},
    "en": {"pass": "All checks pass", "fail": "to fix", "cut": "cut line", "fold": "fold line", "tear": "tear line",
           "colours": "Colour: screen | print", "numbers": "Closest to the limit", "text": "Smallest text", "net": "Letters of the net quantity", "tone": "Lowest contrast",
           "part": "Thinnest part of the mark", "gap": "Narrowest gap in the mark", "ink": "Most ink in one place", "shift": "Largest colour shift",
           "blank": "Checks pass, {} blank(s) to fill", "least": "at least", "most": "at most", "note": "A proof for review. The printer's own proof is still needed.", "unknown": "not measured",
           "spot": "spot ink", "off": "shift", "mark": "The mark at its size on the pack"},
}


class _Sheet:
    """Text is drawn as outlines from the brand's own small-text font, so no letter can go missing on another machine."""

    def __init__(self, font, numbers):
        self.font, self.numbers, self.parts = font, numbers, []

    def say(self, x, y, size, text, fill=INK, align=0.0):
        line = typeface.outline(self.font, text, size)
        self.parts.append(f'<path d="{line.d}" transform="translate({x - line.width * align:.3f} {y:.3f})" fill="{fill}">'
                          f'<title>{escape(text)}</title></path>')
        return line.width

    def number(self, value, digits=2):
        text = f"{value:.{digits}f}".rstrip("0").rstrip(".") if digits else f"{value:.0f}"
        return text.replace(".", ",") if self.numbers == "vi" else text

    def add(self, text):
        self.parts.append(text)


def make(folder, surface_id):
    path = rec.inside(folder, f"proof/{surface_id}.svg")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(build(folder, surface_id), encoding="utf-8")
    return path


def build(folder, surface_id):
    data = rec.load(folder)
    surface = find_surface(data, surface_id)
    language = "vi" if data["identity"]["languages"][0] == "vi" else "en"
    words = WORDS[language]
    sheet = _Sheet(rec.inside(folder, data["type"][-1]["file"]), language)
    results = {"mark": mark.audit(folder), "colour": colour.proof(folder), "artwork": artwork.check(folder, surface_id)}
    shared = [f for f in results["colour"]["findings"] if "surface" not in f] + typeface.check(folder)["findings"]
    rows = {name: next(r for r in result["surfaces"] if r["surface"] == surface_id) for name, result in results.items()}
    found = [f for f in results["artwork"]["findings"] if f["surface"] == surface_id]
    open_ones = [*shared, *rows["mark"]["findings"], *[f for f in results["colour"]["findings"] if f.get("surface") == surface_id], *found]
    art = artwork.load(folder, surface)
    source = rec.inside(folder, surface["artwork"]).read_text(encoding="utf-8")
    _head(sheet, data, surface, words, open_ones, rows["colour"]["state"] == "measured", len(rows["artwork"].get("blanks", [])))
    left, top, right, bottom = art.box.blank.bounds
    split = 222 if right - left < 2 * (bottom - top) else 276
    foot = max(_flat(sheet, art, found, words, split - 26), _folded(sheet, folder, surface, art, split))
    shown = len(colour.printed(data, surface)) * SWATCH
    beside = shown + 16 + surface["mark_width_mm"] < 222 - EDGE
    at = (EDGE + shown + 16, foot + 12) if beside else (split, foot + 12)
    drop = _mark(sheet, folder, data, surface, words, at)
    row = foot + 12 if beside else drop + 12
    _colours(sheet, colour.printed(data, surface), rows["colour"], words, row)
    high = max(row + 40, drop, _numbers(sheet, data, rows, words, row)) + EDGE
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDE} {high:.1f}" width="{WIDE}mm" height="{high:.1f}mm">'
            f'<defs><g id="art">{_inner(source)}</g></defs><rect width="{WIDE}" height="{high:.1f}" fill="#ffffff"/>{"".join(sheet.parts)}</svg>\n')


def _head(sheet, data, surface, words, open_ones, measured, blank):
    size = surface["dieline"]["size_mm"]
    sheet.say(EDGE, 21, 7.6, data["identity"]["name"])
    about = [surface["object"], " × ".join(sheet.number(size[k]) for k in ("width", "depth", "height") if k in size) + " mm"]
    about += [surface["stock"]] if "stock" in surface else []
    about += [surface["press"]["condition"]] if "press" in surface else []
    sheet.say(EDGE, 28, 3.4, "   ".join(about), QUIET)
    fine = not open_ones and measured
    verdict = words["pass"] if fine else f"{len(open_ones)} {words['fail']}" if open_ones else words["unknown"]
    waits = fine and blank
    sheet.say(WIDE - EDGE, 21, 5.4, words["blank"].format(blank) if waits else verdict, WAIT if waits else GOOD if fine else BAD, 1)
    sheet.say(WIDE - EDGE, 28, 3.4, words["note"], QUIET, 1)
    sheet.add(f'<path d="M{EDGE} 33H{WIDE - EDGE}" stroke="{LINE}" stroke-width="0.3"/>')


def _flat(sheet, art, found, words, wide):
    left, top, right, bottom = art.box.blank.bounds
    k = min(wide / (right - left + 6), 180 / (bottom - top + 6))
    x, y = EDGE - (left - 3) * k, 40 - (top - 3) * k
    shown = [row for row in ((art.box.cuts, CUT, "", "cut"), (art.box.folds, FOLD, ' stroke-dasharray="1.6 1"', "fold"),
                             (art.box.tears, TEAR, ' stroke-dasharray="0.8 0.8"', "tear")) if not row[0].is_empty]
    lines = "".join(f'<path d="{_strokes(lines)}" stroke="#ffffff" stroke-opacity="0.7" stroke-width="{0.6 / k:.3f}"/>'
                    f'<path d="{_strokes(lines)}" stroke="{ink}" stroke-width="{0.25 / k:.3f}"{dash}/>'
                    for lines, ink, dash, _ in shown)
    sheet.add(f'<g transform="translate({x:.3f} {y:.3f}) scale({k:.5f})"><use href="#art"/><g fill="none">{lines}</g></g>')
    foot = 40 + (bottom - top + 6) * k + 4
    at = EDGE
    for _, ink, dash, name in shown:
        sheet.add(f'<path d="M{at:.3f} {foot - 1}h8" stroke="{ink}" stroke-width="0.4"{dash}/>')
        at += sheet.say(at + 10, foot, 3, words[name], QUIET) + 16
    panels = list(dict.fromkeys(f.get("panel") for f in found if f.get("panel") in art.box.panels))
    for panel in panels:
        kinds = [f for f in found if f.get("panel") == panel]
        a, b, c, d = art.box.panels[panel].bounds
        sheet.add(f'<rect x="{x + a * k:.2f}" y="{y + b * k:.2f}" width="{(c - a) * k:.2f}" height="{(d - b) * k:.2f}" fill="none" '
                  f'stroke="{BAD}" stroke-width="0.8"/><circle cx="{x + a * k:.2f}" cy="{y + b * k:.2f}" r="3" fill="{BAD}"/>')
        sheet.say(x + a * k, y + b * k + 1.2, 3.4, str(len(kinds)), "#ffffff", 0.5)
    return foot


def _strokes(lines):
    return "".join("M" + "L".join(f"{px:.3f} {py:.3f}" for px, py in part.coords)
                   for part in getattr(lines, "geoms", [lines]) if not part.is_empty)


def _folded(sheet, folder, surface, art, start):
    """The pack from the same artwork: a box from two sides, or a label around a jar. Returns where it ends on the sheet."""
    views, room = _views(folder, surface, art), WIDE - EDGE - start
    if not views:
        return 0
    wide, high = sum(b[2] - b[0] for _, b in views) + 12 * (len(views) - 1), max(b[3] - b[1] for _, b in views)
    k = min(room / wide, 132 / high, 2)
    x = start + (room - wide * k) / 2
    for drawn, b in views:
        sheet.add(f'<g transform="translate({x - b[0] * k:.3f} {42 - b[1] * k:.3f}) scale({k:.5f})">{drawn}</g>')
        x += (b[2] - b[0] + 12) * k
    return 42 + high * k


def _views(folder, surface, art):
    """Drawings of the finished pack in millimetres, each with its bounds. They use the artwork through the id `art`."""
    cut = surface["dieline"]
    if "poses" in surface:
        drawing, wide, high = poses.row(folder, surface["poses"], drawn={surface["id"]: "art"})
        return [(drawing, (0, 0, wide, high))]
    if cut["style"] in dieline.BOXES:
        return [folded.view(art.box, cut["size_mm"], side) for side in ("front", "back")]
    return [folded.around(art.box, cut["around_mm"])] if "around_mm" in cut else []


def standing(folder, surface):
    """The finished pack alone, as an SVG with its width and height in millimetres. None for a form that has no folded view."""
    art = artwork.load(folder, surface)
    views, x, parts = _views(folder, surface, art), 0.0, []
    if not views:
        return None
    high = max(b[3] - b[1] for _, b in views)
    for drawn, b in views:
        parts.append(f'<g transform="translate({x - b[0]:.3f} {high - b[3]:.3f})">{drawn}</g>')
        x += b[2] - b[0] + 12
    source = rec.inside(folder, surface["artwork"]).read_text(encoding="utf-8")
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {x - 12:.3f} {high:.3f}"><defs><g id="art">{_inner(source)}</g></defs>'
            f'{"".join(parts)}</svg>\n', x - 12, high)


def _inner(source):
    return source[source.index(">", source.index("<svg")) + 1:source.rindex("</svg>")]


def _mark(sheet, folder, data, surface, words, at):
    """The form this surface uses, at the size it has on the pack, never enlarged."""
    drawing = rec.inside(folder, rec.mark_file(data, surface))
    text, (low, up, high, down) = drawing.read_text(encoding="utf-8"), _bounds(svg.read(drawing))
    k = surface["mark_width_mm"] / (high - low)
    sheet.say(at[0], at[1], 3, words["mark"], QUIET)
    sheet.add(f'<g transform="translate({at[0] - low * k:.3f} {at[1] + 5 - up * k:.3f}) scale({k:.5f})">'
              f'{_inner(text)}</g>')
    return at[1] + 5 + (down - up) * k


def _bounds(drawing):
    boxes = [s.area.bounds for s in drawing.shapes]
    return min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes)


def _colours(sheet, inked, row, words, top):
    wide = min(SWATCH, 200 / len(inked))
    sheet.say(EDGE, top, 3, words["colours"], QUIET)
    printed, top = {c["role"]: c for c in row["colours"]}, top + 3
    for n, one in enumerate(inked):
        x, seen, spot = EDGE + n * wide, printed.get(one["role"]), one.get("spot")
        half, screen = (wide - 4) / 2, hex_of(one["srgb"])
        right = screen if spot else hex_of(seen["printed_srgb"]) if seen else "#ffffff"
        sheet.add(f'<rect x="{x}" y="{top}" width="{half * 2}" height="20" fill="{screen}"/>'
                  f'<rect x="{x + half}" y="{top}" width="{half}" height="20" fill="{right}"/>'
                  f'<rect x="{x}" y="{top}" width="{half * 2}" height="20" fill="none" stroke="{LINE}" stroke-width="0.3"/>')
        sheet.say(x, top + 25.5, 3, one["name"])
        ink = spot or seen and " ".join(f"{k}{round(v)}" for k, v in zip("CMYK", seen["cmyk"])) or words["unknown"]
        sheet.say(x, top + 30, 2.7, words["spot"] if spot else ink, QUIET)
        if spot or seen:
            sheet.say(x, top + 34.2, 2.7, spot or f"{words['off']} {sheet.number(seen['difference'], 1)}", QUIET)


def _numbers(sheet, data, rows, words, top):
    """What came closest to its limit, one line each: the name, the measured number, the limit, and a bar between them."""
    near, tone, limit = rows["artwork"].get("closest"), rows["colour"], rows["mark"]["limits"]
    table = []
    if near and "net_mm" in near:
        table += [(words["net"], near["net_mm"], near["net_limit_mm"], "mm", 1)]
    if near and "text_pt" in near:
        table += [(words["text"], near["text_pt"], near["text_limit_pt"], "pt", 1), (words["tone"], near["contrast"], near["contrast_limit"], ": 1", 1)]
    table += [(words["part"], rows["mark"]["thinnest_part_mm"], limit["part"]["value"], "mm", 1)]
    if rows["mark"]["narrowest_gap_mm"] is not None:
        table += [(words["gap"], rows["mark"]["narrowest_gap_mm"], limit["gap"]["value"], "mm", 1)]
    mixed = [c for c in tone["colours"] if "spot" not in c and c["total_ink"]]
    if mixed:
        table += [(words["ink"], max(c["total_ink"] for c in mixed), tone["limits"]["total_ink"]["value"], "%", -1),
                  (words["shift"], max(c["difference"] for c in mixed), tone["limits"]["colour_difference"]["value"], "", -1)]
    table.sort(key=lambda row: row[1] / row[2] if row[4] > 0 else row[2] / row[1] if row[1] else 99)  # the closest one first
    sheet.say(222, top, 3, words["numbers"], QUIET)
    for n, (name, value, bound, unit, way) in enumerate(table):
        y = top + 7 + n * 7.6
        fine = value >= bound - 0.005 if way > 0 else value <= bound
        sheet.say(222, y, 3.4, name)
        sheet.say(334, y, 3.4, f"{sheet.number(value)}{'' if unit == '%' else ' '}{unit}".strip(), INK if fine else BAD, 1)
        sheet.say(338, y, 3.4, f"{words['least' if way > 0 else 'most']} {sheet.number(bound)}", QUIET)
        share = min(value / bound / 3, 1) if way > 0 else min(value / bound / 1.5, 1)
        mark_at = 1 / 3 if way > 0 else 1 / 1.5
        sheet.add(f'<rect x="372" y="{y - 2.1:.2f}" width="34" height="1.6" fill="{LINE}"/><rect x="372" y="{y - 2.1:.2f}" '
                  f'width="{34 * share:.2f}" height="1.6" fill="{GOOD if fine else BAD}"/><path d="M{372 + 34 * mark_at:.2f} {y - 3.6:.2f}v4.6" '
                  f'stroke="{INK}" stroke-width="0.5"/>')
    return top + 7 + (len(table) - 1) * 7.6
