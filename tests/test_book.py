import json
import shutil
import subprocess
from pathlib import Path

import pytest
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
BRAND = ROOT / "examples/lung-deo"


@pytest.fixture
def studio(monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT / "studio"))
    import book
    import page
    return book, page


def test_words_are_broken_evenly_and_leave_no_single_word_behind(studio):
    sheet = studio[1].Page(BRAND, 2400, 1800)
    words = "Chân hộp là đồi chè nhìn ngang, nắp hộp là đồi chè nhìn từ trên."
    room = sheet.width(words, 40, sheet.text) - 5
    assert len(sheet._broken(words, 40, room, None)[-1].split()) == 1
    lines = sheet.lines(words, 40, room)
    assert len(lines) == 2 and " ".join(lines) == words and len(lines[-1].split()) > 3
    assert sheet.lines("Trà", 40, 1) == ["Trà"]


def test_only_a_much_narrower_picture_gets_more_table(studio):
    shot = Image.new("RGB", (400, 300), "#eeeeee")
    shot.paste("#aa0000", (100, 0, 300, 300))
    wide = studio[1].widened(shot, 1.6)
    assert wide.size == (480, 300) and wide.getpixel((2, 150)) == wide.getpixel((477, 150)) == (238, 238, 238)
    assert wide.crop((40, 0, 440, 300)).tobytes() == shot.tobytes()
    near = Image.new("RGB", (450, 300))
    assert studio[1].widened(near, 1.6) is near


def test_the_book_has_a_page_for_each_object_and_stops_at_an_old_picture(studio, tmp_path):
    book = studio[0]
    folder = tmp_path / "lung-deo"
    shutil.copytree(BRAND, folder)
    plan = json.loads((folder / "board/board.json").read_text(encoding="utf-8"))
    flats = -(-len(json.loads((folder / "brand.json").read_text(encoding="utf-8"))["surfaces"]) // 6)
    pages = book.Book(folder).build()
    assert len(pages) == 6 + len(plan["objects"]) + 1 + flats + 1
    drawn = subprocess.run(["rsvg-convert", "--unlimited", "-w", "60"], input=pages[-1].svg().encode(), capture_output=True, check=True).stdout
    assert drawn.startswith(b"\x89PNG")
    scene = folder / plan["objects"][-1]["scene"]
    scene.write_text(scene.read_text(encoding="utf-8") + "\n", encoding="utf-8")
    with pytest.raises(SystemExit, match="take it again"):
        book.Book(folder).build()
