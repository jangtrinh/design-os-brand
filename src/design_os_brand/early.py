"""Pictures an owner chooses from: ideas for a mark, the bare mark, each colour beside itself after printing, and finished packs beside each other."""
import shutil
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from design_os_brand import artwork, colour, pictures, proof, record as rec
from design_os_brand.compose import hex_of

QUIET, LINE = "#5a635d", "#d3d9d5"
SWATCH, HIGH, GAP = 300, 190, 28


def look(folder, out):
    """Write what can be shown already. Returns the files."""
    data, out = rec.load(folder), Path(out)
    if not data.get("mark") and not data.get("colours"):
        raise pictures.LookError(f"nothing to look at yet; write `mark` or `colours` into {rec.FILE} first")
    if data.get("mark"):
        _needs_librsvg()
    out.mkdir(parents=True, exist_ok=True)
    made = _mark(folder, data, out) if data.get("mark") else []
    return made + ([_colours(folder, data, out)] if data.get("colours") else [])


def _needs_librsvg():
    if not shutil.which("rsvg-convert"):
        raise pictures.LookError("not on this machine: rsvg-convert (librsvg)")


def ideas(folder, files, out):
    """Drawings that may become the mark, one row each, and one picture without words for each. The record does not need to name them.
    When the brand already has a mark, `today` names it, and it stands first: a new idea must beat the one in use."""
    _needs_librsvg()
    data, out = rec.load(folder), Path(out)
    now = data.get("today", {}).get("mark")
    files = [now, *files] if now and now not in files else list(files)
    names = [Path(file).stem for file in files]
    if len(set(names)) < len(names):
        raise pictures.LookError("two of these drawings have the same file name; the pictures for strangers would overwrite each other")
    out.mkdir(parents=True, exist_ok=True)
    font, made = _font(folder, data, 24), []
    with tempfile.TemporaryDirectory() as room:
        rows = [pictures._strangers([pictures._one_ink(rec.inside(folder, file), Path(room), 1000)]) for file in files]
    sheet = Image.new("RGB", (pictures.WIDE, sum(row.height + 70 for row, _ in rows) + 60), "white")
    pen, y = ImageDraw.Draw(sheet), 24
    for (row, _), name in zip(rows, names):
        pen.text((pictures.EDGE, y), name, font=font, fill=QUIET)
        sheet.paste(row, (0, y + 40))
        y += row.height + 70
        row.save(out / f"{name}-strangers.png")
        made.append(out / f"{name}-strangers.png")
    sheet.save(out / "ideas-look.png")
    return [out / "ideas-look.png", *made]


def packs(folder, out, least=2, names=True):
    """Every finished pack beside the others, at one scale, folded from its own dieline with its own artwork. None when fewer than `least` stand."""
    data, room = rec.load(folder), Path(out)
    drawn = [(s, proof.standing(folder, s)) for s in data["surfaces"] if s["material"] != "screen" and not artwork.lacks(folder, s)]
    drawn = [(surface, *view) for surface, view in drawn if view]
    if len(drawn) < least:
        return None
    _needs_librsvg()
    room.mkdir(parents=True, exist_ok=True)
    font, page, gap = _font(folder, data, 28), 3000 - 2 * pictures.EDGE, 90
    scale, rows = min(6.0, *(page / wide for _, _, wide, _ in drawn)), [[]]
    for one in drawn:
        if rows[-1] and sum(w * scale + gap for _, _, w, _ in rows[-1]) + one[2] * scale > page:
            rows.append([])
        rows[-1].append(one)
    sheet = Image.new("RGB", (3000, round(sum(max(h for *_, h in row) * scale + 150 for row in rows)) + 40), "white")
    pen, y = ImageDraw.Draw(sheet), 40.0
    with tempfile.TemporaryDirectory() as name:
        for row in rows:
            foot, x = y + max(h for *_, h in row) * scale, float(pictures.EDGE)
            if not names:
                x = (sheet.width - sum(w * scale for _, _, w, _ in row) - gap * (len(row) - 1)) / 2
            for surface, source, wide, high in row:
                (Path(name) / "pack.svg").write_text(source, encoding="utf-8")
                picture = pictures._svg(Path(name) / "pack.svg", Path(name) / "pack.png", wide * scale)
                sheet.paste(picture, (round(x), round(foot) - picture.height))
                name_of = surface["id"] if names else ""
                pen.text((x, foot + 24), name_of, font=font, fill=pictures.INK)
                x += max(wide * scale, pen.textlength(name_of, font=font)) + gap
            y = foot + 150
    sheet.save(room / "packs-look.png")
    return room / "packs-look.png"


def _font(folder, data, size):
    """The brand's own small-text font, once it has one."""
    faces = [f["file"] for f in data.get("type", []) if rec.inside(folder, f["file"]).is_file()]
    return ImageFont.truetype(str(rec.inside(folder, faces[-1])), size) if faces else ImageFont.load_default(size)


