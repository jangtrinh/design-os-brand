"""The commands on real brands: the two shipped examples pass, and one planted fault per check makes the command fail."""
import json
import subprocess

import pytest

from design_os_brand import artwork, checks, cli, record as rec, typeface
from fontmaker import make
from shipped import FOLDERS, LABEL, change, copy, needs_press, surface_of

@pytest.fixture(params=FOLDERS, ids=lambda folder: folder.name)
def example(request, tmp_path):
    return copy(request.param, tmp_path)


@pytest.fixture
def jar(tmp_path):
    return copy(LABEL, tmp_path)


def run(folder, *words):
    return cli.main(["-C", str(folder), *words])


@pytest.mark.parametrize("name", ["mark", "type", "artwork", "tokens"])
def test_the_examples_pass(example, name, capsys):
    assert run(example, name) == 0, capsys.readouterr().out


@needs_press
def test_the_examples_pass_on_the_press_they_name(example, capsys):
    assert run(example, "check") == 0, capsys.readouterr().out


@pytest.mark.parametrize("word, wrong", [("Hạn", "Han"), ("Hạn", "Hàn"), ("ngày", "ngáy"), ("tháng", "thang")])
def test_a_wrong_tone_in_the_outlines_of_a_long_line_is_found(jar, word, wrong):
    """The notes in the file still hold the right words, and another letter keeps the line as high and as low as before."""
    data, words = rec.load(jar), "Hạn sử dụng: 12 tháng kể từ ngày sản xuất"
    surface, font = data["surfaces"][0], jar / next(face["file"] for face in data["type"] if face["role"] == "label")
    right, other = (typeface.outline(font, text, 2.2).d for text in (words, words.replace(word, wrong)))
    path = jar / surface["artwork"]
    text = path.read_text(encoding="utf-8")
    assert text.count(right) == 1 and right != other
    path.write_text(text.replace(right, other), encoding="utf-8")
    assert [f["text"] for f in artwork.check(jar, surface["id"])["findings"] if f["kind"] == "text-changed"] == [words]


def test_the_example_artwork_is_what_the_layout_builds(example):
    files = [example / surface["artwork"] for surface in rec.load(example)["surfaces"]]
    before = [file.read_bytes() for file in files]
    assert run(example, "compose") == 0 and [file.read_bytes() for file in files] == before


def small_mark(folder):
    change(folder, rec.FILE, lambda d: d["surfaces"][0].update(mark_width_mm=8))


def pale_pair(folder):
    change(folder, rec.FILE, lambda d: d["pairs"].append({"front": "paper", "back": "paper", "use": "text"}))


def font_without_vietnamese(folder):
    make(folder / rec.load(folder)["type"][0]["file"], letters="abc")


def text_on_the_cut(folder):
    change(folder, surface_of(folder)["layout"], lambda d: d["items"][3].update(x=0.5))
    assert run(folder, "compose") == 0


@pytest.mark.parametrize("name, fault, word", [("mark", small_mark, "gap"), ("colour", pale_pair, "contrast"),
                                               ("type", font_without_vietnamese, "ớ"), ("artwork", text_on_the_cut, "safe-area")])
def test_a_planted_fault_fails_its_check(jar, name, fault, word, capsys):
    fault(jar)
    assert run(jar, name) == 1
    assert word in capsys.readouterr().out


@pytest.mark.parametrize("command", ["check", "mark", "box", "compose", "proof", "print"])
def test_a_record_with_a_missing_value_stops_every_command(jar, command, capsys):
    change(jar, rec.FILE, lambda d: d["surfaces"][0].pop("process"))
    assert run(jar, command) == 2
    assert "/surfaces/0/process" in capsys.readouterr().err


def test_a_file_that_cannot_be_read_is_one_sentence(jar, capsys):
    (jar / rec.FILE).write_bytes((jar / rec.FILE).read_text(encoding="utf-8").encode("utf-16"))
    assert run(jar, "status") == 2 and "save it again as UTF-8" in capsys.readouterr().err
    (jar / rec.FILE).unlink()
    (jar / rec.FILE).mkdir()
    assert run(jar, "status") == 2
    said = capsys.readouterr().err
    assert said.startswith("cannot run: ") and rec.FILE in said and "Errno" not in said


def test_no_final_print_file_without_the_owner(jar, capsys):
    assert run(jar, "print") == 2 and "approval" in capsys.readouterr().err
    assert run(jar, "print", "--draft") == 0
    every = json.loads((jar / "brand.json").read_text(encoding="utf-8"))["surfaces"]
    assert sorted(p.name for p in (jar / "print").glob("*.pdf")) == sorted(f"{one['id']}-draft.pdf" for one in every)


def test_status_names_the_next_command(jar, capsys):
    assert run(jar, "status") == 0
    assert "design-os-brand approve foundation" in capsys.readouterr().out


def test_approval_needs_the_owners_words(jar, capsys):
    assert run(jar, "approve", "foundation", "--who", "Jang", "--words", " ") == 2
    assert run(jar, "approve", "foundation", "--who", "Jang", "--words", "Đúng thương hiệu tôi muốn") == 0


def test_init_writes_one_record_and_never_a_second(tmp_path, capsys):
    words = ["init", "--name", "A: B", "--language", "vi", "--category", "Trà", "--offer", "Trà xanh", "--owner", "Jang"]
    assert run(tmp_path / "new", *words) == 0
    assert rec.load(tmp_path / "new")["identity"]["name"] == "A: B"
    assert run(tmp_path / "new", *words) == 2


def test_json_output_can_be_read_by_a_program(jar, capsys):
    assert run(jar, "--json", "mark") == 0
    assert json.loads(capsys.readouterr().out)["mark"]["ok"] is True


def test_limits_can_be_searched(capsys):
    assert cli.main(["limits", "bleed"]) == 0 and "bleed" in capsys.readouterr().out
    assert cli.main(["limits", "no-such-limit"]) == 1


@pytest.mark.parametrize("error, words", [
    (UnicodeDecodeError("utf-8", b"\xff", 0, 1, "invalid start byte"), "save it again as UTF-8"),
    (subprocess.TimeoutExpired(["/opt/bin/ffmpeg", "-i", "a.mp4"], 60), "ffmpeg did not finish its work"),
    (PermissionError(13, "Permission denied", "/brand/page.html"), "/brand/page.html: Permission denied")])
def test_what_stops_a_check_is_one_line(jar, capsys, monkeypatch, error, words):
    def stop(*_):
        raise error
    monkeypatch.setitem(checks.RUN, "mark", stop)
    assert run(jar, "mark") == 2
    said = capsys.readouterr().err
    assert said.startswith("cannot run: ") and words in said and said.count("\n") == 1


def test_status_still_answers_when_the_launch_table_is_broken(tmp_path, capsys):
    folder = copy(next(one for one in FOLDERS if "launch" in rec.load(one)), tmp_path)
    (folder / rec.load(folder)["launch"]).write_text("{", encoding="utf-8")
    assert run(folder, "status") in (0, 1)
    said = capsys.readouterr().out
    assert "foundation" in said and "launch/launch.json cannot be read" in said
