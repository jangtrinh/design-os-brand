"""Small fonts made in the test itself, so no real font has to be shipped."""
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen

from design_os_brand.typeface import LETTERS

ALL = sorted(set(LETTERS["vi"]) | set(LETTERS["en"]) | {" "})


def make(path, letters=ALL, empty=(), tall="Ẫ", win_ascent=1200, licence="SIL Open Font License, Version 1.1", locked=False,
         joined=False):
    names = {ord(c): f"u{ord(c):04X}" for c in letters}
    builder = FontBuilder(1000)
    builder.setupGlyphOrder([".notdef", *names.values()])
    builder.setupCharacterMap(names)
    glyphs = {}
    for name in [".notdef", *names.values()]:
        pen = TTGlyphPen(None)
        letter = chr(int(name[1:], 16)) if name != ".notdef" else ""
        if letter != " " and letter not in empty:
            top = 1100 if letter == tall else 700
            low = -250 if letter in "gỵ" and letter else 0
            for step in (pen.moveTo,):
                step((50, low))
            pen.lineTo((50, top)), pen.lineTo((450, top)), pen.lineTo((450, low)), pen.closePath()
        glyphs[name] = pen.glyph()
    if joined:
        pen = TTGlyphPen(glyphs)
        pen.addComponent("u0065", (1, 0, 0, 1, 0, 0)), pen.addComponent("u002E", (1, 0, 0, 0.2, 0, 800))
        glyphs["u00E8"] = pen.glyph()
    builder.setupGlyf(glyphs)
    builder.setupHorizontalMetrics({name: (500, 50) for name in glyphs})
    builder.setupHorizontalHeader(ascent=900, descent=-300)
    builder.setupNameTable({"familyName": "Test", "styleName": "Regular", "licenseDescription": licence})
    builder.setupOS2(sTypoAscender=900, sTypoDescender=-300, usWinAscent=win_ascent, usWinDescent=300,
                     fsType=2 if locked else 0)
    builder.setupPost()
    builder.save(path)
    return path
