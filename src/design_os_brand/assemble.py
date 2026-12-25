"""Build a brand folder from one spec file: its record, its layouts and the drawings they need, then everything made from them."""
import json
import os
import shutil
import tempfile
from pathlib import Path

from design_os_brand import checks, compose, dieline, gates, kit, own_files, printfile, proof, record as rec

KEYS = {"record", "layouts"}


class SpecError(Exception):
    """The spec cannot be built. The message says what to change."""


def _needed(record, layouts, drawings):
    """Files that must exist before anything can be made. The launch table names files of its own."""
    names = [*gates.files_of(record, "mark"), *(f["file"] for f in record["type"]), *(h["file"] for h in record["taste"]["heroes"]),
             *(s["dieline"]["svg"] for s in record["surfaces"] if s["dieline"]["style"] == dieline.DRAWN),
             *(s["poses"] for s in record["surfaces"] if "poses" in s), *gates.files_of(record, gates.LAUNCH, drawings if rec.inside(drawings, record.get("launch", ".")).is_file() else None),
             *gates.moving_files(record, drawings)]
    for plan in layouts.values():
        names += [part["file"] for part in plan.get("scenes", []) + plan.get("items", []) if "file" in part]
    if all(rec.inside(drawings, place["file"]).is_file() for place in record.get("places", {}).get("seen_in", [])):
        names += [name for name in kit.needed(drawings, record) if rec.inside(drawings, name).is_file()]     # the kit check names the others
    return list(dict.fromkeys(names))


def spec_of(folder, drawings):
    """The spec of an existing brand folder. Approvals stay behind: they belong to the folder an owner has seen."""
    record = rec.load(folder)
    layouts = {s["layout"]: json.loads(rec.text_of(rec.inside(folder, s["layout"])))
               for s in record["surfaces"] if "layout" in s}
    return {"drawings": drawings, "record": {**record, "approvals": []}, "layouts": layouts}


def _checked(spec, drawings):
    if not isinstance(spec, dict) or not KEYS <= set(spec) or set(spec) - KEYS - {"drawings"}:
        raise SpecError("a spec holds `record`, `layouts` and optional `drawings`, and nothing else")
    record, layouts = spec["record"], spec["layouts"]
    found = rec.problems(record)
    if found:
        raise SpecError("; ".join(found))
    if record["approvals"]:
        raise SpecError("a spec cannot carry approvals; an owner gives them on the folder they have seen")
    lost = [part for part in ("taste", "mark", "colours", "pairs", "type", "surfaces") if not record.get(part)]
    if lost:
        raise SpecError(f"the record has no {', '.join(lost)}")
    if not isinstance(layouts, dict) or not all(isinstance(plan, dict) for plan in layouts.values()):
        raise SpecError("`layouts` holds one layout for each layout file named in the record")
    for surface in record["surfaces"]:
        if not {"dieline", "layout", "artwork"} <= set(surface) or surface["layout"] not in layouts:
            raise SpecError(f"surface {surface['id']} needs a dieline, an artwork path and a layout in `layouts`")
    names = _needed(record, layouts, drawings)
    lost = [name for name in names if not rec.inside(drawings, name).is_file()]
    if lost:
        raise SpecError(f"not in {drawings}: {', '.join(lost)}")
    return record, layouts, names


def _put(folder, name, text):
    path = rec.inside(folder, name)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _fill(room, drawings, record, layouts, names):
    for name in names:
        rec.inside(room, name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(rec.inside(drawings, name), rec.inside(room, name))
    own_files.carry(drawings, room, names)
    for name, plan in layouts.items():
        _put(room, name, json.dumps(plan, ensure_ascii=False, indent=1) + "\n")
    rec.save(room, record)
    lines, made = [], [s["id"] for s in record["surfaces"]]
    for surface in record["surfaces"]:
        cut = surface["dieline"]
        if cut["style"] != dieline.DRAWN:
            _put(room, cut["svg"], dieline.generate(cut["style"], cut["size_mm"]))
        compose.write(room, surface["id"])
    good = True
    for name in checks.ready(rec.load(room)):
        ok = checks.run_check(room, name)["ok"]
        good &= ok
        lines.append(f"{name}: {'pass' if ok else 'fix'}")
    files = [proof.make(room, ident) for ident in made] + [printfile.write(room, ident, draft=True) for ident in made if good]
    return lines + [f"wrote {path.relative_to(Path(room).resolve())}" for path in map(Path.resolve, files)], good


def build(spec, drawings, target):
    """Write a new folder. Returns the lines to print and whether every check passed. A stop in the middle leaves nothing behind."""
    target, drawings = Path(target), Path(drawings)
    if target.exists():
        raise SpecError(f"{target} already exists; name a new folder")
    record, layouts, names = _checked(spec, drawings)
    target.parent.mkdir(parents=True, exist_ok=True)
    room = tempfile.mkdtemp(prefix=f".{target.name}-", dir=target.parent)
    try:
        lines, good = _fill(room, drawings, record, layouts, names)
        os.chmod(room, 0o755)
        os.rename(room, target)
    finally:
        shutil.rmtree(room, ignore_errors=True)
    return lines, good
