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


def plate(around, radius=1.0):
    """A plate of 200 by 100 by 2 mm with a round hole of many sides."""
    turn = np.linspace(0, 2 * np.pi, around, endpoint=False)
    hole = np.stack([100 + radius * np.cos(turn), 50 + radius * np.sin(turn)], 1)
    far = np.stack([100 + 100 * np.clip(np.cos(turn) * 1.5, -1, 1), 50 + 50 * np.clip(np.sin(turn) * 1.5, -1, 1)], 1)
    out = []
    for n in range(around):
        m = (n + 1) % around
        for z in (0, 2):
            a, b, c, d = (np.array([*p, z]) for p in (hole[n], hole[m], far[m], far[n]))
            out += [(a, b, c), (a, c, d)]
        for ring in (hole, far):
            a, b = (np.array([*p, 0]) for p in (ring[n], ring[m]))
            out += [(a, b, b + (0, 0, 2)), (a, b + (0, 0, 2), a + (0, 0, 2))]
    return np.array(out, float)


@pytest.mark.parametrize("around", [32, 160, 512])
def test_a_round_hole_is_drawn_however_many_sides_it_has(around):
    whole = studio_lines.lines(plate(around), (0, 90))
    middle = [line for line in getattr(whole, "geoms", [whole]) if line.length < 20]
    assert sum(line.length for line in middle) == pytest.approx(2 * np.pi, rel=0.02)


@pytest.mark.parametrize("around", [48, 720])
def test_the_rim_of_a_small_hole_has_no_legs(around):
    whole = studio_lines.lines(plate(around, 3), (32, 24))
    middle = [line for line in whole.geoms if line.distance(whole.envelope.centroid) < 5]
    assert len(middle) == 5                                                     # the rim above, and what is seen of the rim below, cut where they meet


def test_the_order_of_the_corners_of_a_face_changes_nothing():
    sound = block(0, 0, 0, 30, 20, 10)
    for turned in (sound[:, ::-1], np.concatenate([sound[:3, ::-1], sound[3:]]), np.concatenate([sound[:4], sound[4:5, ::-1], sound[5:]])):
        assert studio_lines.lines(turned, (35, 30)).length == pytest.approx(studio_lines.lines(sound, (35, 30)).length, rel=0.001)


def test_what_stands_behind_a_thin_sheet_is_hidden():
    sheet = block(0, 0, 0, 200, 0.2, 100)
    alone = studio_lines.lines(sheet, (0, 0)).length
    assert studio_lines.lines(np.concatenate([sheet, block(60, 0.2, 30, 80, 40, 40)]), (0, 0)).length == pytest.approx(alone, rel=0.001)


@pytest.mark.parametrize("model, pen, says", [(block(0, 0, 0, 30, 20, 10), 0, "draws nothing"), (block(0, 0, 0, 0, 20, 10)[[4, 5]] * 0 + [[0, 0, 0], [0, 0, 5], [0, 5, 0]], 0.3, "only one line high")])
def test_a_drawing_that_cannot_be_made_says_why(model, pen, says):
    with pytest.raises(studio_lines.ModelError, match=says):
        studio_lines.drawing(studio_lines.lines(model, (0, 0)), pen, "#111111", wide=60)


def stl(path, faces):
    body = b"".join(struct.pack("<3f", 0, 0, 0) + np.asarray(face, "<f4").tobytes() + b"\0\0" for face in faces)
    path.write_bytes(bytearray(80) + struct.pack("<I", len(faces)) + body)
    return path


def test_a_face_that_is_there_twice_adds_no_line(tmp_path):
    one = block(0, 0, 0, 30, 20, 10)
    twice = np.concatenate([one, one[:, ::-1], np.roll(one, 1, axis=1)])
    assert len(studio_lines.load(stl(tmp_path / "twice.stl", twice))) == 12
    assert studio_lines.lines(studio_lines.load(stl(tmp_path / "twice.stl", twice)), (0, 0)).length == pytest.approx(80, rel=0.01)


@pytest.mark.parametrize("flag, value", [("--wide", "nan"), ("--wide", "-3"), ("--pen", "inf"), ("--pen", "0"), ("--pen", "thin")])
def test_a_width_that_is_no_width_is_refused_in_words(tmp_path, monkeypatch, capsys, flag, value):
    monkeypatch.setattr(sys, "argv", ["lines.py", str(stl(tmp_path / "a.stl", block(0, 0, 0, 30, 20, 10))), str(tmp_path / "a.svg"), f"{flag}={value}"])
    with pytest.raises(SystemExit):
        studio_lines.main()
    assert "write a width in mm" in capsys.readouterr().err and not (tmp_path / "a.svg").exists()
