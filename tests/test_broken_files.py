"""A file that is missing or damaged ends a command with exit code 2 and one line that names it. Exit code 1 is for work that must be fixed."""
import json
import os
import subprocess
import sys

from xml.etree import ElementTree

import pytest
from shapely.geometry import Polygon

from design_os_brand import cli, dieline, record as rec, schema, tokens, validation
from shipped import LABEL, ROOT, change, copy, surface_of


@pytest.fixture
def jar(tmp_path):
    return copy(LABEL, tmp_path)


def gone(part):
    return lambda jar: (jar / part(jar)).unlink()


def written(part, text):
    return lambda jar: (jar / part(jar)).write_bytes(text if isinstance(text, bytes) else text.encode())


def edited(function):
    return lambda jar: change(jar, layout(jar), function)


def layout(jar):
    return surface_of(jar)["layout"]


def cut(jar):
    return surface_of(jar)["dieline"]["svg"]


def master(jar):
    return rec.load(jar)["mark"]["master"]


def record(jar):
    return rec.FILE


def planned(jar, poses):
    (jar / "poses.json").write_bytes(poses)
    change(jar, rec.FILE, lambda d: d["surfaces"][0].update(poses="poses.json"))


def artwork(jar):
    return surface_of(jar)["artwork"]


def swapped(old, new):
    """The artwork of the jar with one note changed on every text."""
    def fault(jar):
        path = jar / artwork(jar)
        text = path.read_text(encoding="utf-8")
        assert old in text
        path.write_text(text.replace(old, new), encoding="utf-8")
    return fault


SVG = '<svg xmlns="http://www.w3.org/2000/svg"{}><g id="CUT">{}</g></svg>'
FAULTS = {
    "record in another encoding": (written(record, "é".encode("utf-16")), "status", "brand.json is not text in UTF-8"),
    "no layout": (gone(layout), "compose", "layout.json"),
    "layout cut short": (written(layout, '{"items": ['), "compose", "layout.json is not valid JSON at line 1"),
    "layout that is a list": (written(layout, "[]"), "compose", "layout.json needs one object"),
    "layout in another encoding": (written(layout, "é".encode("latin-1")), "compose", "layout.json is not text in UTF-8"),
    "size in quotes": (edited(lambda d: d["items"][1].update(size_mm="7")), "compose", "layout.json: text: size_mm must be a number"),
    "place that is no number": (edited(lambda d: d["items"][0].update(x=float("nan"))), "compose", "layout.json: mark: x must be a number"),
    "lines that are one text": (edited(lambda d: d["items"][1].update(lines="Trà")), "compose", "layout.json: text: lines must be a list of text"),
    "size of nothing": (edited(lambda d: d["items"][1].update(size_mm=0)), "compose", "layout.json: text: size_mm must be a number above 0"),
    "mark narrower than nothing": (edited(lambda d: d["items"][0].update(width=-20)), "compose", "layout.json: mark: width must be a number above 0"),
    "line without words": (edited(lambda d: d["items"][1].update(lines=["Trà", " "])), "compose", "layout.json: text: lines must be a list of text"),
    "colour that is a list": (edited(lambda d: d["items"][1].update(colour=["a"])), "compose", "layout.json: text: colour must be text"),
    "kind that is a list": (edited(lambda d: d["items"][1].update(kind=["text"])), "compose", "layout.json: kind must be one of"),
    "new colours that are a list": (edited(lambda d: d["items"][0].update(recolour=["a"])), "compose", "layout.json: mark: recolour must be"),
    "item that is a text": (edited(lambda d: d["items"].append("mark")), "compose", "layout.json: each item must be an object"),
    "flood without a colour": (edited(lambda d: d["floods"][0].pop("colour")), "compose", "layout.json: flood needs colour"),
    "flood with a field nobody reads": (edited(lambda d: d["floods"][0].update(opacity=0.5)), "compose", "layout.json: flood has an unknown field opacity"),
    "no dieline yet": (gone(cut), "compose", "run `design-os-brand box` first"),
    "dieline cut short": (written(cut, "<svg"), "compose", "dieline.svg is not valid SVG"),
    "dieline without a viewBox": (written(cut, SVG.format("", "")), "artwork", "dieline.svg needs a viewBox"),
    "dieline with a line that has no end": (written(cut, SVG.format(' viewBox="0 0 9 9"', '<line x1="1" y1="1"/>')), "artwork", "dieline.svg: something in the CUT layer"),
    "dieline with a line that ends nowhere": (written(cut, SVG.format(' viewBox="0 0 9 9"', '<line x1="1" y1="1" x2="nan" y2="1"/>')), "artwork", "dieline.svg: something in the CUT layer"),
    "dieline on a page of no size": (written(cut, SVG.format(' viewBox="0 0 nan 9"', "")), "artwork", "dieline.svg needs a viewBox"),
    "artwork text turned by no number": (swapped(' data-weight=', ' data-turn="x" data-weight='), "artwork", "data-turn must be a number"),
    "artwork text with an empty spacing": (swapped(' data-spacing="0"', ' data-spacing=""'), "artwork", "data-spacing must be a number"),
    "artwork text with no words": (swapped(' data-text="Muối ớt giã"', ' data-text=""'), "artwork", "artwork.svg: a text has no words"),
    "artwork text of a size below zero": (swapped(' data-size-mm="', ' data-size-mm="-'), "artwork", "data-size-mm must be a number above 0"),
    "artwork text without a size": (swapped(" data-size-mm=", " data-size="), "artwork", "needs data-size-mm"),
    "artwork text in a font that nobody named": (swapped(' data-font="', ' data-font="un'), "artwork", "no font with the role un"),
    "artwork text of the label without a language": (swapped(" data-lang=", " data-tongue="), "artwork", "needs data-lang"),
    "poses in another encoding": (lambda jar: planned(jar, "é".encode("utf-16")), "artwork", "poses.json is not text in UTF-8"),
    "no mark": (gone(master), "mark", "master.svg"),
    "mark cut short": (written(master, "<svg"), "mark", "master.svg: the file is not valid SVG"),
    "mark in another encoding": (written(master, "<svg>é</svg>".encode("latin-1")), "mark", "master.svg is not text in UTF-8"),
}