def _mark(folder, data, out):
    """The mark at every size it will have, and the picture without a word for people who do not know the brand."""
    font, printed = _font(folder, data, 24), [s for s in data.get("surfaces", []) if s["material"] != "screen"]
    with tempfile.TemporaryDirectory() as name:
        room = Path(name)
        used = dict.fromkeys(rec.mark_file(data, s) for s in (None, *printed))
        turned, titles = pictures._strangers([pictures._one_ink(rec.inside(folder, file), room, 1000) for file in used])
        sizes = [(f"{s['id']}, {s['mark_width_mm']:g} mm wide", rec.mark_file(data, s), s["mark_width_mm"] / 25.4 * pictures.DPI) for s in printed]
        sizes += [(f"smallest on a screen, {data['mark']['min_width_px']:g} px wide", rec.mark_file(data), data["mark"]["min_width_px"])]
        shown = [(words, pictures._fit(pictures._svg(rec.inside(folder, file), room / "size.png", wide), pictures.WIDE - 2 * pictures.EDGE, 900))
                 for words, file, wide in sizes]
    sheet = Image.new("RGB", (pictures.WIDE, 130 + turned.height + sum(p.height + 90 for _, p in shown)), "white")
    pen, y = ImageDraw.Draw(sheet), 100 + turned.height
    for x, words in titles:
        pen.text((x, 24), words, font=font, fill=QUIET)
    sheet.paste(turned, (0, 70))
    for words, picture in shown:
        pen.text((pictures.EDGE, y), words, font=font, fill=QUIET)
        sheet.paste(picture, (pictures.EDGE, y + 44))
        y += picture.height + 90
    files = [out / "mark-look.png", out / "mark-strangers.png"]
    sheet.save(files[0])
    turned.save(files[1])
    return files


def _colours(folder, data, out):
    """One row for each colour: on a screen, then on each printed surface. Below them, the pairs that will be read."""
    small, large, own = _font(folder, data, 24), _font(folder, data, 64), bool(data.get("type"))
    result = colour.proof(folder) if data.get("surfaces") else {"surfaces": []}
    presses, pairs = result["surfaces"], data.get("pairs", [])
    wide = pictures.EDGE * 2 + max(SWATCH * (1 + len(presses)) + 620, SWATCH * 3 + GAP * 2)
    down = 110 + len(data["colours"]) * (HIGH + GAP) + 40
    sheet = Image.new("RGB", (wide, down + 60 + -(-len(pairs) // 3) * (HIGH + 50 + GAP)), "white")
    pen, x0 = ImageDraw.Draw(sheet), pictures.EDGE
    for n, title in enumerate(["screen", *(row["surface"] for row in presses)]):
        pen.text((x0 + n * SWATCH, 60), title, font=small, fill=QUIET)
    for line, one in enumerate(data["colours"]):
        y, screen = 110 + line * (HIGH + GAP), hex_of(one["srgb"])
        pen.rectangle((x0, y, x0 + SWATCH, y + HIGH), fill=screen, outline=LINE)
        for n, row in enumerate(presses, 1):
            _printed(pen, small, (x0 + n * SWATCH, y), one, next((c for c in row["colours"] if c["role"] == one["role"]), None))
        shift = [f"{c['difference']:g}" for row in presses for c in row["colours"] if c["role"] == one["role"]]
        about = [one["name"] if own else one["role"], screen, one.get("spot") if own else "spot ink" if "spot" in one else None,
                 "for screens only" if "screen_only" in one else f"colour shift {' / '.join(shift)}" if shift and "spot" not in one else None]
        for n, words in enumerate(w for w in about if w):
            pen.text((x0 + SWATCH * (1 + len(presses)) + GAP, y + 8 + n * 40), words, font=small, fill=pictures.INK if n == 0 else QUIET)
    values = {c["role"]: c["srgb"] for c in data["colours"]}
    for n, pair in enumerate(pairs):
        x, y = x0 + n % 3 * (SWATCH + GAP), down + n // 3 * (HIGH + 50 + GAP)
        pen.rectangle((x, y, x + SWATCH, y + HIGH), fill=hex_of(values[pair["back"]]), outline=LINE)
        pen.text((x + 30, y + 50), "Ằẫữợ 50 g" if own else "Aa 50 g", font=large if not own else _font(folder, data, 48), fill=hex_of(values[pair["front"]]))
        pen.text((x, y + HIGH + 10), f"{pair['front']} on {pair['back']}, {colour.contrast(values[pair['front']], values[pair['back']]):.1f} : 1", font=small, fill=QUIET)
    sheet.save(out / "colours-look.png")
    return out / "colours-look.png"


def _printed(pen, font, at, one, seen):
    """What the press makes of a colour. A spot ink is mixed to match, so it keeps the screen colour; an unknown press shows no colour."""
    x, y = at
    if "screen_only" in one or not (seen or "spot" in one):
        pen.rectangle((x, y, x + SWATCH, y + HIGH), fill="#ffffff", outline=LINE)
        pen.text((x + 20, y + HIGH // 2 - 14), "never printed" if "screen_only" in one else "not measured", font=font, fill=QUIET)
        return
    pen.rectangle((x, y, x + SWATCH, y + HIGH), fill=hex_of(one["srgb"] if "spot" in one else seen["printed_srgb"]), outline=LINE)
