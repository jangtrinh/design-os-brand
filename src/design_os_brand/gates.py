"""Six gates, and a seventh for a brand that goes past the pack. Each opens only from an owner's own words and closes when an approved file or value changes."""
import json
from datetime import datetime, timezone

from design_os_brand import __version__, blanks, kit, launch, motion_check, record as rec

GATES = ["foundation", "taste", "mark", "system", "packaging", "release"]
LAUNCH = "launch"                                               # only for a record that holds one of its parts
AFTER = {LAUNCH: GATES[:4]}                                     # what it waits for: a shirt needs the mark and the colours, not the box
CHECKS = {"foundation": [], "taste": [], "mark": ["mark"], "system": ["colour", "type"],
          "packaging": ["artwork"], "release": ["tokens"], LAUNCH: ["kit", "goods", "launch", "motion"]}
SECTIONS = {"foundation": ["identity", "foundation"], "taste": ["taste"], "mark": ["mark", "surfaces"],
            "system": ["colours", "pairs", "type", "surfaces"], "packaging": ["surfaces"], "release": ["rules"],
            LAUNCH: ["voice", "drawings", "pictures", "goods", "launch", "motion", "places"]}
MAY_BE_EMPTY = ("voice", "drawings", "pictures", "goods", "launch", "motion")
OWN = ("goods", "launch", "motion")                             # parts with a check of their own, run only when the record holds the part
CHECK_SECTIONS = {"mark": ["mark", "surfaces"], "colour": ["colours", "pairs", "surfaces"],
                  "type": ["identity", "type"], "artwork": ["surfaces", "mark", "colours", "type"],
                  "tokens": ["identity", "mark", "colours", "pairs", "type"],
                  "kit": ["mark", "colours", "type", "surfaces", *SECTIONS[LAUNCH]],
                  "launch": ["mark", "colours", "type", "surfaces", *SECTIONS[LAUNCH]],
                  "goods": ["colours", "goods"], "motion": ["mark", "colours", "motion", "places"]}
# A surface fills up stage by stage. Each stage depends only on the fields that are settled by then.
AT_MARK = ("id", "object", "material", "process", "mark_width_mm", "mark_form", "printer_limits")
AT_SYSTEM = ("id", "material", "process", "press", "printer_limits", "colours")
PICTURES = (".png", ".jpg", ".jpeg", ".webp", ".gif", ".svg", ".pdf")
SURFACE_FIELDS = {"mark": AT_MARK, "system": AT_SYSTEM, "colour": AT_SYSTEM}


class GateError(Exception):
    """An approval cannot be given or trusted. The message says what to do."""


def used(data):
    """The gates this record needs: the six, and the seventh when it holds a part that only the seventh covers."""
    return GATES + ([LAUNCH] if any(data.get(part) for part in SECTIONS[LAUNCH]) else [])


def checks_of(data, gate):
    """The checks a gate waits for. Goods, a launch table and motion have their own, for a brand that has them."""
    return [name for name in CHECKS[gate] if name not in OWN or data.get(name)]


def view(data, sections, name):
    """The part of the record that a gate or a check called `name` depends on."""
    part = {section: data.get(section) for section in sections}
    if name in SURFACE_FIELDS and part.get("surfaces"):
        part["surfaces"] = [{k: s[k] for k in SURFACE_FIELDS[name] if k in s} for s in part["surfaces"]]
    return part


def _gate_view(data, gate):
    return view(data, SECTIONS[gate], gate)


def _check_view(data, name):
    return view(data, CHECK_SECTIONS[name], name)


def pack_files(surface):
    """What a printed surface is made from: its dieline, its artwork, and how it folds if the record says so."""
    return [surface["dieline"]["svg"], surface["artwork"], *([surface["poses"]] if "poses" in surface else [])]


def moving_files(data, folder=None):
    """The table of the moving mark and each film. With the folder, also what is there of the files made from the table, the tall films and what a page plays."""
    said = data.get("motion", {})
    made = [said["mark"].removesuffix(".json") + end for end in (".svg", ".mp4")] if folder and "mark" in said else []
    seen = [file for _, file in motion_check.films(folder, data) if rec.inside(folder, file).is_file()] if folder and said else []
    return list(dict.fromkeys([*([said["mark"]] if "mark" in said else []), *(name for name in made if rec.inside(folder, name).is_file()),
                               *(one["file"] for one in said.get("films", [])), *seen]))