@pytest.mark.parametrize("fault, command, words", FAULTS.values(), ids=FAULTS)
def test_the_command_cannot_run_and_names_the_file(jar, capsys, fault, command, words):
    fault(jar)
    assert cli.main(["-C", str(jar), command]) == 2
    told = capsys.readouterr().err
    assert told.startswith("cannot run: ") and words in told and len(told.strip().splitlines()) == 1


def test_a_folder_in_the_place_of_a_file(jar, capsys):
    (jar / layout(jar)).unlink()
    (jar / layout(jar)).mkdir()
    assert cli.main(["-C", str(jar), "compose"]) == 2
    assert "layout.json" in capsys.readouterr().err


def test_a_damaged_receipt_asks_for_the_check_again(jar):
    from design_os_brand import gates
    data = rec.load(jar)
    (jar / "checks").mkdir(exist_ok=True)
    whole = {"ok": True, "files": [], "sections_sha256": rec.canonical_digest(gates._check_view(data, "mark"))}
    rows = (json.dumps({**whole, "result": {"surfaces": surfaces}}) for surfaces in (None, [{"blanks": ["a"]}], [{"surface": "a", "blanks": None}]))
    for text in ("{", "[]", "{}", *rows):
        (jar / "checks/mark.json").write_text(text, encoding="utf-8")
        with pytest.raises(gates.GateError, match="run it again with `design-os-brand mark`"):
            gates._require_receipt(jar, data, "mark")


def test_files_that_the_tool_made_are_old_when_they_cannot_be_read(jar):
    ident, damaged = surface_of(jar)["id"], "é".encode("latin-1")
    for file in (f"proof/{ident}.svg", artwork(jar), "tokens/brand.tokens.json"):
        (jar / file).parent.mkdir(exist_ok=True)
        (jar / file).write_bytes(damaged)
    assert any(line.startswith("artwork-current: ") for line in validation._artwork(jar))
    assert not tokens.check(jar)["ok"]


def test_a_folder_called_brand_json_is_a_problem_and_not_a_traceback(jar):
    (jar / rec.FILE).unlink()
    (jar / rec.FILE).mkdir()
    line, = validation.judge(jar)["problems"]
    assert line.startswith("record: ") and "brand.json" in line


