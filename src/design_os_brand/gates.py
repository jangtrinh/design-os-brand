"""Six gates. Each opens only from an owner's own words and closes when an approved file or value changes."""
import json
from datetime import datetime, timezone

from design_os_brand import __version__, blanks, record as rec

GATES = ["foundation", "taste", "mark", "system", "packaging", "release"]
CHECKS = {"foundation": [], "taste": [], "mark": ["mark"], "system": ["colour", "type"],
          "packaging": ["artwork"], "release": ["tokens"]}
SECTIONS = {"foundation": ["identity", "foundation"], "taste": ["taste"], "mark": ["mark", "surfaces"],
            "system": ["colours", "pairs", "type", "surfaces"], "packaging": ["surfaces"], "release": ["rules"]}
CHECK_SECTIONS = {"mark": ["mark", "surfaces"], "colour": ["colours", "pairs", "surfaces"],
                  "type": ["identity", "type"], "artwork": ["surfaces", "mark", "colours", "type"],
                  "tokens": ["identity", "mark", "colours", "pairs", "type"]}
# A surface fills up stage by stage. Each stage depends only on the fields that are settled by then.
AT_MARK = ("id", "object", "material", "process", "mark_width_mm", "mark_form", "printer_limits")
AT_SYSTEM = ("id", "material", "process", "press", "printer_limits")
PICTURES = (".png", ".jpg", ".jpeg", ".webp", ".gif", ".svg", ".pdf")
SURFACE_FIELDS = {"mark": AT_MARK, "system": AT_SYSTEM, "colour": AT_SYSTEM}


class GateError(Exception):
    """An approval cannot be given or trusted. The message says what to do."""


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


def files_of(data, gate):
    """Files a gate always binds, read from the record so nobody has to remember them."""
    if gate == "taste":
        return [hero["file"] for hero in data["taste"]["heroes"]]
    if gate == "mark":
        return list(dict.fromkeys([data["mark"]["master"], *(form["file"] for form in data["mark"].get("forms", []))]))
    if gate == "system":
        return list(dict.fromkeys(face["file"] for face in data["type"]))
    if gate == "packaging":
        return [p for s in data["surfaces"] if "artwork" in s for p in pack_files(s)]
    return []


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
        elif rec.digest(path) != item["sha256"]:
            changed.append(f"{item['path']} changed after approval")
    if rec.canonical_digest(_gate_view(data, entry["gate"])) != entry["sections_sha256"]:
        changed.append("values in the record changed after approval")
    return changed


def status(folder):
    """One row per gate: approved, changed, waiting or blocked."""
    data = _load(folder)
    rows, stopped, newest = [], None, -1
    for gate in GATES:
        found = [i for i, entry in enumerate(data["approvals"]) if entry["gate"] == gate]
        last = found[-1] if found else None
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
        good, rows = body["ok"] is True, body["result"].get("surfaces", [])
    except (ValueError, KeyError, TypeError, AttributeError):
        raise GateError(f"checks/{name}.json is damaged; run it again with {command}") from None
    if not fresh:
        raise GateError(f"the {name} check is older than the files or values it read; run it again with {command}")
    if not good:
        raise GateError(f"the {name} check failed; read checks/{name}.json, fix it, then run {command}")
    left = [f"{row['surface']} {blank}" for row in rows for blank in row.get("blanks", [])]
    if left:
        raise GateError(f"{len(left)} blank(s) still hold the place of a fact: {', '.join(left)}; get the fact from the owner and write it in the layout")


def empty(data, gate):
    """What the record still lacks before this gate can be shown to an owner, one line for each part with its fields."""
    shape = rec.schema()["properties"]
    lines = [f"`{name}`{' for each one' if 'items' in shape[name] else ''}: {', '.join(shape[name].get('items', shape[name])['required'])}"
             for name in SECTIONS[gate] if not data.get(name)]
    if gate == "packaging" and not lines:
        for surface in data["surfaces"]:
            lack = [part for part in ("dieline", "artwork") if surface["material"] != "screen" and part not in surface]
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
    for row in status(folder)[:GATES.index(gate)]:
        if row["state"] != "approved":
            raise GateError(f"{row['gate']} is {row['state']} and comes before {gate}")
    _require_content(data, gate)
    for name in CHECKS[gate]:
        _require_receipt(folder, data, name)
    paths = files_of(data, gate) + [f"checks/{name}.json" for name in CHECKS[gate]] + list(extra_files)
    files = []
    for path in dict.fromkeys(paths):
        target = rec.inside(folder, path)
        if not target.is_file():
            raise GateError(f"{path} does not exist")
        files.append({"path": path, "sha256": rec.digest(target)})
    entry = {"gate": gate, "who": who, "at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
             "words": words.strip(), "sections_sha256": rec.canonical_digest(_gate_view(data, gate)), "files": files,
             "previous": data["approvals"][-1]["seal"] if data["approvals"] else ""}
    entry["seal"] = _seal(entry)
    data["approvals"].append(entry)
    rec.save(folder, data)
    return entry
