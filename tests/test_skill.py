"""The skill folder: its shape, its rules and their homes, and every generated copy."""
import importlib.util
import json
import re
import shutil
import subprocess
import sys

import pytest
from PIL import Image
from PIL.PngImagePlugin import PngInfo

from design_os_brand import contract, pictures, shots, validation
from shipped import FOLDERS, ROOT

SKILL = ROOT / "skills/es-brand-identity"
PAGES = [*SKILL.glob("*.md"), *(ROOT / n for n in ("README.md", "AGENTS.md", "CLAUDE.md", "llms.txt", "ATTRIBUTION.md", "CHANGELOG.md", "docs/spec.md"))]


def read(name):
    return (SKILL / name).read_text(encoding="utf-8")


def script(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / f"scripts/{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_the_guide_is_short_and_says_when_to_use_it():
    text = read("SKILL.md")
    assert len(text.splitlines()) <= 120
    head = text.split("---\n")[1]
    assert re.search(rf"^name: {SKILL.name}$", head, re.M)
    about = re.search(r'^description: "(.*)"$', head, re.M)[1]
    assert about.startswith("Use when ") and len(about) <= 200


def test_the_guide_names_every_file_and_every_link_works():
    links = set(re.findall(r"\]\((?!http)([^)#]+)\)", read("SKILL.md")))
    files = {p.relative_to(SKILL).as_posix() for p in SKILL.rglob("*") if p.is_file() and p.suffix != ".pyc"} - {"SKILL.md"}
    assert files == links
    for page in PAGES:
        for link in re.findall(r"\]\((?!http)([^)#]+)\)", page.read_text(encoding="utf-8")):
            assert (page.parent / link).exists(), f"{page.name}: {link}"


def test_every_rule_has_three_parts_and_a_home():
    looks = set(re.findall(r"^\| ([LK]\d+)\b", read("look.md"), re.M))
    rules = re.split(r"^## \d+\. ", read("rules.md"), flags=re.M)[1:]
    named = set()
    for rule in rules:
        assert all(rule.count(f"\n{part}") == 1 for part in ("Statement: ", "Keep it (API): ", "Rejected when: ")), rule
        why = rule.split("Rejected when: ")[1]
        home = {n for n in re.findall(r"`([\w-]+)`", why) if n in {"contract", *validation.NAMES}} | (set(re.findall(r"[LK]\d+", why)) & looks)
        assert home, rule
        named |= home
    assert {"contract", *validation.NAMES} <= named
    assert {name for name in looks if name[0] == "K" or int(name[1:]) > 5} <= named


def test_the_look_page_lists_what_the_command_measures():
    measured = read("look.md").split("## Measured by look.py")[1].split("## ")[0]
    assert re.findall(r"^\| (L\d+) \|", measured, re.M) == re.findall(r'\("(L\d+)", ', (ROOT / "src/design_os_brand/pictures.py").read_text())
    assert f"{pictures.ALLOWED_MM2:g} square mm" in measured


def test_strangers_judge_the_mark_and_the_name():
    page = " ".join(read("look.md").split())
    for words in ("two fresh viewers", "no name and no story", "upright, mirrored, upside down, turned and small", "One crude reading", "reads the name aloud",
                  "needs a reason a stranger can see"):
        assert words in page, words


def test_the_header_of_validate_names_every_check():
    head = read("validate.py").split('"""')[1]
    assert all(re.search(rf"\b{name}\b", head) for name in ("contract", *validation.NAMES))


@pytest.mark.parametrize("name", ["build.py", "validate.py", "look.py"])
def test_a_command_explains_itself(name):
    done = subprocess.run([sys.executable, str(SKILL / name), "--help"], capture_output=True, text=True)
    assert done.returncode == 0 and "Exit code 0" in done.stdout


def test_generated_files_and_bundles_are_current(capsys):
    assert script("skill_files").main(["--check"]) == 0, capsys.readouterr().out
    assert script("sync_host_bundles").main(["--check"]) == 0, capsys.readouterr().out


def test_an_edited_contract_reference_or_example_is_noticed(tmp_path, monkeypatch, capsys):
    tool = script("skill_files")
    (tmp_path / "skills").mkdir()
    for name in ("examples", "knowledge", "skills/es-brand-identity"):
        shutil.copytree(ROOT / name, tmp_path / name)
    for name in ("README.md", "ATTRIBUTION.md"):
        shutil.copyfile(ROOT / name, tmp_path / name)
    monkeypatch.setattr(tool, "ROOT", tmp_path)
    monkeypatch.setattr(tool, "SKILL", tmp_path / "skills/es-brand-identity")
    assert tool.main([]) == 0 and tool.main(["--check"]) == 0
    example, reference = next(tool.SKILL.glob("examples/*.json")), next(tool.SKILL.glob("references/*.md"))
    for path in (tool.SKILL / "contract.md", example, reference):
        kept = path.read_text(encoding="utf-8")
        path.write_text(kept + "\n", encoding="utf-8")
        capsys.readouterr()
        assert tool.main(["--check"]) == 1 and path.name in capsys.readouterr().out
        path.write_text(kept, encoding="utf-8")
    (tool.SKILL / "examples/gone.json").write_text("{}", encoding="utf-8")
    assert tool.main(["--check"]) == 1 and "no longer made" in capsys.readouterr().out


def test_the_front_page_drops_a_picture_when_its_pack_changes(tmp_path):
    tool, folder = script("gallery"), tmp_path / "lung-deo"
    shutil.copytree(ROOT / "examples/lung-deo", folder)
    for old in folder.glob("stage/*.jpg"):
        old.unlink()
    assert list(tool.current(folder)) == []

    def rendered(scene):
        note = PngInfo()
        note.add_text("made_from", shots.digest(folder, scene))
        Image.new("RGB", (60, 40), "#55a64a").save(tmp_path / "shot.png", pnginfo=note)
        return tmp_path / "shot.png"
    climb, tea = (folder / f"stage/{name}.json" for name in ("climb", "tea"))
    shot, other = (tool.keep(folder, scene, rendered(scene)) for scene in (climb, tea))
    assert list(tool.current(folder)) == [shot, other]
    late = rendered(climb)
    artwork = folder / "climb/artwork.svg"
    artwork.write_text(artwork.read_text(encoding="utf-8").replace("</svg>", '<path d="M0 0h1v1Z" fill="#235142"/></svg>'), encoding="utf-8")
    assert list(tool.current(folder)) == [other]
    with pytest.raises(SystemExit, match="changed after it was rendered"):       # it shows the drawing of before
        tool.keep(folder, climb, late)
    Image.new("RGB", (60, 40)).save(tmp_path / "edited.png")
    with pytest.raises(SystemExit, match="does not say what it was made from"):
        tool.keep(folder, climb, tmp_path / "edited.png")
    (folder / "stage/tea.json").write_text((folder / "stage/tea.json").read_text(encoding="utf-8") + "\n", encoding="utf-8")
    assert list(tool.current(folder)) == [other]                                 # an empty line in the scene moves nothing
    (folder / "stage/tea.json").write_text(json.dumps({**json.loads((folder / "stage/tea.json").read_text(encoding="utf-8")), "table": "#102030"}), encoding="utf-8")
    assert list(tool.current(folder)) == []


def test_a_picture_follows_the_helpers_of_its_maker_and_every_drawing_it_does_not_name(tmp_path):
    folder = tmp_path / "cham-pha"
    shutil.copytree(ROOT / "examples/cham-pha", folder)
    stage = folder / "stage"
    stage.mkdir(exist_ok=True)
    (stage / "maker.py").write_text("import json\nimport helper, bpy  # noqa: E402\nfrom other import cloth\nimport third as ware  # noqa\n", encoding="utf-8")
    for name in ("helper", "other", "third", "unused"):
        (stage / f"{name}.py").write_text("size = 1\n", encoding="utf-8")
    scene = stage / "table.json"
    scene.write_text(json.dumps({"items": [{"maker": "stage/maker.py"}]}), encoding="utf-8")
    names = {path.relative_to(folder.resolve()).as_posix() for path in shots.sources(folder.resolve(), scene.resolve())[0]}
    assert names >= {"stage/maker.py", "stage/helper.py", "stage/other.py", "stage/third.py", "label/artwork.svg"} and "stage/unused.py" not in names
    scene.write_text(json.dumps({"items": [{"maker": "stage/maker.py", "label": "jar-label", "geometry": "stage/unused.py"}]}), encoding="utf-8")
    assert "stage/unused.py" in {path.relative_to(folder.resolve()).as_posix() for path in shots.sources(folder.resolve(), scene.resolve())[0]}


def test_the_brand_page_is_dropped_when_a_rule_or_the_range_changes(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT / "studio"))
    import board
    folder = tmp_path / "lung-deo"
    shutil.copytree(ROOT / "examples/lung-deo", folder)
    Image.new("RGB", (240, 150), "#e6ebdf").save(tmp_path / "shot.png")
    shot, drawn = board.main(folder, tmp_path / "shot.png")
    assert board.current(folder) == shot and drawn.startswith(b"\x89PNG")
    kept = (folder / "brand.json").read_text(encoding="utf-8")
    data = json.loads(kept)
    data["approvals"] = []
    (folder / "brand.json").write_text(json.dumps(data), encoding="utf-8")
    assert board.current(folder) == shot
    data["rules"][0]["statement"] += " mãi"
    (folder / "brand.json").write_text(json.dumps(data), encoding="utf-8")
    assert board.current(folder) is None
    (folder / "brand.json").write_text(kept, encoding="utf-8")
    artwork = folder / "climb/artwork.svg"
    artwork.write_text(artwork.read_text(encoding="utf-8").replace("</svg>", '<path d="M0 0h1v1Z" fill="#235142"/></svg>'), encoding="utf-8")
    assert board.current(folder) is None
    with pytest.raises(SystemExit, match="take it again"):
        board.main(folder)


