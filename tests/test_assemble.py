"""One spec file builds a whole brand folder, or leaves nothing behind."""
import copy as copies
import json
import subprocess
import sys

import pytest

from design_os_brand import assemble, dieline, own_files, record as rec, validation
from shipped import FOLDERS, LABEL, ROOT, copy, needs_press, surface_of

SKILL = ROOT / "skills/es-brand-identity"


@pytest.fixture
def source(tmp_path):
    return copy(LABEL, tmp_path / "source")


@pytest.fixture
def spec(source):
    return assemble.spec_of(source, "somewhere")


@needs_press
@pytest.mark.parametrize("folder", FOLDERS, ids=lambda f: f.name)
def test_an_example_builds_from_its_spec_and_passes_validate(folder, tmp_path):
    source = copy(folder, tmp_path / "source")
    lines, good = assemble.build(json.loads(json.dumps(assemble.spec_of(source, "x"))), source, tmp_path / "new")
    assert good, lines
    assert validation.judge(tmp_path / "new")["problems"] == []
    surface = surface_of(source)
    assert (tmp_path / "new" / surface["artwork"]).read_bytes() == (source / surface["artwork"]).read_bytes()
    made = json.loads((tmp_path / "new" / own_files.MADE).read_text(encoding="utf-8"))
    assert {line["tool"] for line in made.values()} == {"motion.py", "film.py", "site.py"}
    assert [own_files.kept(tmp_path / "new", line["tool"], tmp_path / "new" / name) for name, line in made.items()] == [None] * len(made)


def test_a_spec_never_carries_an_approval(source, spec, tmp_path):
    assert spec["record"]["approvals"] == []
    data = rec.load(source)
    entry = {"gate": "foundation", "who": data["identity"]["owners"][0]}
    spec["record"]["approvals"] = [entry]
    with pytest.raises((assemble.SpecError, rec.RecordError)):
        assemble.build(spec, source, tmp_path / "new")


@pytest.mark.parametrize("change, words", [
    (lambda s: s.update(extra=1), "nothing else"), (lambda s: s.pop("layouts"), "layouts"), (lambda s: s["record"].pop("taste"), "taste"),
    (lambda s: s.update(layouts={}), "needs a dieline"), (lambda s: s["record"]["mark"].update(master="mark/none.svg"), "mark/none.svg"),
    (lambda s: s["record"]["surfaces"][0].pop("process"), "process")])
def test_an_unclear_spec_is_refused_before_anything_is_written(source, spec, tmp_path, change, words):
    broken = copies.deepcopy(spec)
    change(broken)
    with pytest.raises(assemble.SpecError, match=words):
        assemble.build(broken, source, tmp_path / "out/new")
    assert not (tmp_path / "out").exists()


def test_a_stop_in_the_middle_leaves_nothing(source, spec, tmp_path, monkeypatch):
    def stop(*_):
        raise dieline.DielineError("no box today")
    monkeypatch.setattr(dieline, "generate", stop)
    with pytest.raises(dieline.DielineError):
        assemble.build(spec, source, tmp_path / "out/new")
    assert list((tmp_path / "out").iterdir()) == []


def test_a_folder_that_exists_is_never_touched(source, spec):
    with pytest.raises(assemble.SpecError, match="already exists"):
        assemble.build(spec, source, source)


def test_a_drawn_dieline_travels_with_the_drawings(source, spec, tmp_path):
    spec["record"]["surfaces"][0]["dieline"]["style"] = dieline.DRAWN
    assert spec["record"]["surfaces"][0]["dieline"]["svg"] in assemble._needed(spec["record"], spec["layouts"], source)


def skill(command, *words):
    return subprocess.run([sys.executable, str(SKILL / command), "--repo-root", str(ROOT), *map(str, words)], capture_output=True, text=True, timeout=300)


@needs_press
def test_the_three_commands_of_the_skill_work_together(source, spec, tmp_path):
    (tmp_path / "spec.json").write_text(json.dumps(spec), encoding="utf-8")
    words = ("--spec", tmp_path / "spec.json", "--drawings", source, "--output-dir", tmp_path / "new")
    done = skill("build.py", *words)
    assert done.returncode == 0, done.stdout + done.stderr
    assert skill("build.py", *words).returncode == 2
    done = skill("validate.py", tmp_path / "new")
    assert done.returncode == 0 and done.stdout.startswith("ok\n"), done.stdout + done.stderr


def test_an_edited_contract_is_refused(source, tmp_path):
    for name in ("validate.py", "tool.py", "contract.md"):
        (tmp_path / name).write_text((SKILL / name).read_text(encoding="utf-8"), encoding="utf-8")
    page = tmp_path / "contract.md"
    page.write_text(page.read_text(encoding="utf-8").replace("bleed", "bled", 1), encoding="utf-8")
    done = subprocess.run([sys.executable, str(tmp_path / "validate.py"), "--repo-root", str(ROOT), str(source)], capture_output=True, text=True)
    first, second = done.stdout.splitlines()
    assert done.returncode == 1 and first.startswith("contract: ") and second.startswith("not judged yet: record")
