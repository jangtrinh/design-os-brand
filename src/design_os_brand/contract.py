"""The generated contract an agent reads: every command, field, choice and limit, taken from the running source."""
import argparse
import hashlib
import json
from pathlib import Path

from design_os_brand import cli, compose, dieline, gates, limits, validation

HERE = Path(__file__).parent
FLOOD = ({"panels", "colour"}, set())
DRAWN = "SVG in mm with the layers CUT, CREASE, PLEAT, PERF (rows of small cuts to tear), GLUE and NAMES; NAMES holds one <circle id=PANEL cx= cy=> inside each panel"
FORM = "the id of one of the mark's forms, for a surface where the master is too fine; without it the surface carries the master"
POSES = ("a JSON file with the positions a drawn pack opens through: {poses: [{name, turn, tilt, packs: [{id, surface, root, at, across, down, "
         "folds {panel: degrees}, hide, layer, layers, shades, inside}], shapes: [{points, fill, edge, shade, layer}], glued: [[pack:flap, pack:wall]], "
         "through: [[pack:panel, pack:panel]]}]}. 90 is a box corner with the print outside. `check artwork` folds every position and reports "
         "panels that cut through each other and flaps that miss their wall")
TURN = "degrees, clockwise, from 0 up to 360; x and y stay the top left corner of what is seen, or the start of the baseline for text"
SPEC = "record, layouts {file in the record: layout}, optional drawings (folder with the fonts and SVG files)"


def _digest(data):
    return hashlib.sha256(data).hexdigest()


def source_hash():
    files = sorted(p for p in HERE.rglob("*") if p.suffix in (".py", ".json"))
    return _digest(b"".join(p.relative_to(HERE).as_posix().encode() + b"\0" + p.read_bytes() for p in files))


def _word(action):
    """One argument as a person writes it. Built here, because argparse words it differently in each Python version."""
    value = "|".join(action.choices) if action.choices else action.dest.upper()
    text = value if not action.option_strings else action.option_strings[0] + (f" {value}" if action.nargs != 0 else "")
    text += " ..." if isinstance(action, argparse._AppendAction) else ""
    return text if action.required else f"[{text}]"


def _commands():
    subs = next(a for a in cli.parser()._actions if isinstance(a, argparse._SubParsersAction))
    about = {a.dest: a.help for a in subs._choices_actions}
    return {" ".join([name, *(_word(a) for a in sub._actions if a.dest != "help")]): about[name] for name, sub in subs.choices.items()}


def _fields(pair):
    return {"needs": sorted(pair[0]), "may": sorted(pair[1])}


def _shape():
    return json.loads((HERE / "data/brand-record.schema.json").read_text(encoding="utf-8"))["properties"]


def _surface():
    fields = _shape()["surfaces"]["items"]["properties"]
    return {"material": fields["material"]["enum"], "process": fields["process"]["enum"], "dieline style": list(dieline.STYLES),
            "dieline style drawn": DRAWN, "mark_form": FORM, "poses": POSES}


def data():
    layout = {"floods": _fields(FLOOD), "scenes": _fields(compose.SCENE),
              **{f"items, kind {kind}": _fields(pair) for kind, pair in compose.FIELDS.items()}, "turn": TURN}
    return {"source_sha256": source_hash(),
            "commands: design-os-brand [-C FOLDER] [--json] ...": _commands(),
            "exit codes": {"0": "fine", "1": "something must be fixed", "2": "the command cannot run"},
            "checks an owner's gate waits for": {gate: list(gates.CHECKS[gate]) for gate in gates.GATES},
            "validate, in this order": [list(stage) for stage in validation.STAGES],
            "mark.forms, one or more": {"needs": _shape()["mark"]["properties"]["forms"]["items"]["required"]},
            "surface": _surface(), "layout file": layout, "build spec": SPEC,
            "limits": {key: float(row["value"]) for key, row in limits.table().items()}}


def _body(value):
    """Valid JSON with one line for each entry, so a person and a diff can both read it."""
    def flat(v):
        return json.dumps(v, ensure_ascii=False)
    parts = [f"{flat(key)}: {{\n" + ",\n".join(f"  {flat(k)}: {flat(v)}" for k, v in part.items()) + "\n }" if isinstance(part, dict)
             else f"{flat(key)}: {flat(part)}" for key, part in value.items()]
    return "{\n " + ",\n ".join(parts) + "\n}"


def text():
    body = _body(data())
    return (f"<!-- sha256: {_digest(body.encode())} -->\n# Generated contract\n\n"
            f"Do not edit. Made by `scripts/skill_files.py` from the source. Limits come from the knowledge pack.\n\n```json\n{body}\n```\n")


def current(path):
    path = Path(path)
    return path.is_file() and not path.is_symlink() and path.read_text(encoding="utf-8") == text()
