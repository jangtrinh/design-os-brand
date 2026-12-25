"""Small fonts made in the test itself, so no real font has to be shipped."""
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen

from design_os_brand.typeface import LETTERS

ALL = sorted(set(LETTERS["vi"]) | set(LETTERS["en"]) | {" "})


def make(path, letters=ALL, empty=(), tall="Ẫ", win_ascent=1200, win_descent=300, licence="SIL Open Font License, Version 1.1", locked=False,
         joined=False, drawn_as=None, aside=(), without=(), flavor=None, symbols=False):
    """`drawn_as` gives a letter the drawing of another one, `aside` moves a letter a little to the right, `without` leaves tables out, `flavor` packs the file for the web, `symbols` hides
    the Unicode numbers as a font of symbols does."""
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
            pen.lineTo((50, top)), pen.lineTo((450, top))
            shown = (drawn_as or {}).get(letter, letter)
            if shown in ALL:  # a dent at its own height tells each letter from the others
                pen.lineTo((440, 20 + 2 * ALL.index(shown)))
            pen.lineTo((450, low)), pen.closePath()
        glyphs[name] = pen.glyph()
    if joined:
        pen = TTGlyphPen(glyphs)
        pen.addComponent("u0065", (1, 0, 0, 1, 0, 0)), pen.addComponent("u002E", (1, 0, 0, 0.2, 0, 800))
        glyphs["u00E8"] = pen.glyph()
    builder.setupGlyf(glyphs)
    builder.setupHorizontalMetrics({name: (500, 57 if name in {f"u{ord(c):04X}" for c in aside} else 50) for name in glyphs})
    builder.setupHorizontalHeader(ascent=900, descent=-300)
    builder.setupNameTable({"familyName": "Test", "styleName": "Regular", "licenseDescription": licence})
    builder.setupOS2(sTypoAscender=900, sTypoDescender=-300, usWinAscent=win_ascent, usWinDescent=win_descent,
                     fsType=2 if locked else 0)
    builder.setupPost()
    for table in without:
        del builder.font[table]
    if symbols:
        part = builder.font["cmap"].tables[-1]
        part.platformID, part.platEncID, builder.font["cmap"].tables = 3, 0, [part]
    builder.font.flavor = flavor
    builder.save(path)
    return path
