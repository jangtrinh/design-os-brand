"""One sheet an owner can approve from: the flat artwork on its dieline, the folded pack from the same file, and the numbers."""
from xml.sax.saxutils import escape

from design_os_brand import artwork, colour, dieline, folded, mark, record as rec, svg, typeface
from design_os_brand.compose import find_surface, hex_of

WIDE, HIGH, EDGE = 420, 297, 14
INK, QUIET, LINE, BAD, GOOD = "#1c211e", "#5a635d", "#d3d9d5", "#b3141c", "#1d6b43"
CUT, FOLD = "#d6007f", "#007fb8"
WORDS = {
    "vi": {"pass": "Đạt mọi phép kiểm", "fail": "chỗ phải sửa", "cut": "đường cắt", "fold": "đường gấp",
           "colours": "Màu: màn hình | bản in", "numbers": "Sát giới hạn nhất", "text": "Chữ nhỏ nhất", "tone": "Tương phản thấp nhất",
           "part": "Nét mảnh nhất của logo", "gap": "Khe hẹp nhất của logo", "ink": "Tổng mực cao nhất", "shift": "Lệch màu lớn nhất",
           "least": "tối thiểu", "most": "tối đa", "note": "Bản xem thử, chưa phải bản in thử của nhà in.", "unknown": "chưa đo được",
           "spot": "mực pha", "off": "lệch", "mark": "Logo ở cỡ in trên bao bì"},
    "en": {"pass": "All checks pass", "fail": "to fix", "cut": "cut line", "fold": "fold line",
           "colours": "Colour: screen | print", "numbers": "Closest to the limit", "text": "Smallest text", "tone": "Lowest contrast",
           "part": "Thinnest part of the mark", "gap": "Narrowest gap in the mark", "ink": "Most ink in one place", "shift": "Largest colour shift",
           "least": "at least", "most": "at most", "note": "A proof for review. The printer's own proof is still needed.", "unknown": "not measured",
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
    data = rec.load(folder)
    surface = find_surface(data, surface_id)
    language = "vi" if data["identity"]["languages"][0] == "vi" else "en"
    words = WORDS[language]
    sheet = _Sheet(rec.inside(folder, data["type"][-1]["file"]), language)
    results = {"mark": mark.audit(folder), "colour": colour.proof(folder), "artwork": artwork.check(folder)}
    shared = [f for f in results["colour"]["findings"] if "surface" not in f] + typeface.check(folder)["findings"]
    rows = {name: next(r for r in result["surfaces"] if r["surface"] == surface_id) for name, result in results.items()}
    found = [f for f in results["artwork"]["findings"] if f["surface"] == surface_id]
    open_ones = [*shared, *rows["mark"]["findings"], *[f for f in results["colour"]["findings"] if f.get("surface") == surface_id], *found]
    art = artwork.load(folder, surface)
    source = rec.inside(folder, surface["artwork"]).read_text(encoding="utf-8")
    _head(sheet, data, surface, words, open_ones, rows["colour"]["state"] == "measured")
    _flat(sheet, art, found, words)
    _folded(sheet, folder, data, surface, art, words)
    _colours(sheet, data, rows["colour"], words)
    _numbers(sheet, rows, words)
    body = source[source.index(">", source.index("<svg")) + 1:source.rindex("</svg>")]
    text = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDE} {HIGH}" width="{WIDE}mm" height="{HIGH}mm">'
            f'<defs><g id="art">{body}</g></defs><rect width="{WIDE}" height="{HIGH}" fill="#ffffff"/>{"".join(sheet.parts)}</svg>\n')
    path = rec.inside(folder, f"proof/{surface_id}.svg")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def _head(sheet, data, surface, words, open_ones, measured):
    size = surface["dieline"]["size_mm"]
    sheet.say(EDGE, 21, 7.6, data["identity"]["name"])
    about = [surface["object"], " × ".join(sheet.number(size[k]) for k in ("width", "depth", "height") if k in size) + " mm"]
    if "press" in surface:
        about.append(surface["press"]["condition"])
    sheet.say(EDGE, 28, 3.4, "   ".join(about), QUIET)
    fine = not open_ones and measured
    verdict = words["pass"] if fine else f"{len(open_ones)} {words['fail']}" if open_ones else words["unknown"]
    sheet.say(WIDE - EDGE, 21, 5.4, verdict, GOOD if fine else BAD, 1)
    sheet.say(WIDE - EDGE, 28, 3.4, words["note"], QUIET, 1)
    sheet.add(f'<path d="M{EDGE} 33H{WIDE - EDGE}" stroke="{LINE}" stroke-width="0.3"/>')


