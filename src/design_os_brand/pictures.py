"""One picture of everything an eye must judge, and the measurements an eye cannot make.

The print file is drawn by Poppler and the artwork by librsvg. Two programs that share no code must show the same shapes in
the same inks. Each ink is first drawn alone by the first program, so both pictures speak in the same colours.
"""
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont, ImageOps

from design_os_brand import artwork, pdf, printfile, proof, record as rec
from design_os_brand.compose import find_surface

DPI, WIDE, EDGE = 270, 2000, 60
NEEDS = ("rsvg-convert", "pdftoppm", "pdffonts", "pdfinfo")
# Two renderers disagree by a pixel along every edge. A lost shape differs strongly somewhere, or weakly over a solid patch.
STRONG, WEAK, PATCH = 48, 3, 5
ALLOWED_MM2 = 0.1
LINE_ROOM_MM = 0.5
LINE_INKS = {title for title, *_ in printfile.LINES.values()}
FILL = re.compile(r'fill="(#(?:[0-9a-fA-F]{6}|[0-9a-fA-F]{3}))"')
INK = "#1c211e"
TURNS = (("As it is", lambda p: p), ("Mirrored", ImageOps.mirror), ("Upside down", lambda p: p.rotate(180)),
         ("Turned a quarter", lambda p: p.rotate(90, expand=True)), ("Small", lambda p: _fit(p, 90, 60)))


class LookError(Exception):
    """The picture cannot be made on this machine."""


def _run(*words):
    done = subprocess.run([str(w) for w in words], capture_output=True, text=True, timeout=120)
    if done.returncode:
        raise LookError(f"{words[0]} failed: {done.stderr.strip()[:300]}")
    return done.stdout


def _open(path):
    return Image.open(path).convert("RGB")


def _svg(source, target, wide, *size):
    _run("rsvg-convert", "-w", round(wide), *size, "-b", "white", source, "-o", target)
    return _open(target)


def _six(colour):
    return (colour if len(colour) == 7 else "#" + "".join(c * 2 for c in colour[1:])).lower()


def _drawn(picture):
    return ImageChops.difference(picture, Image.new("RGB", picture.size, "white")).getbbox()


