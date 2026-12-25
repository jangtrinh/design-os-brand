"""Prove that a font file can write the brand's languages, and turn text into outlines for print."""
import unicodedata
from dataclasses import dataclass

import uharfbuzz as hb
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont, TTLibError

from design_os_brand import record as rec

TONES = "\u0300\u0301\u0303\u0309\u0323"
VOWELS = "aăâeêioôơuưy"
PLAIN = "abcdefghijklmnopqrstuvwxyz"
SIGNS = "0123456789.,:;!?()-–/%&'\"“”‘’+"
LICENCES = {"OFL-1.1": "open font license"}
PACKED = {b"wOFF": "WOFF", b"wOF2": "WOFF2"}
TABLES = ("head", "cmap", "hmtx", "name", "OS/2")


def _vietnamese():
    toned = [unicodedata.normalize("NFC", vowel + tone) for vowel in VOWELS for tone in TONES]
    lower = "".join(toned) + "ăâêôơưđ"
    return PLAIN + PLAIN.upper() + lower + lower.upper() + SIGNS + "₫"


LETTERS = {"vi": _vietnamese(), "en": PLAIN + PLAIN.upper() + SIGNS}


class FontError(Exception):
    """The font cannot do what is asked."""


@dataclass
class Line:
    d: str
    width: float
    bounds: tuple


def _open(path, shown):
    """A font whose tables can all be read. A web font is refused: HarfBuzz cannot unpack it and would draw every letter as an empty box."""
    try:
        with open(path, "rb") as file:
            packed = PACKED.get(file.read(4))
        if packed:
            raise FontError(f"{shown} is a web font ({packed}); name the TTF or OTF file of the same font, because print needs its outlines")
        font = TTFont(path, lazy=True)
    except (TTLibError, OSError):
        raise FontError(f"{shown} is not a font this tool can read") from None
    for table in (*TABLES, next((t for t in ("glyf", "CFF ", "CFF2") if t in font), "glyf")):
        try:
            font[table]
        except Exception as error:  # a damaged table fails in many ways, and each one means the same here
            raise FontError(f"{shown} has no {table.strip()} table that can be read ({type(error).__name__}); get the file again from its maker") from None
    if not font.getBestCmap():
        raise FontError(f"{shown} names no letter by its Unicode number, as a font of symbols does; choose another font")
    return font


def _glyphs(font, place, shown):
    try:
        return font.getGlyphSet(location=place or None)
    except Exception as error:  # the tables of a variable font are read here for the first time
        raise FontError(f"{shown}: its weights cannot be read ({type(error).__name__}); get the file again from its maker") from None


def _draw(glyphs, name, pen, shown):
    try:
        glyphs[name].draw(pen)
    except Exception as error:  # a damaged drawing fails in many ways too
        raise FontError(f"{shown}: the drawing of {name} cannot be read ({type(error).__name__}); get the file again from its maker") from None


def _shape(drawing):
    """A drawing without its place, because a letter that lost its mark may also stand a little aside."""
    x0 = next(point[0] for _, some in drawing.value for point in some if point)  # a round dot may have None for a point
    return repr([(name, [point and (round(point[0] - x0), round(point[1])) for point in some]) for name, some in drawing.value])


def check(folder):
    data = rec.load(folder)
    faces, findings = [], []
    for face in data["type"]:
        row, found = _face(folder, data, face)
        faces.append(row)
        findings += [{"role": face["role"], **f} for f in found]
    return {"ok": not findings, "faces": faces, "findings": findings}


