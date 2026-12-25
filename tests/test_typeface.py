import pytest
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._c_m_a_p import CmapSubtable

import fontmaker
from design_os_brand import record as rec, typeface
from shipped import ROOT, change


def check(folder, **options):
    fontmaker.make(folder / "fonts/body.ttf", **options)
    return typeface.check(folder)


def test_vietnamese_has_134_letters_beyond_plain_ones():
    marked = [c for c in typeface.LETTERS["vi"] if ord(c) > 127 and c.isalpha()]
    assert len(marked) == 134 and {"Đ", "ơ", "Ự", "ẵ", "Ỹ"} <= set(marked)


def test_full_font_passes(brand):
    result = check(brand)
    assert result["ok"] and result["findings"] == []


def test_each_missing_letter_is_named(brand):
    result = check(brand, letters=[c for c in fontmaker.ALL if c not in "ƠỄđ"])
    finding, = result["findings"]
    assert not result["ok"] and finding["kind"] == "missing" and finding["letters"] == ["đ", "Ơ", "Ễ"]


def test_letter_that_draws_nothing_is_found(brand):
    finding, = check(brand, empty=["ữ"])["findings"]
    assert finding["kind"] == "empty" and finding["letters"] == ["ữ"]


def test_marks_cut_off_on_windows(brand):
    finding, = check(brand, win_ascent=1000)["findings"]
    assert finding["kind"] == "clipped" and "Ẫ" in finding["letters"]


def test_a_dot_below_cut_off_on_windows(brand):
    finding, = check(brand, win_descent=200)["findings"]
    assert finding["kind"] == "clipped" and "ỵ" in finding["letters"] and "ạ" not in finding["letters"]


@pytest.mark.parametrize("letter, other", [("ạ", "a"), ("ế", "ê"), ("ẽ", "ẻ"), ("Ự", "Ư")])
def test_a_letter_drawn_like_another_one_is_found(brand, letter, other):
    finding, = check(brand, drawn_as={letter: other})["findings"]
    assert finding["kind"] == "same drawing" and finding["letters"] == sorted([letter, other])


def test_a_lost_mark_is_found_when_the_letter_stands_a_little_aside(brand):
    finding, = check(brand, drawn_as={"ạ": "a"}, aside="ạ")["findings"]
    assert finding["kind"] == "same drawing" and finding["letters"] == ["a", "ạ"]


def test_a_dot_made_of_curves_only_has_a_shape(brand):
    """A round dot in a TrueType font may have no point on its line. The pen then gives None in the place of that point."""
    path = fontmaker.make(brand / "fonts/body.ttf")
    font, pen = TTFont(path), TTGlyphPen(None)
    pen.qCurveTo((0, 0), (0, 700), (400, 700), (400, 0), None)
    pen.closePath()
    font["glyf"]["u1EA1"] = pen.glyph()
    font.save(path)
    assert typeface.check(brand)["ok"]


def test_a_brand_name_in_another_script_may_share_a_drawing(brand):
    """The Greek capital alpha looks like the Latin A in every font that has both."""
    change(brand, rec.FILE, lambda d: d["identity"].update(name="Αnh"))
    assert check(brand, letters=[*fontmaker.ALL, "Α"], drawn_as={"Α": "A"})["ok"]


def test_a_letter_that_stands_for_the_empty_box_is_missing(brand):
    path = fontmaker.make(brand / "fonts/body.ttf")
    font = TTFont(path)
    table = CmapSubtable.newSubtable(12)  # the older kinds of table leave such a letter out by themselves
    table.platformID, table.platEncID, table.language, table.cmap = 3, 10, 0, {**font.getBestCmap(), ord("ỵ"): ".notdef"}
    font["cmap"].tables = [table]
    font.save(path)
    finding, = typeface.check(brand)["findings"]
    assert finding["kind"] == "missing" and finding["letters"] == ["ỵ"]


def test_a_font_with_damaged_drawings_is_refused(brand):
    path = fontmaker.make(brand / "fonts/body.ttf")
    place, whole = TTFont(path).reader.tables["glyf"], bytearray(path.read_bytes())
    whole[place.offset:place.offset + place.length] = b"\xff" * place.length
    path.write_bytes(whole)
    with pytest.raises(typeface.FontError, match="fonts/body.ttf: the drawing of"):
        typeface.check(brand)
    with pytest.raises(typeface.FontError, match="body.ttf: the drawing of"):
        typeface.outline(path, "Trà", 10)


def test_a_font_with_damaged_weights_is_refused(tmp_path):
    path = ROOT / "fonts/ngay-ngan/variable/NgayNgan[wght].ttf"
    whole = bytearray(path.read_bytes())
    for name in ("fvar", "gvar"):
        place, broken = TTFont(path).reader.tables[name], whole[:]
        broken[place.offset:place.offset + place.length] = b"\xff" * place.length
        (tmp_path / f"{name}.ttf").write_bytes(broken)
        with pytest.raises(typeface.FontError, match=f"{name}.ttf"):
            typeface.outline(tmp_path / f"{name}.ttf", "Trà", 10, weight=700)


