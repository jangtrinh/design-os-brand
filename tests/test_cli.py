"""The commands on real brands: the two shipped examples pass, and one planted fault per check makes the command fail."""
import json
import shutil
from pathlib import Path

import pytest

from design_os_brand import cli, profiles, record as rec

EXAMPLES = Path(__file__).parents[1] / "examples"
PRESS = "Coated FOGRA39 (ISO 12647-2:2004)"
needs_press = pytest.mark.skipif(PRESS not in [p["name"] for p in profiles.find()], reason=f"{PRESS} is not on this machine")


@pytest.fixture(params=["lung-deo", "chay-da"])
def example(request, tmp_path):
    return Path(shutil.copytree(EXAMPLES / request.param, tmp_path / request.param))


@pytest.fixture
def jar(tmp_path):
    return Path(shutil.copytree(EXAMPLES / "chay-da", tmp_path / "chay-da"))


def run(folder, *words):
    return cli.main(["-C", str(folder), *words])


def edit(folder, name, change):
    path = folder / name
    data = json.loads(path.read_text(encoding="utf-8"))
    change(data)
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")


@pytest.mark.parametrize("name", ["mark", "type", "artwork", "tokens"])
def test_the_examples_pass(example, name, capsys):
    assert run(example, name) == 0, capsys.readouterr().out


@needs_press
def test_the_examples_pass_on_the_press_they_name(example, capsys):
    assert run(example, "check") == 0, capsys.readouterr().out


def test_the_example_artwork_is_what_the_layout_builds(example):
    surface, = rec.load(example)["surfaces"]
    before = (example / surface["artwork"]).read_bytes()
    assert run(example, "compose") == 0 and (example / surface["artwork"]).read_bytes() == before


def small_mark(folder):
    edit(folder, rec.FILE, lambda d: d["surfaces"][0].update(mark_width_mm=20))


def pale_pair(folder):
    edit(folder, rec.FILE, lambda d: d["pairs"].append({"front": "paper", "back": "paper", "use": "text"}))


def font_without_vietnamese(folder):
    edit(folder, rec.FILE, lambda d: d["type"][0].update(file="fonts/Boldonse-Regular.ttf"))


def text_on_the_cut(folder):
    edit(folder, "label/layout.json", lambda d: d["items"][3].update(x=0.5))
    assert run(folder, "compose") == 0


@pytest.mark.parametrize("name, fault, word", [("mark", small_mark, "gap"), ("colour", pale_pair, "contrast"),
                                               ("type", font_without_vietnamese, "ớ"), ("artwork", text_on_the_cut, "safe-area")])
def test_a_planted_fault_fails_its_check(jar, name, fault, word, capsys):
    fault(jar)
    assert run(jar, name) == 1
    assert word in capsys.readouterr().out


@pytest.mark.parametrize("command", ["check", "mark", "box", "compose", "proof", "print"])
def test_a_record_with_a_missing_value_stops_every_command(jar, command, capsys):
    edit(jar, rec.FILE, lambda d: d["surfaces"][0].pop("process"))
    assert run(jar, command) == 2
    assert "/surfaces/0/process" in capsys.readouterr().err


def test_no_final_print_file_without_the_owner(jar, capsys):
    assert run(jar, "print") == 2 and "approval" in capsys.readouterr().err
    assert run(jar, "print", "--draft") == 0
    assert [p.name for p in (jar / "print").glob("*.pdf")] == ["jar-label-draft.pdf"]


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