def _face(folder, data, face):
    font = _open(rec.inside(folder, face["file"]), face["file"])
    found, needed = [], set(data["identity"]["name"]) - {" "}
    for language in face["languages"]:
        if language in LETTERS:
            needed |= set(LETTERS[language])
        else:
            found.append({"kind": "not verified", "letters": [], "advice": f"no letter list for '{language}' yet"})
    known, glyphs = {code: name for code, name in font.getBestCmap().items() if font.getGlyphID(name)}, font.getGlyphSet()
    of_language = needed & set("".join(LETTERS.values()))  # a brand name may hold a letter of another script, such as a Greek capital alpha
    missing = sorted(c for c in needed if ord(c) not in known)
    heights, alike = {}, {}
    for letter in sorted(needed - set(missing)):
        drawing, pen = DecomposingRecordingPen(glyphs), BoundsPen(None)
        _draw(glyphs, known[ord(letter)], drawing, face["file"])
        drawing.replay(pen)
        heights[letter] = pen.bounds
        if pen.bounds and letter.isalpha() and letter in of_language:  # capitals and small letters may share a drawing, toned ones may not
            alike.setdefault((letter.isupper(), _shape(drawing)), []).append(letter)
    empty = [letter for letter, bounds in heights.items() if bounds is None]
    drawn = {letter: bounds for letter, bounds in heights.items() if bounds}
    if missing:
        found.append({"kind": "missing", "letters": missing, "advice": "choose another font or a fuller version"})
    if empty:
        found.append({"kind": "empty", "letters": empty, "advice": "the letter exists but draws nothing"})
    for same in alike.values():
        if len(same) > 1 and any(ord(letter) > 127 for letter in same):
            found.append({"kind": "same drawing", "letters": same, "advice": "one drawing stands for all of these, so a mark is lost; choose another font"})
    row = {"role": face["role"], "family": face["family"], "letters_checked": len(needed)}
    if drawn:
        tallest, lowest = max(drawn, key=lambda c: drawn[c][3]), min(drawn, key=lambda c: drawn[c][1])
        row.update(tallest=tallest, lowest=lowest, line_height_needed=round(
            (drawn[tallest][3] - drawn[lowest][1]) / font["head"].unitsPerEm, 3))
        cut = [c for c, b in drawn.items() if b[3] > font["OS/2"].usWinAscent or b[1] < -font["OS/2"].usWinDescent]
        if cut and face.get("outlined_only"):
            row["cut_if_typed_on_windows"] = cut
        elif cut:
            found.append({"kind": "clipped", "letters": cut, "advice": "Windows may cut these marks; set `outlined_only` if this font is never typed, only drawn as outlines"})
    return row, found + _rights(font, face)


def _rights(font, face):
    found = []
    wanted = LICENCES.get(face["licence"])
    written = " ".join(str(font["name"].getDebugName(n) or "") for n in (13, 14)).strip()
    if wanted and wanted not in written.lower():
        found.append({"kind": "licence", "letters": [],
                      "advice": f"the record says {face['licence']}; the file says: {written or 'nothing'}"[:200]})
    if font["OS/2"].fsType & 0x000F == 2:
        found.append({"kind": "embedding", "letters": [], "advice": "the font forbids embedding; ask its maker"})
    return found


def outline(path, text, size, spacing=0.0, weight=None):
    """Shape one line with HarfBuzz and return its outlines. The baseline is y = 0 and y grows downwards."""
    text = unicodedata.normalize("NFC", text)
    if not text.strip():
        raise FontError(f"a line has no words: {text!r}; leave it out")
    font = _open(path, str(path))
    known = font.getBestCmap()
    lost = sorted({c for c in text if ord(c) not in known})
    if lost:
        raise FontError(f"{path} has no {', '.join(repr(c) for c in lost)}")
    shaper = hb.Font(hb.Face(hb.Blob.from_file_path(str(path))))
    place = {"wght": weight} if weight is not None else {}
    if place:
        if "fvar" not in font:
            raise FontError(f"{path} has one weight only")
        shaper.set_variations(place)
    buffer = hb.Buffer()
    buffer.add_str(text)
    buffer.guess_segment_properties()
    hb.shape(shaper, buffer)
    if any(info.codepoint == 0 for info in buffer.glyph_infos):
        raise FontError(f"{path}: {text!r} cannot be drawn, a letter comes out as an empty box; use another file of this font")
    glyphs, order = _glyphs(font, place, path), font.getGlyphOrder()
    scale, x = size / font["head"].unitsPerEm, 0.0
    shapes, box = SVGPathPen(glyphs, ntos=lambda v: f"{v:.4f}".rstrip("0").rstrip(".")), BoundsPen(glyphs)
    for info, position in zip(buffer.glyph_infos, buffer.glyph_positions):
        move = (scale, 0, 0, -scale, x + position.x_offset * scale, -position.y_offset * scale)
        for pen in (shapes, box):
            _draw(glyphs, order[info.codepoint], TransformPen(pen, move), path)
        x += position.x_advance * scale + spacing
    return Line(shapes.getCommands(), x - spacing, box.bounds or (0, 0, 0, 0))


def drawing(path, text, weight=None, spacing=0.0):
    """One line of words as an SVG file with shapes only, 100 units for the letter size."""
    line = outline(path, text, 100, spacing, weight)
    left, top, right, bottom = line.bounds
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{left:.3f} {top:.3f} {right - left:.3f} {bottom - top:.3f}">'
            f'<path d="{line.d}" fill="#000000"/></svg>\n')
