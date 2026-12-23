import pytest

import fontmaker
from design_os_brand import record as rec, typeface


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