def _flat(sheet, art, found, words):
    left, top, right, bottom = art.box.blank.bounds
    k = min(196 / (right - left), 172 / (bottom - top))
    x, y = EDGE - (left - 3) * k, 40 - (top - 3) * k
    lines = "".join(f'<path d="{_strokes(lines)}" stroke="#ffffff" stroke-opacity="0.7" stroke-width="{0.6 / k:.3f}"/>'
                    f'<path d="{_strokes(lines)}" stroke="{ink}" stroke-width="{0.25 / k:.3f}"{dash}/>'
                    for lines, ink, dash in ((art.box.cuts, CUT, ""), (art.box.folds, FOLD, ' stroke-dasharray="1.6 1"')))
    sheet.add(f'<g transform="translate({x:.3f} {y:.3f}) scale({k:.5f})"><use href="#art"/><g fill="none">{lines}</g></g>')
    foot = 40 + (bottom - top + 6) * k + 4
    sheet.add(f'<path d="M{EDGE} {foot - 1}h8" stroke="{CUT}" stroke-width="0.4"/>')
    wide = sheet.say(EDGE + 10, foot, 3, words["cut"], QUIET)
    if not art.box.folds.is_empty:
        sheet.add(f'<path d="M{EDGE + wide + 16} {foot - 1}h8" stroke="{FOLD}" stroke-width="0.4" stroke-dasharray="1.6 1"/>')
        sheet.say(EDGE + wide + 26, foot, 3, words["fold"], QUIET)
    panels = list(dict.fromkeys(f.get("panel") for f in found if f.get("panel") in art.box.panels))
    for panel in panels:
        kinds = [f for f in found if f.get("panel") == panel]
        a, b, c, d = art.box.panels[panel].bounds
        sheet.add(f'<rect x="{x + a * k:.2f}" y="{y + b * k:.2f}" width="{(c - a) * k:.2f}" height="{(d - b) * k:.2f}" fill="none" '
                  f'stroke="{BAD}" stroke-width="0.8"/><circle cx="{x + a * k:.2f}" cy="{y + b * k:.2f}" r="3" fill="{BAD}"/>')
        sheet.say(x + a * k, y + b * k + 1.2, 3.4, str(len(kinds)), "#ffffff", 0.5)


def _strokes(lines):
    return "".join("M" + "L".join(f"{px:.3f} {py:.3f}" for px, py in part.coords)
                   for part in getattr(lines, "geoms", [lines]) if not part.is_empty)


def _folded(sheet, folder, data, surface, art, words):
    size, start, room = surface["dieline"]["size_mm"], 222, WIDE - EDGE - 222
    if surface["dieline"]["style"] in dieline.BOXES:
        views = [folded.view(art.box, size, side) for side in ("front", "back")]
    elif "around_mm" in surface["dieline"]:
        views = [folded.around(art.box, surface["dieline"]["around_mm"])]
    else:
        views = []
    wide = sum(b[2] - b[0] for _, b in views) + 12 * (len(views) - 1)
    if views:
        k = min(room / wide, 132 / max(b[3] - b[1] for _, b in views), 1.6)
        x = start + (room - wide * k) / 2
        for drawn, b in views:
            sheet.add(f'<g transform="translate({x - b[0] * k:.3f} {42 - b[1] * k:.3f}) scale({k:.5f})">{drawn}</g>')
            x += (b[2] - b[0] + 12) * k
    shapes = svg.read(rec.inside(folder, data["mark"]["master"]))
    text = rec.inside(folder, data["mark"]["master"]).read_text(encoding="utf-8")
    inner = text[text.index(">", text.index("<svg")) + 1:text.rindex("</svg>")]
    low, up, high, down = _bounds(shapes)
    k = min(surface["mark_width_mm"] / (high - low), room / (high - low), 24 / (down - up))
    sheet.say(start, 189, 3, words["mark"], QUIET)
    sheet.add(f'<g transform="translate({start - low * k:.3f} {194 - up * k:.3f}) scale({k:.5f})">{inner}</g>')


