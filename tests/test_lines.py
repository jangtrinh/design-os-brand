"""Line drawings of a model: every edge that can be seen is there once, and nothing that is hidden."""
import struct
import sys

import pytest

from shipped import ROOT

np = pytest.importorskip("numpy")
sys.path.insert(0, str(ROOT / "studio"))
import lines as studio_lines  # noqa: E402

from design_os_brand import measure, svg  # noqa: E402

SIDES = ((0, 2, 1), (0, 3, 2), (4, 5, 6), (4, 6, 7), (0, 1, 5), (0, 5, 4), (1, 2, 6), (1, 6, 5), (2, 3, 7), (2, 7, 6), (3, 0, 4), (3, 4, 7))


def block(x, y, z, wide, deep, high):
    spots = np.array([(x + a * wide, y + b * deep, z + c * high) for c in (0, 1) for a, b in ((0, 0), (1, 0), (1, 1), (0, 1))], float)
    return spots[np.array(SIDES)]


def test_a_block_shows_nine_of_its_twelve_edges():
    found = studio_lines.lines(block(0, 0, 0, 30, 20, 10), (35, 30))
    turn, tilt = np.radians(35), np.radians(30)
    wide = 30 * np.hypot(np.cos(turn), np.sin(turn) * np.sin(tilt))
    deep = 20 * np.hypot(np.sin(turn), np.cos(turn) * np.sin(tilt))
    assert found.length == pytest.approx(3 * (wide + deep + 10 * np.cos(tilt)), rel=0.01)


def test_the_diagonal_of_a_flat_face_has_no_line():
    assert studio_lines.lines(block(0, 0, 0, 30, 20, 10), (0, 0)).length == pytest.approx(80, rel=0.01)


def test_a_block_behind_another_is_hidden_and_a_taller_one_shows_its_top():
    front = block(0, 0, 0, 30, 10, 20)
    alone = studio_lines.lines(front, (0, 0)).length
    assert studio_lines.lines(np.concatenate([front, block(5, 30, 2, 10, 10, 10)]), (0, 0)).length == pytest.approx(alone, rel=0.01)
    assert studio_lines.lines(np.concatenate([front, block(5, 30, 0, 10, 10, 30)]), (0, 0)).length == pytest.approx(alone + 30, rel=0.02)


def test_the_pen_keeps_its_width_when_the_drawing_is_scaled(tmp_path):
    found = studio_lines.lines(block(0, 0, 0, 30, 20, 10), (35, 30))
    out = tmp_path / "block.svg"
    out.write_text(studio_lines.drawing(found, 0.5, "#1a3326", wide=80), encoding="utf-8")
    drawn = svg.read(out)
    ink = drawn.shapes[0].area
    assert drawn.view_box[2] == pytest.approx(80, abs=0.01)
    assert not list(measure.thin_spots(ink, 0.48)) and list(measure.thin_spots(ink, 0.54))


def test_text_and_binary_files_read_the_same(tmp_path):
    model = block(0, 0, 0, 3, 2, 1)
    (tmp_path / "a.stl").write_bytes(b" " * 80 + struct.pack("<I", len(model)) + b"".join(struct.pack("<12fH", 0, 0, 0, *flat.ravel(), 0) for flat in model))
    (tmp_path / "b.stl").write_text("solid\n" + "".join("vertex {} {} {}\n".format(*spot) for flat in model for spot in flat), encoding="utf-8")
    assert np.allclose(studio_lines.load(tmp_path / "a.stl"), studio_lines.load(tmp_path / "b.stl"))


@pytest.mark.parametrize("body, says", [("hello", "no STL file"), ("vertex 1 2 3\n", "no STL file")])
def test_a_file_that_is_no_model_says_so(tmp_path, body, says):
    (tmp_path / "a.stl").write_text(body, encoding="utf-8")
    with pytest.raises(studio_lines.ModelError, match=says):
        studio_lines.load(tmp_path / "a.stl")