def files_of(data, gate, folder=None):
    """Files a gate always binds, read from the record so nobody has to remember them. With the folder, the launch table, each list and each page add every file they name."""
    if gate == "taste":
        return [hero["file"] for hero in data["taste"]["heroes"]]
    if gate == "mark":
        return list(dict.fromkeys([data["mark"]["master"], *(form["file"] for form in data["mark"].get("forms", []))]))
    if gate == "system":
        return list(dict.fromkeys(face["file"] for face in data["type"]))
    if gate == "packaging":
        return [p for s in data["surfaces"] if "artwork" in s for p in pack_files(s)]
    if gate == LAUNCH:
        named = [*data.get("drawings", []), *data.get("pictures", []), *data.get("places", {}).get("seen_in", []), *(one for thing in data.get("goods", []) for one in thing["prints"])]
        table = [] if "launch" not in data else launch.files(folder, data) if folder else [data["launch"]]
        return list(dict.fromkeys([*(one["file"] for one in named), *table, *moving_files(data, folder), *(kit.needed(folder, data) if folder else [])]))
    return []


def _digest(folder, data, path):
    """What a file is worth to an approval. A `met` that a person writes later, post by post, changes nothing that the owner approved."""
    return launch.approved(folder, data) if path == data.get("launch") else rec.digest(rec.inside(folder, path))


def _seal(entry):
    return rec.canonical_digest({key: value for key, value in entry.items() if key != "seal"})


def _verify_history(entries):
    previous = ""
    for number, entry in enumerate(entries, 1):
        if entry["previous"] != previous or entry["seal"] != _seal(entry):
            raise GateError(f"approval {number} ({entry['gate']}) was edited by hand; restore {rec.FILE} from history")
        previous = entry["seal"]


def _load(folder):
    data = rec.load(folder)
    found = rec.problems(data)
    if found:
        raise GateError(f"{rec.FILE} has problems: " + "; ".join(found))
    _verify_history(data["approvals"])
    return data


def _changes(folder, data, entry):
    changed = []
    for item in entry["files"]:
        path = rec.inside(folder, item["path"])
        if not path.is_file():
            changed.append(f"{item['path']} is missing")
        elif _digest(folder, data, item["path"]) != item["sha256"]:
            changed.append(f"{item['path']} changed after approval")
    if rec.canonical_digest(_gate_view(data, entry["gate"])) != entry["sections_sha256"]:
        changed.append("values in the record changed after approval")
    return changed


def status(folder):
    """One row per gate: approved, changed, waiting or blocked."""
    data = _load(folder)
    rows, stopped, newest, last_of = [], None, -1, {}
    for gate in used(data):
        if gate in AFTER:
            stopped = next((row["gate"] for row in rows if row["gate"] in AFTER[gate] and row["state"] != "approved"), None)
            newest = max(last_of[before] for before in AFTER[gate]) if not stopped else -1
        found = [i for i, entry in enumerate(data["approvals"]) if entry["gate"] == gate]
        last = last_of[gate] = found[-1] if found else None
        if stopped:
            state, why = "blocked", f"{stopped} comes first"
        elif last is None:
            state, why = "waiting", "no approval yet"
        elif last < newest:
            state, why = "waiting", "an earlier gate was approved again after this one"
        else:
            changed = _changes(folder, data, data["approvals"][last])
            state, why = ("changed", "; ".join(changed)) if changed else ("approved", "")
        if state == "approved":
            newest = last
        elif not stopped:
            stopped = gate
        rows.append({"gate": gate, "state": state, "why": why})
    return rows