def _bounds(drawing):
    boxes = [s.area.bounds for s in drawing.shapes]
    return min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes)


def _colours(sheet, data, row, words):
    top, count = 238, len(data["colours"])
    wide = min(34, 196 / count)
    sheet.say(EDGE, top - 3, 3, words["colours"], QUIET)
    printed = {c["role"]: c for c in row["colours"]}
    for n, one in enumerate(data["colours"]):
        x, seen = EDGE + n * wide, printed.get(one["role"])
        half = (wide - 4) / 2
        right = hex_of(seen["printed_srgb"]) if seen else "#ffffff"
        sheet.add(f'<rect x="{x}" y="{top}" width="{half}" height="20" fill="{hex_of(one["srgb"])}"/>'
                  f'<rect x="{x + half}" y="{top}" width="{half}" height="20" fill="{right}"/>'
                  f'<rect x="{x}" y="{top}" width="{half * 2}" height="20" fill="none" stroke="{LINE}" stroke-width="0.3"/>')
        sheet.say(x, top + 25.5, 3, one["name"])
        ink = one.get("spot") and f"{words['spot']} {one['spot']}" or seen and " ".join(f"{k}{round(v)}" for k, v in zip("CMYK", seen["cmyk"])) or words["unknown"]
        sheet.say(x, top + 30, 2.7, ink, QUIET)
        if seen:
            sheet.say(x, top + 34.2, 2.7, f"{words['off']} {sheet.number(seen['difference'], 1)}", QUIET)


def _numbers(sheet, rows, words):
    """What came closest to its limit, one line each: the name, the measured number, the limit, and a bar between them."""
    near, tone, limit = rows["artwork"].get("closest"), rows["colour"], rows["mark"]["limits"]
    table = []
    if near:
        table += [(words["text"], near["text_pt"], near["text_limit_pt"], "pt", 1), (words["tone"], near["contrast"], near["contrast_limit"], ": 1", 1)]
    table += [(words["part"], rows["mark"]["thinnest_part_mm"], limit["part"]["value"], "mm", 1)]
    if rows["mark"]["narrowest_gap_mm"] is not None:
        table += [(words["gap"], rows["mark"]["narrowest_gap_mm"], limit["gap"]["value"], "mm", 1)]
    if tone["state"] == "measured":
        table += [(words["ink"], max(c["total_ink"] for c in tone["colours"]), tone["limits"]["total_ink"]["value"], "%", -1),
                  (words["shift"], max(c["difference"] for c in tone["colours"] if "spot" not in c or len(tone["colours"]) == 1),
                   tone["limits"]["colour_difference"]["value"], "", -1)]
    sheet.say(222, 235, 3, words["numbers"], QUIET)
    for n, (name, value, bound, unit, way) in enumerate(table):
        y = 242 + n * 7.6
        fine = value >= bound - 0.005 if way > 0 else value <= bound
        sheet.say(222, y, 3.4, name)
        sheet.say(334, y, 3.4, f"{sheet.number(value)}{'' if unit == '%' else ' '}{unit}".strip(), INK if fine else BAD, 1)
        sheet.say(338, y, 3.4, f"{words['least' if way > 0 else 'most']} {sheet.number(bound)}", QUIET)
        share = min(value / bound / 3, 1) if way > 0 else min(value / bound / 1.5, 1)
        mark_at = 1 / 3 if way > 0 else 1 / 1.5
        sheet.add(f'<rect x="372" y="{y - 2.1:.2f}" width="34" height="1.6" fill="{LINE}"/><rect x="372" y="{y - 2.1:.2f}" '
                  f'width="{34 * share:.2f}" height="1.6" fill="{GOOD if fine else BAD}"/><path d="M{372 + 34 * mark_at:.2f} {y - 3.6:.2f}v4.6" '
                  f'stroke="{INK}" stroke-width="0.5"/>')
