"""The typeface in fonts/ngay-ngan: whole, complete for Vietnamese, and under its own licence."""
import hashlib
from pathlib import Path

import pytest
from fontTools.ttLib import TTFont

from design_os_brand import typeface

HOME = Path(__file__).parent.parent / "fonts/ngay-ngan"
FONTS = sorted([*HOME.glob("ttf/*.ttf"), *HOME.glob("variable/*.ttf")])
WEIGHTS = {"Thin": 100, "ExtraLight": 200, "Light": 300, "Regular": 400, "Medium": 500, "SemiBold": 600, "Bold": 700, "ExtraBold": 800, "Black": 900}


def changed(folder):
    """Files that differ from the list of checksums, or are missing."""
    rows = [line.split("  ", 1) for line in (folder / "sha256.txt").read_text(encoding="utf-8").splitlines()]
    return [name for digest, name in rows
            if not (folder / name).is_file() or hashlib.sha256((folder / name).read_bytes()).hexdigest() != digest]


def missing(font, language="vi"):
    """Letters of a language that the font lacks or draws as nothing."""
    names, glyphs = font.getBestCmap(), font["glyf"]
    return [c for c in typeface.LETTERS[language] if ord(c) not in names or glyphs[names[ord(c)]].numberOfContours == 0]


def test_every_file_is_the_released_one():
    assert len(FONTS) == 10 and changed(HOME) == []


def test_every_font_has_its_web_file():
    web = sorted(HOME.glob("web/*.woff2"))
    assert sorted(path.stem for path in web) == sorted(path.stem for path in FONTS)
    assert all(path.read_bytes()[:4] == b"wOF2" for path in web)


def test_a_changed_file_is_found(tmp_path):
    (tmp_path / "a.ttf").write_bytes(b"one")
    (tmp_path / "sha256.txt").write_text(f"{hashlib.sha256(b'two').hexdigest()}  a.ttf\n", encoding="utf-8")
    assert changed(tmp_path) == ["a.ttf"]


@pytest.mark.parametrize("path", FONTS, ids=lambda path: path.name)
def test_font_has_vietnamese_its_name_and_its_licence(path):
    font = TTFont(path)
    name = font["name"].getDebugName
    assert missing(font) == [] and len(font.getBestCmap()) == 683
    assert "Ngay Ngan" in (name(16), name(1)) and "Open Font License" in name(13)
    assert font["OS/2"].usWeightClass == WEIGHTS.get(path.stem.split("-")[-1], 400)


def test_a_missing_letter_is_found():
    font = TTFont(HOME / "ttf/NgayNgan-Regular.ttf")
    for table in font["cmap"].tables:
        table.cmap.pop(ord("ẵ"), None)
    assert missing(font) == ["ẵ"]
