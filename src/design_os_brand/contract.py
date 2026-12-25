"""The generated contract an agent reads: every command, field, choice and limit, taken from the running source."""
import argparse
import hashlib
import json
from pathlib import Path

from design_os_brand import cli, compose, dieline, gates, goods, kit, label, launch, limits, record as rec, validation

HERE = Path(__file__).parent
FLOOD = ({"panels", "colour"}, set())
DRAWN = ("SVG in mm with the layers CUT, CREASE, PLEAT, PERF (rows of small cuts to tear), GLUE and NAMES; NAMES holds one <circle id=PANEL cx= cy=> inside "
         "each panel. A glue flap is a panel called `glue` or `glue-...`; the outline in GLUE is only for the reader. size_mm is the flat form from "
         "cut line to cut line, without the empty margin of the file. examples/lung-deo/climb holds a whole one")
FORM = "the id of one of the mark's forms, for a surface where the master is too fine; without it the surface carries the master"
ONLY = ("why nothing but the mark goes on it, for a stamp or a sign; then no check waits for a dieline or artwork, and `mark` measures it. "
        "Take the nearest `process` and write the smallest line of the maker into `printer_limits`")
POSES = ("a JSON file with the positions a drawn pack opens through: {poses: [{name, turn, tilt, packs: [{id, surface, root, at, across, down, "
         "folds {panel: degrees}, hide, layer, layers, shades, inside}], shapes: [{points, fill, edge, shade, layer}], glued: [[pack:flap, pack:wall]], "
         "through: [[pack:panel, pack:panel]]}]}. Space is (across, away from you, up) in mm. root is the panel that stays put, at is its top left corner, "
         "across and down are the ways its x and y run, each of length 1. folds names each panel that is turned and how far from the one it hangs on: 0 is flat, "
         "90 a box corner with the print outside, a minus sign the other way; a panel left out stays flat. turn and tilt move the viewer. `check artwork` folds every position and reports "
         "panels that cut through each other and flaps that miss their wall")
TURN = "degrees, clockwise, from 0 up to 360; x and y stay the top left corner of what is seen, or the start of the baseline for text"
PLACE = ("mm from the top left corner of the panel named, x to the right and y down on the flat dieline; for a scene, of the first panel in `panels`. "
         "A drawing or a mark is placed by its own top left corner, text by its baseline; size_mm of text is its font size. A drawing may hold filled "
         "shapes only, no strokes. `box` prints the size of every panel, and a flat label has one panel, front. examples/lung-deo/box/layout.json is a whole layout")
BLANK = "write its name in square brackets, such as [SỐ CÔNG BỐ]. The proof sheet counts the blanks and the packaging gate waits for them"
SEVENTH = ("launch is asked for only when the record holds voice, drawings, pictures, goods, launch, motion or places. It waits for "
           f"{', '.join(gates.AFTER[gates.LAUNCH][:-1])} and {gates.AFTER[gates.LAUNCH][-1]}, not for the packaging")
WAYS = {"at-least": "at least", "at-most": "at most", "equal": "exactly"}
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
    return rec.schema()["properties"]


def _told(rules):
    """What one part of the record holds, in the shape in which it is written. A name that ends in ? may be left out."""
    if "$ref" in rules:
        name = rules["$ref"].rsplit("/", 1)[1]
        return {"text": "text", "texts": ["text"], "id": "id: a-z, 0-9 and -", "path": "file in the brand folder", "made": "a .jpg or .png in the brand folder that the tool writes", "sha256": "sha256"}[name]
    if "enum" in rules or "const" in rules:
        return "|".join(one if isinstance(one, str) else json.dumps(one) for one in rules.get("enum", [rules.get("const")]))
    if rules["type"] == "object":
        return {name if name in rules["required"] else f"{name}?": _told(part) for name, part in rules["properties"].items()}
    if rules["type"] == "array":
        one = rules["items"]
        if one.get("type") in ("number", "integer"):
            return f"{rules['minItems']} numbers" + (f", {one['minimum']} to {one['maximum']}" if "maximum" in one else ", above 0" if "exclusiveMinimum" in one else "")
        return [_told(one)]
    if "pattern" in rules:
        return "day such as 2027-01-31" if "\\d{4}" in rules["pattern"] else "language code such as vi"
    return rules["type"]


def _record():
    return {name: _told(part) for name, part in _shape().items() if name not in ("format", "approvals")}


def _surface():
    return {"dieline style": list(dieline.STYLES), "dieline style drawn": DRAWN, "mark_form": FORM, "only_mark": ONLY, "poses": POSES}


def _limits():
    """Each limit once. Those that differ by material, by process or by picture share a line, because there are many."""
    rows, goods, sizes, kinds = {}, {}, {}, limits.MATERIALS
    for key, row in limits.table().items():
        said = f"{float(row['value']):g}"
        if key.startswith("goods-smallest-"):
            what, process = key.removeprefix("goods-smallest-").split("-", 1)
            goods.setdefault(process, {})[what] = f"{said} {row['unit']}"
        elif key.startswith("picture-"):
            name, side = key.removeprefix("picture-").rsplit("-", 1)
            sizes.setdefault(name.removesuffix("-safe"), {})[f"free of words, {side}" if name.endswith("-safe") else side] = f"{said}{' %' if row['unit'] == 'percent' else ''}"
        elif stuff := next((one for one in kinds if f"-{one}" in key), None):
            name, rest = key.split(f"-{stuff}", 1)
            head = f"{name}, {WAYS[row['compare']]}, {row['unit']}"
            rows[head] = "; ".join(filter(None, [rows.get(head), f"{stuff}{rest} {said}"]))
        else:
            rows[key] = f"{WAYS[row['compare']]} {said} {row['unit']}".strip()
    return {"limits": rows, "clothes and goods, at least": goods,
            "pictures for channels, width x height in px": {
                name: " x ".join(size.pop(side) for side in ("width", "height")) + "".join(f"; {what} {v}" for what, v in size.items()) for name, size in sizes.items()}}


def data():
    layout = {"floods": _fields(FLOOD), "scenes": _fields(compose.SCENE),
              **{f"items, kind {kind}": _fields(pair) for kind, pair in compose.FIELDS.items()}, "turn": TURN, "x and y": PLACE,
              "label, on a text item": label.FIELDS, "a fact nobody has given": BLANK}
    return {"source_sha256": source_hash(),
            "commands: design-os-brand [-C FOLDER] [--json] ...": _commands(),
            "exit codes": {"0": "fine", "1": "something must be fixed", "2": "the command cannot run"},
            "an owner's gate": {gate: {"waits for": list(gates.CHECKS[gate]), "opens again when these parts change, or a file they name": gates.SECTIONS[gate]}
                                for gate in [*gates.GATES, gates.LAUNCH]},
            "the seventh gate": SEVENTH, "places, and goods": " ".join(f"{kit.__doc__} {goods.__doc__}".split()),
            "launch table": {"about": launch.__doc__.strip().replace("\n", " "), "fields": _told(launch.schema())},
            "validate, in this order": [list(stage) for stage in validation.STAGES],
            "brand.json, part by part": _record(),
            "a name with ? may be left out": "format and approvals are written by the tool only",
            "surface": _surface(), "layout file": layout, "build spec": SPEC,
            **_limits()}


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