def test_a_font_with_one_drawing_for_both_cases_passes(brand):
    pairs = {c: c.upper() for c in typeface.LETTERS["vi"] if ord(c) > 127 and c.islower() and c not in "gỵ"}
    assert check(brand, drawn_as=pairs, tall="")["findings"] == []


def test_line_height_is_measured_from_the_tallest_and_lowest_letter(brand):
    face, = check(brand)["faces"]
    assert face["line_height_needed"] == pytest.approx(1.35) and face["tallest"] == "Ẫ"


def test_licence_in_the_file_must_match_the_record(brand):
    finding, = check(brand, licence="Copyright Foundry, all rights reserved")["findings"]
    assert finding["kind"] == "licence" and "all rights reserved" in finding["advice"]


def test_locked_font(brand):
    kinds = {f["kind"] for f in check(brand, locked=True)["findings"]}
    assert kinds == {"embedding"}


def test_brand_name_letters_are_checked_as_well(brand):
    data = rec.load(brand)
    data["identity"]["name"] = "Trà ☕"
    rec.save(brand, data)
    finding, = check(brand)["findings"]
    assert finding["kind"] == "missing" and finding["letters"] == ["☕"]


def test_unknown_language_is_not_called_covered(brand):
    data = rec.load(brand)
    data["identity"]["languages"] = data["type"][0]["languages"] = ["vi", "th"]
    rec.save(brand, data)
    finding, = check(brand)["findings"]
    assert finding["kind"] == "not verified" and "'th'" in finding["advice"]


def test_file_that_is_not_a_font(brand):
    with pytest.raises(typeface.FontError, match="fonts/body.ttf"):
        typeface.check(brand)


@pytest.mark.parametrize("flavor", ["woff", "woff2"])
def test_a_web_font_is_refused_before_it_prints_boxes(brand, flavor):
    path = fontmaker.make(brand / "fonts/body.ttf")
    path.write_bytes({"woff": b"wOFF", "woff2": b"wOF2"}[flavor] + path.read_bytes()[4:])
    for use in (lambda: typeface.check(brand), lambda: typeface.outline(path, "Trà", 10)):
        with pytest.raises(typeface.FontError, match="body.ttf is a web font.*TTF or OTF"):
            use()


def test_a_real_web_font_is_refused(brand):
    path = fontmaker.make(brand / "fonts/body.ttf", flavor="woff")
    with pytest.raises(typeface.FontError, match="is a web font"):
        typeface.outline(path, "Trà", 10)


@pytest.mark.parametrize("table", ["OS/2", "cmap", "name"])
def test_a_font_without_a_table_is_refused_by_name(brand, table):
    with pytest.raises(typeface.FontError, match=f"fonts/body.ttf.*{table}"):
        check(brand, without=[table])


def test_a_font_of_symbols_is_refused(brand):
    with pytest.raises(typeface.FontError, match="names no letter"):
        check(brand, symbols=True)


def test_half_a_font_file_is_refused(brand):
    path = fontmaker.make(brand / "fonts/body.ttf")
    path.write_bytes(path.read_bytes()[:len(path.read_bytes()) // 2])
    with pytest.raises(typeface.FontError, match="fonts/body.ttf"):
        typeface.check(brand)


def test_words_the_shaper_cannot_find_are_never_drawn_as_boxes(brand, monkeypatch):
    path = fontmaker.make(brand / "fonts/body.ttf")
    monkeypatch.setattr(typeface.hb.Blob, "from_file_path", lambda _: typeface.hb.Blob(b""))
    with pytest.raises(typeface.FontError, match="cannot be drawn"):
        typeface.outline(path, "Trà", 10)


def test_outline_width_and_place(brand):
    path = fontmaker.make(brand / "fonts/body.ttf")
    line = typeface.outline(path, "Trà", 10)
    assert line.width == pytest.approx(15) and line.bounds == pytest.approx((0.5, -7, 14.5, 0))
    assert line.d.startswith("M") and line.d.count("Z") == 3
    assert typeface.outline(path, "Trà", 10, spacing=1).width == pytest.approx(17)


def test_outline_refuses_a_missing_letter(brand):
    path = fontmaker.make(brand / "fonts/body.ttf", letters=list("Tr a"))
    with pytest.raises(typeface.FontError, match="'à'"):
        typeface.outline(path, "Trà", 10)


def test_outline_joins_split_accents_first(brand):
    path = fontmaker.make(brand / "fonts/body.ttf")
    assert typeface.outline(path, "Tra\u0300", 10).width == pytest.approx(15)


def test_a_letter_joined_from_two_parts_is_drawn_whole(tmp_path):
    font = fontmaker.make(tmp_path / "joined.ttf", joined=True)
    line = typeface.outline(font, "è", 10)
    assert line.d.count("M") == 2 and line.bounds[1] == pytest.approx(-9.4, abs=0.01)


def test_a_font_that_is_only_drawn_may_be_taller_than_its_windows_box(brand, edit):
    assert [f["kind"] for f in check(brand, win_ascent=1000)["findings"]] == ["clipped"]
    edit(brand, lambda data: data["type"][0].update(outlined_only=True))
    result = typeface.check(brand)
    assert result["ok"] and "Ẫ" in result["faces"][0]["cut_if_typed_on_windows"]