def write_receipt(folder, name, ok, files, result):
    """Save what a check read and what it found, so an approval can prove the check ran on these files."""
    data = rec.load(folder)
    body = {"check": name, "ok": ok, "tool": __version__,
            "sections_sha256": rec.canonical_digest(_check_view(data, name)),
            "files": [{"path": p, "sha256": rec.digest(rec.inside(folder, p)) if rec.inside(folder, p).is_file() else ""} for p in files],
            "result": result}
    path = rec.inside(folder, f"checks/{name}.json")
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(body, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return path


def _require_receipt(folder, data, name):
    path = rec.inside(folder, f"checks/{name}.json")
    command = f"`design-os-brand {name}`"
    if not path.is_file():
        raise GateError(f"the {name} check has not run; run {command} first")
    try:
        body = json.loads(rec.text_of(path, GateError))
        fresh = body["sections_sha256"] == rec.canonical_digest(_check_view(data, name)) and all(
            rec.inside(folder, f["path"]).is_file() and rec.digest(rec.inside(folder, f["path"])) == f["sha256"]
            for f in body["files"])
        good = body["ok"] is True
        left = [f"{row['surface']} {blank}" for row in body["result"].get("surfaces", []) for blank in row.get("blanks", [])]
    except (ValueError, KeyError, TypeError, AttributeError):
        raise GateError(f"checks/{name}.json is damaged; run it again with {command}") from None
    if not fresh:
        raise GateError(f"the {name} check is older than the files or values it read; run it again with {command}")
    if not good:
        raise GateError(f"the {name} check failed; read checks/{name}.json, fix it, then run {command}")
    if left:
        raise GateError(f"{len(left)} blank(s) still hold the place of a fact: {', '.join(left)}; get the fact from the owner and write it in the layout")


def empty(data, gate):
    """What the record still lacks before this gate can be shown to an owner, one line for each part with its fields."""
    shape = rec.schema()["properties"]
    lines = [f"`{name}`{' for each one' if 'items' in shape[name] else ''}: {', '.join(shape[name].get('items', shape[name])['required'])}"
             for name in SECTIONS[gate] if not data.get(name) and name not in MAY_BE_EMPTY and not (name == "places" and data.get("launch"))]
    if gate == "packaging" and not lines:
        for surface in data["surfaces"]:
            lack = [part for part in ("dieline", "artwork") if surface["material"] != "screen" and "only_mark" not in surface and part not in surface]
            lines += [f"surface {surface['id']} has no {' and no '.join(lack)}"] if lack else []
    return lines


def _require_content(data, gate):
    missing = empty(data, gate)
    if missing:
        raise GateError(f"{gate} cannot be approved yet; missing in {rec.FILE}: {'; '.join(missing)}")
    left = blanks.in_record(_gate_view(data, gate))
    if left:
        raise GateError(f"{gate} still has a blank where a fact belongs: {', '.join(left)}; ask the owner and write the answer in {rec.FILE}")
    if gate == "taste":
        for hero in data["taste"]["heroes"]:
            if not hero["file"].lower().endswith(PICTURES):
                raise GateError(f"hero {hero['id']} is {hero['file']}; keep a picture of it, because taste is judged by eye")
    if gate == "release":
        for rule in data["rules"]:
            if rule["basis"] == "proposed":
                raise GateError(f"rule {rule['id']} is still proposed; an owner must decide it or remove it")


def approve(folder, gate, who, words, extra_files=()):
    """Record one owner's approval of one gate and bind it to the files and values as they are now."""
    data = _load(folder)
    if not words.strip():
        raise GateError("an approval needs the owner's own words")
    if who not in data["identity"]["owners"]:
        raise GateError(f"{who} is not an owner of this brand; owners are {', '.join(data['identity']['owners'])}")
    before = AFTER.get(gate) or GATES[:GATES.index(gate)]
    for row in status(folder):
        if row["gate"] in before and row["state"] != "approved":
            raise GateError(f"{row['gate']} is {row['state']} and comes before {gate}")
    _require_content(data, gate)
    for name in checks_of(data, gate):
        _require_receipt(folder, data, name)
    receipts = [f"checks/{name}.json" for name in checks_of(data, gate) if name != "launch"]    # that one changes with each `met`
    paths = files_of(data, gate, folder) + receipts + list(extra_files)
    files = []
    root = rec.inside(folder, ".")
    for path in dict.fromkeys(rec.inside(folder, one).relative_to(root).as_posix() for one in paths):
        target = rec.inside(folder, path)
        if not target.is_file():
            raise GateError(f"{path} does not exist")
        files.append({"path": path, "sha256": _digest(folder, data, path)})
    entry = {"gate": gate, "who": who, "at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
             "words": words.strip(), "sections_sha256": rec.canonical_digest(_gate_view(data, gate)), "files": files,
             "previous": data["approvals"][-1]["seal"] if data["approvals"] else ""}
    entry["seal"] = _seal(entry)
    data["approvals"].append(entry)
    found = rec.problems(data)
    if found:                                                   # nobody could read the record again, so it stays as it was
        raise GateError("nothing was approved; the record would not be readable afterwards: " + "; ".join(found))
    rec.save(folder, data)
    return entry