def _seen_inks(builds, room):
    """What each ink looks like in the first program: one square per ink, through the same PDF writer."""
    page = pdf.Page(10 * len(builds), 10)
    for n, ink in enumerate(builds.values()):
        x = n * 10
        page.fill([[("m", (x, 0)), ("l", (x + 10, 0)), ("l", (x + 10, 10)), ("l", (x, 10))]], ink)
    whole = (0, 0, page.width, page.height)
    pdf.save(room / "inks.pdf", page, whole, whole, "inks", "inks")
    _run("pdftoppm", "-r", 72, "-png", "-singlefile", room / "inks.pdf", room / "inks")
    picture = _open(room / "inks.png")
    step = picture.width / len(builds)
    return {colour: "#%02x%02x%02x" % picture.getpixel((int((n + 0.5) * step), picture.height // 2)) for n, colour in enumerate(builds)}


def _apart(one, two, box):
    """Square millimetres where two pictures disagree, leaving out the cut and fold lines that only the print file has."""
    red, green, blue = ImageChops.difference(one, two).split()
    gap, scale = ImageChops.lighter(ImageChops.lighter(red, green), blue), one.width / box.view_box[2]
    pen = ImageDraw.Draw(gap)
    for lines in (box.cuts, box.creases):
        for part in getattr(lines, "geoms", [lines]):
            if not part.is_empty:
                pen.line([(x * scale, y * scale) for x, y in part.coords], fill=0, width=round(LINE_ROOM_MM * scale) + 2)
    strong = gap.filter(ImageFilter.BoxBlur(1)).point(lambda v: 255 if v >= STRONG else 0)
    patch = gap.filter(ImageFilter.MinFilter(PATCH)).point(lambda v: 255 if v >= WEAK else 0)
    return ImageChops.lighter(strong, patch).histogram()[255] / scale ** 2


def _points(text, name):
    row = re.search(rf"{name}:\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)", text)
    return [float(v) for v in row.groups()]


def _measure(folder, data, surface, art, page, room):
    """(number in look.md, passed, words) for each thing a machine can decide."""
    file = Path(printfile.write(folder, surface["id"], True, room / "print.pdf"))
    wide, high = (round(v / 25.4 * DPI) for v in art.box.view_box[2:])
    _run("pdftoppm", "-scale-to-x", wide, "-scale-to-y", high, "-png", "-singlefile", file, room / "print")
    printed, seen = _open(room / "print.png"), _seen_inks(printfile._builds(data, surface), room)
    drawing = rec.inside(folder, surface["artwork"]).read_text(encoding="utf-8")
    (room / "art.svg").write_text(FILL.sub(lambda m: f'fill="{seen[_six(m[1])]}"', drawing), encoding="utf-8")
    apart = _apart(printed, _svg(room / "art.svg", room / "art.png", wide, "-h", high), art.box)
    left, top, right, bottom = art.box.blank.bounds
    trim = _points(_run("pdfinfo", "-box", file), "TrimBox")
    size = [(trim[2] - trim[0]) / 72 * 25.4, (trim[3] - trim[1]) / 72 * 25.4]
    fonts = _run("pdffonts", file).strip().splitlines()[2:]
    named = {c["spot"] for c in data["colours"] if "spot" in c} | LINE_INKS
    plates = {bytes(re.sub(rb"#([0-9A-Fa-f]{2})", lambda m: bytes([int(m[1], 16)]), p)).decode("utf-8")
              for p in re.findall(rb"/Separation\s*/([^\s/\[\]]+)", file.read_bytes())}
    empty = [n for n, p in (("proof sheet", page), ("print file", printed)) if not _drawn(p)]
    return printed, [
        ("L1", not empty, f"nothing is drawn on the {' and the '.join(empty)}" if empty else "both pictures have content"),
        ("L2", apart <= ALLOWED_MM2, f"print file and artwork differ on {apart:.2f} square mm, at most {ALLOWED_MM2:g}"),
        ("L3", abs(size[0] - (right - left)) < 0.05 and abs(size[1] - (bottom - top)) < 0.05,
         f"cut size in the print file is {size[0]:.2f} x {size[1]:.2f} mm, the dieline is {right - left:.2f} x {bottom - top:.2f} mm"),
        ("L4", not fonts, f"{len(fonts)} live font(s) in the print file"),
        ("L5", plates <= named, f"spot inks in the print file: {', '.join(sorted(plates)) or 'none'}")]


def _one_ink(source, room, wide):
    """A drawing of the mark in one dark ink. White stays white, because it is bare board."""
    path = room / "one-ink.svg"
    path.write_text(FILL.sub(lambda m: m[0] if _six(m[1]) == "#ffffff" else f'fill="{INK}"', source.read_text(encoding="utf-8")), encoding="utf-8")
    return _svg(path, room / "one-ink.png", wide)


def _ladder(folder, data, surface, room):
    """The form this surface uses at its size on the pack, and the master at its smallest screen size."""
    printed, master = (rec.inside(folder, rec.mark_file(data, one)) for one in (surface, None))
    return [(f"On the pack, {surface['mark_width_mm']:g} mm wide", _svg(printed, room / "m1.png", surface["mark_width_mm"] / 25.4 * DPI)),
            (f"On a screen, {data['mark']['min_width_px']} px wide", _svg(master, room / "m2.png", data["mark"]["min_width_px"]))]


def _fit(picture, wide, high):
    k = min(wide / picture.width, high / picture.height, 1)
    return picture.resize((max(round(picture.width * k), 1), max(round(picture.height * k), 1)), Image.LANCZOS)


def _strangers(marks):
    """Each drawing of the mark in one ink, turned every way, with no word beside it: the picture for someone who has not seen the brand."""
    cell, high = (WIDE - 2 * EDGE) // len(TURNS), 380
    rows = Image.new("RGB", (WIDE, high * len(marks)), "white")
    for line, mark in enumerate(marks):
        for n, (_, turn) in enumerate(TURNS):
            view = _fit(turn(mark), cell - 50, high - 20)
            rows.paste(view, (EDGE + n * cell + (cell - 50 - view.width) // 2, line * high + (high - view.height) // 2))
    return rows, [(EDGE + n * cell, words) for n, (words, _) in enumerate(TURNS)]


def look(folder, surface_id, sheet):
    """Write the sheet and, beside it, the picture for strangers. Returns the measured rows."""
    lost = [name for name in NEEDS if not shutil.which(name)]
    if lost:
        raise LookError(f"not on this machine: {', '.join(lost)} (librsvg and Poppler)")
    data = rec.load(folder)
    surface = find_surface(data, surface_id)
    art, sheet = artwork.load(folder, surface), Path(sheet)
    with tempfile.TemporaryDirectory() as name:
        room = Path(name)
        (room / "proof.svg").write_text(proof.build(folder, surface_id), encoding="utf-8")
        page = _svg(room / "proof.svg", room / "proof.png", WIDE)
        printed, rows = _measure(folder, data, surface, art, page, room)
        shown, marks = _fit(printed, 1240, 1100), _ladder(folder, data, surface, room)
        used = dict.fromkeys(rec.mark_file(data, one) for one in (surface, None))
        turned, titles = _strangers([_one_ink(rec.inside(folder, name), room, 1000) for name in used])
        label = ImageFont.truetype(str(rec.inside(folder, data["type"][-1]["file"])), 24)
        start = page.height + EDGE
        foot = start + max(shown.height, sum(min(m.height, 500) + 90 for _, m in marks)) + 70
        out = Image.new("RGB", (WIDE, foot + turned.height + 90), "white")
        out.paste(page, (0, 0))
        pen, y = ImageDraw.Draw(out), start
        pen.line((EDGE, page.height, WIDE - EDGE, page.height), fill="#d3d9d5", width=2)
        pen.text((EDGE, y - 20), "Print file, drawn by another program", font=label, fill=INK)
        out.paste(shown, (EDGE, y + 30))
        for words, picture in marks:
            pen.text((1400, y - 20), words, font=label, fill=INK)
            out.paste(_fit(picture, WIDE - EDGE - 1400, 500), (1400, y + 24))
            y += min(picture.height, 500) + 90
        pen.line((EDGE, foot, WIDE - EDGE, foot), fill="#d3d9d5", width=2)
        for x, words in titles:
            pen.text((x, foot + 24), words, font=label, fill=INK)
        out.paste(turned, (0, foot + 70))
        sheet.parent.mkdir(parents=True, exist_ok=True)
        out.save(sheet)
        turned.save(sheet.with_name(f"{surface_id}-strangers.png"))
    return rows
