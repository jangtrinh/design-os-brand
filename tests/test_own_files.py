"""A tool that is told where to write never takes the place of a file that the record names, and what a tool made is known by its hash."""
import json
import shutil
import subprocess
import sys
from shutil import which

import pytest

from design_os_brand import own_files, record as rec
from shipped import FOLDERS, ROOT

BLOCK = ("solid a\n" + "".join("facet normal 0 0 0\nouter loop\n" + "".join("vertex %d %d %d\n" % corner for corner in face) + "endloop\nendfacet\n" for face in (
    ((0, 0, 0), (9, 9, 0), (9, 0, 0)), ((0, 0, 0), (9, 0, 0), (0, 0, 9)), ((0, 0, 0), (0, 0, 9), (9, 9, 0)), ((9, 0, 0), (9, 9, 0), (0, 0, 9)))) + "endsolid a\n")


@pytest.fixture
def copy(tmp_path):
    folder = tmp_path / "brand"
    shutil.copytree(next(one for one in FOLDERS if "launch" in rec.load(one)), folder)
    return folder


def run(script, *more):
    done = subprocess.run([sys.executable, str(ROOT / "studio" / script), *map(str, more)], capture_output=True, text=True, encoding="utf-8")
    assert "Traceback" not in done.stderr, done.stderr
    return done


@pytest.mark.skipif(not which("rsvg-convert"), reason="needs rsvg-convert")
@pytest.mark.parametrize("script", ["calendar_page.py", "book.py", "lines.py"])
def test_a_tool_does_not_take_the_place_of_a_file_that_it_did_not_make(copy, tmp_path, script):
    (tmp_path / "a.stl").write_text(BLOCK, encoding="utf-8")
    first, mark = tmp_path / "a.stl" if script == "lines.py" else copy, copy / rec.load(copy)["mark"]["master"]
    for name in (mark, mark.with_name(mark.name.upper()), *(copy / one for one in (rec.FILE, "film/film.mp4", "film/seen.json", "film/film.json", "page/page.json", "page/index.html", own_files.MADE))):
        if name.exists():                                       # a disk that tells capitals apart has no file of the second name
            before = name.read_bytes()
            done = run(script, first, name)
            assert done.returncode == 1 and "this tool did not make it" in done.stderr and name.read_bytes() == before


def test_a_drawing_in_the_brand_folder_is_made_again_until_somebody_changes_it(copy, tmp_path):
    (tmp_path / "a.stl").write_text(BLOCK, encoding="utf-8")
    out = copy / "drawings/block.svg"
    out.parent.mkdir(exist_ok=True)
    data = rec.load(copy)
    data.setdefault("drawings", []).append({"id": "block", "file": "drawings/block.svg", "kind": "drawing", "job": "Shows a block", "used_on": []})
    rec.save(copy, data)                                         # the record may name a drawing that this tool makes
    assert [run("lines.py", tmp_path / "a.stl", out, *more).returncode for more in ((), ("--pen", "0.5"))] == [0, 0]
    out.write_text(out.read_text(encoding="utf-8") + "<!-- mine -->", encoding="utf-8")
    done = run("lines.py", tmp_path / "a.stl", out)
    assert done.returncode == 1 and "was changed after this tool made it" in done.stderr and "mine" in out.read_text(encoding="utf-8")


def test_outside_a_brand_folder_a_tool_writes_where_it_is_told(copy, tmp_path):
    (tmp_path / "a.stl").write_text(BLOCK, encoding="utf-8")
    assert [run("lines.py", tmp_path / "a.stl", tmp_path / "a.svg").returncode for _ in range(2)] == [0, 0] and not (tmp_path / "checks").exists()


@pytest.mark.parametrize("held", [None, "", "[]", "{", '{"a.txt": 5}', "<<<<<<< HEAD"])
def test_without_a_list_that_can_be_read_no_file_counts_as_ours(brand, held):
    data, out = rec.load(brand), brand / "a.txt"
    assert own_files.refused(brand, data, "film.py", out) is None
    out.write_text("one", encoding="utf-8")
    own_files.remember(brand, "film.py", out)
    assert own_files.refused(brand, data, "film.py", out) is None and own_files.refused(brand, data, "motion.py", out)
    if held is None:
        (brand / own_files.MADE).unlink()
    else:
        (brand / own_files.MADE).write_text(held, encoding="utf-8")
    assert own_files.refused(brand, data, "film.py", out)


def test_the_list_names_files_from_the_brand_folder(brand):
    (brand / "a.txt").write_text("one", encoding="utf-8")
    own_files.remember(brand, "film.py", brand / "a.txt")
    assert list(json.loads((brand / own_files.MADE).read_text(encoding="utf-8"))) == ["a.txt"]
    (brand / "a.txt").write_text("two", encoding="utf-8")
    assert "was changed" in own_files.kept(brand, "film.py", brand / "a.txt")
