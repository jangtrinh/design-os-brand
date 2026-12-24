"""The way from A to Z: every command, file and approval it names is real, and both languages say the same."""
import json
import re

from design_os_brand import contract, gates
from shipped import ROOT

DATA = json.loads((ROOT / "docs/workflow.json").read_text(encoding="utf-8"))
SKILL = ROOT / "skills/es-brand-identity"
STEPS = DATA["steps"]


def commands(text):
    return re.findall(r"`([^`]+)`", text)


def test_the_owner_opens_every_gate_once_and_in_order():
    assert [step["gate"] for step in STEPS if "gate" in step] == [row["gate"] for row in gates.status(ROOT / "examples/lung-deo")]


def test_every_command_in_a_step_exists():
    known = {name.split()[0] for name in next(v for k, v in json.loads(contract.text().split("```json")[1].split("```")[0]).items() if k.startswith("commands"))}
    seen = set()
    for step in STEPS:
        for command in commands(step["do"]["en"]):
            words = command.split()
            if words[0] == "design-os-brand":
                name = words[3] if words[1] == "-C" else words[1]
                assert name in known, command
                seen.add(name)
            for word in words:
                if word.startswith("studio/"):
                    assert (ROOT / word).is_file(), command
    assert {"init", "status", "look", "mark", "colour", "type", "box", "compose", "check", "proof", "approve", "print", "tokens", "validate"} <= seen


def test_both_languages_name_the_same_commands_and_files():
    for step in STEPS:
        assert all(text for key in ("title", "say", "do", "makes", "done", "you") for text in step[key].values())
        for key in ("do", "makes"):
            assert sorted(commands(step[key]["en"])) == sorted(commands(step[key]["vi"])), step["title"]["en"]
        assert step["say"]["en"].count("[") == step["say"]["vi"].count("["), step["title"]["en"]


def test_each_repository_has_a_place_in_the_work():
    ids = {repo["id"] for repo in DATA["repos"]}
    named = {name for step in STEPS for name in step["with"]}
    assert named == {repo["id"] for repo in DATA["repos"] if repo["state"] == "used"} and named < ids
    assert all(1 <= repo["step"] <= len(STEPS) for repo in DATA["repos"] if repo["state"] == "next")


def test_the_front_page_and_the_skill_lead_to_it():
    front = (ROOT / "README.md").read_text(encoding="utf-8")
    assert DATA["start"]["en"] in front and "docs/workflow-map.svg" in front and "docs/quy-trinh-a-z.md" in front
    assert "(workflow.md)" in (SKILL / "SKILL.md").read_text(encoding="utf-8")
    page = (ROOT / "docs/quy-trinh-a-z.md").read_text(encoding="utf-8")
    for link in re.findall(r"\]\((?!http)([^)#]+)\)", page):
        assert (ROOT / "docs" / link).exists(), link
    assert all(step["say"]["vi"] in page for step in STEPS) and not re.search(r"/Users/|/home/|/private/", page)