def test_an_old_extra_or_linked_bundle_file_is_noticed(tmp_path, monkeypatch, capsys):
    tool = script("sync_host_bundles")
    shutil.copytree(SKILL, tmp_path / tool.SKILL)
    shutil.copyfile(ROOT / "pyproject.toml", tmp_path / "pyproject.toml")
    (tmp_path / "docs").mkdir()
    shutil.copyfile(ROOT / "docs/favicon.svg", tmp_path / "docs/favicon.svg")
    monkeypatch.setattr(tool, "ROOT", tmp_path)
    assert tool.main(["--check"]) == 1 and tool.main([]) == 0 and tool.main(["--check"]) == 0
    page = tmp_path / "bundles/codex" / tool.SKILL / "rules.md"
    page.write_text("changed", encoding="utf-8")
    assert tool.main(["--check"]) == 1 and tool.main([]) == 0
    (page.parent / "extra.md").write_text("x", encoding="utf-8")
    assert tool.main(["--check"]) == 1 and tool.main([]) == 0 and not (page.parent / "extra.md").exists()
    page.unlink()
    page.symlink_to(SKILL / "rules.md")
    assert tool.main(["--check"]) == 1 and tool.main([]) == 0 and not page.is_symlink() and tool.main(["--check"]) == 0


def test_there_is_one_example_for_each_brand():
    made = {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in (SKILL / "examples").glob("*.json")}
    assert len(made) >= 2 and set(made) == {folder.name for folder in FOLDERS}
    for name, spec in made.items():
        assert spec["record"]["approvals"] == [] and spec["drawings"] == f"examples/{name}"


def test_the_contract_is_short_and_reads_as_json():
    body = re.search(r"```json\n(.*)\n```", read("contract.md"), re.S)[1]
    data = json.loads(body)
    assert data["source_sha256"] == contract.source_hash() and len(body.splitlines()) < 200


def test_pages_use_plain_words():
    banned = re.compile(r"—|–|\b(seamless|powerful|robust|cutting-edge|delve|crucial|pivotal|showcase|vibrant|stunning|print-safe|open source)\b", re.I)
    for page in PAGES:
        found = [m[0] for m in banned.finditer(page.read_text(encoding="utf-8")) if m[0].lower() != "open source" or page.name != "ATTRIBUTION.md"]
        assert not found, f"{page.name}: {found}"


def test_no_page_holds_a_path_from_this_machine():
    for page in [*PAGES, *SKILL.rglob("*.md"), *SKILL.rglob("*.json"), *(ROOT / "bundles").rglob("*.json")]:
        assert not re.search(r"/Users/|/home/|/private/", page.read_text(encoding="utf-8")), page