def test_the_script_of_the_skill_cannot_run_on_a_file(tmp_path):
    (tmp_path / "brand").write_text("")
    done = subprocess.run([sys.executable, str(ROOT / "skills/es-brand-identity/validate.py"), "--repo-root", str(ROOT), str(tmp_path / "brand")],
                          capture_output=True, text=True)
    assert done.returncode == 2 and done.stderr.startswith("cannot run: ") and len(done.stderr.splitlines()) == 1


def test_a_folder_in_the_place_of_the_token_file_is_no_token_file(jar):
    file = jar / tokens.FILE
    file.unlink(missing_ok=True)
    file.mkdir(parents=True)
    assert not tokens.check(jar)["ok"]


def test_only_what_is_printed_has_a_proof_to_grow_old(jar):
    assert validation._drawn(jar)
    change(jar, rec.FILE, lambda d: [s.update(material="screen") for s in d["surfaces"]])
    assert validation._drawn(jar) == []


def test_no_weight_in_the_layout_is_the_weight_of_the_font(jar):
    change(jar, layout(jar), lambda d: d["items"][1].update(weight=None))
    assert cli.main(["-C", str(jar), "compose"]) == 0
    assert 'data-weight="None"' not in (jar / artwork(jar)).read_text(encoding="utf-8")


def test_a_text_that_is_no_label_needs_no_language(jar):
    from design_os_brand import artwork as checked
    path = jar / artwork(jar)
    path.write_text(path.read_text(encoding="utf-8").replace(' data-label="" data-lang="vi"', ' data-label=""'), encoding="utf-8")
    assert 'data-label="" />' in path.read_text(encoding="utf-8") or 'data-label=""/>' in path.read_text(encoding="utf-8")
    assert checked.load(jar, surface_of(jar)).content


def test_a_name_without_an_id_is_named():
    faces = '<g id="CUT"><line x1="0" y1="0" x2="9" y2="0"/><line x1="9" y1="0" x2="9" y2="9"/><line x1="9" y1="9" x2="0" y2="9"/><line x1="0" y1="9" x2="0" y2="0"/></g>'
    root = ElementTree.fromstring(f'<svg xmlns="http://www.w3.org/2000/svg">{faces}<g id="NAMES"><circle cx="4" cy="4"/></g></svg>')
    with pytest.raises(dieline.DielineError, match="a circle in the NAMES layer has no id"):
        dieline._by_points([Polygon([(0, 0), (9, 0), (9, 9), (0, 9)])], root, {"width": 9, "height": 9})


@pytest.mark.parametrize("value", [float("nan"), float("inf"), float("-inf")])
def test_a_number_that_is_not_one_is_refused(value):
    """Every comparison with NaN is false, so each limit would pass."""
    assert schema.check({"type": "number", "exclusiveMinimum": 0}, value) == ["/: must be a number"]
    assert schema.check({"type": "integer"}, value) == ["/: must be a whole number"]


def test_a_reader_that_stops_early_is_no_error():
    """`design-os-brand --json limits | head -1` used to end with a traceback."""
    done = subprocess.Popen([sys.executable, "-c", "import sys; from design_os_brand import cli; sys.stdin.readline(); sys.exit(cli.main(['--json', 'limits']))"],
                            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env={**os.environ, "PYTHONPATH": str(ROOT / "src")})
    done.stdout.close()
    done.stdin.write(b"\n")
    done.stdin.close()
    assert done.stderr.read() == b"" and done.wait(30) == 0


def test_an_id_that_no_output_can_hold_does_not_end_the_server(tmp_path):
    asked = "".join(json.dumps({"jsonrpc": "2.0", "id": ident, "method": "ping"}) + "\n" for ident in ("\ud800", 2))
    done = subprocess.run([sys.executable, "-m", "design_os_brand.mcp", "--workspace", str(tmp_path)], input=asked, capture_output=True, text=True,
                          env={**os.environ, "PYTHONPATH": str(ROOT / "src")}, timeout=30)
    assert [json.loads(line)["id"] for line in done.stdout.splitlines()] == ["\ud800", 2] and done.returncode == 0
