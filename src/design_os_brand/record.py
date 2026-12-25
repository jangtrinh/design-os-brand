"""Read, check and write the brand record. A missing or unclear value is an error, never a default."""
import hashlib
import json
import os
import tempfile
import unicodedata
from importlib import resources
from math import isfinite
from pathlib import Path

from design_os_brand import schema as schema_checker

FILE = "brand.json"
FORMAT = "design-os-brand/1"


class RecordError(Exception):
    """The record cannot be used. The message says what to do."""


def schema():
    text = resources.files("design_os_brand").joinpath("data/brand-record.schema.json").read_text(encoding="utf-8")
    return json.loads(text)


def check_against(rules, value):
    return schema_checker.check(rules, value)


def new_record(name, languages, category, offer, owners):
    identity = {"name": name, "languages": languages, "category": category, "offer": offer, "owners": owners}
    return {"format": FORMAT, "identity": identity, "approvals": []}


def create(folder, name, languages, category, offer, owners):
    folder = Path(folder)
    if (folder / FILE).exists():
        raise RecordError(f"{folder / FILE} is already there; it was not changed")
    data = new_record(name, languages, category, offer, owners)
    found = problems(data)
    if found:
        raise RecordError("; ".join(found))
    folder.mkdir(parents=True, exist_ok=True)
    save(folder, data)
    return data


def _no_repeats(pairs):
    seen = {}
    for key, value in pairs:
        if key in seen:
            raise RecordError(f"{FILE}: '{key}' appears twice in one object")
        seen[key] = value
    return seen


def _no_number(text):
    raise RecordError(f"{FILE}: {text} is no number; write the real one")


def _number(text):
    return float(text) if isfinite(float(text)) else _no_number(text)


def _whole(text):
    return int(text) if len(text) < 16 else _no_number(text)


def text_of(path, error=RecordError):
    """The text of one file. `error` names the file when it is saved in another encoding."""
    try:
        return Path(path).read_text(encoding="utf-8")
    except UnicodeDecodeError:
        raise error(f"{path} is not text in UTF-8; save it again as UTF-8") from None
    except (IsADirectoryError, PermissionError) as why:
        raise error(f"{path} cannot be read: {why.strerror}") from None


def load(folder):
    path = Path(folder) / FILE
    try:
        data = json.loads(text_of(path), object_pairs_hook=_no_repeats, parse_constant=_no_number, parse_float=_number, parse_int=_whole)
    except FileNotFoundError:
        raise RecordError(f"{path} does not exist; start with `design-os-brand init`") from None
    except json.JSONDecodeError as error:
        raise RecordError(f"{path} is not valid JSON at line {error.lineno}: {error.msg}") from None
    if not isinstance(data, dict):
        raise RecordError(f"{path} does not hold a record in braces; start with `design-os-brand init`")
    return data


def save(folder, data):
    """Write to a temporary file first, so a stop in the middle leaves the old record whole."""
    path = Path(folder) / FILE
    text = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
    handle, name = tempfile.mkstemp(dir=folder, prefix=".brand-", suffix=".tmp")
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as stream:
            stream.write(text)
        os.chmod(name, 0o644)
        os.replace(name, path)
    except BaseException:
        Path(name).unlink(missing_ok=True)
        raise


def inside(folder, relative):
    """Resolve a path from the record and refuse one that leaves the brand folder, links included."""
    root = Path(folder).resolve()
    path = (root / relative).resolve()
    if not path.exists():                                        # some disks store an accent apart from its letter
        apart = (root / unicodedata.normalize("NFD", str(relative))).resolve()
        path = apart if apart.exists() else path
    if not path.is_relative_to(root):
        raise RecordError(f"{relative} points outside the brand folder")
    return path


def mark_file(data, surface=None):
    """The drawing of the mark for this surface: the form it names, or the master."""
    wanted = (surface or {}).get("mark_form")
    if not wanted:
        return data["mark"]["master"]
    for form in data["mark"].get("forms", []):
        if form["id"] == wanted:
            return form["file"]
    raise RecordError(f"surface {surface['id']}: the mark has no form '{wanted}'")


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def canonical_digest(value):
    text = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def problems(data):
    """Every reason the record cannot be used, as `/path: reason`."""
    found = check_against(schema(), data)
    if isinstance(data, dict):
        found += _split_accents(data, "")
    return found if found else _disagreements(data)


def _split_accents(value, path):
    if isinstance(value, dict):
        return [p for key, child in value.items() for p in _split_accents(child, f"{path}/{key}")]
    if isinstance(value, list):
        return [p for index, child in enumerate(value) for p in _split_accents(child, f"{path}/{index}")]
    if isinstance(value, str) and unicodedata.normalize("NFC", value) != value:
        return [f"{path}: accents are stored apart from their letters; save the text as NFC"]
    return []


def _repeats(items, key, path):
    seen = set()
    for index, item in enumerate(items):
        if item[key] in seen:
            yield f"{path}/{index}/{key}: {key} '{item[key]}' is used twice"
        seen.add(item[key])


def _disagreements(data):
    found = []
    for path, key in (("colours", "role"), ("surfaces", "id"), ("rules", "id"), ("drawings", "id"), ("pictures", "id"), ("goods", "id")):
        found += _repeats(data.get(path, []), key, f"/{path}")
    found += _repeats(data.get("taste", {}).get("heroes", []), "id", "/taste/heroes")
    found += _repeats(data.get("mark", {}).get("forms", []), "id", "/mark/forms")
    found += _repeats(data.get("places", {}).get("seen_in", []), "id", "/places/seen_in")
    for index, thing in enumerate(data.get("goods", [])):
        found += _repeats(thing["prints"], "id", f"/goods/{index}/prints")
    forms = {form["id"] for form in data.get("mark", {}).get("forms", [])}
    roles = {colour["role"] for colour in data.get("colours", [])}
    if roles and data.get("mark", {}).get("name_in", next(iter(roles))) not in roles:
        found.append(f"/mark/name_in: no colour has the role '{data['mark']['name_in']}'")
    for index, colour in enumerate(data.get("colours", [])):
        if "screen_only" in colour and {"cmyk", "spot"} & set(colour):
            found.append(f"/colours/{index}/screen_only: a colour that is never printed has no ink")
    for index, pair in enumerate(data.get("pairs", [])):
        for side in ("front", "back"):
            if pair[side] not in roles:
                found.append(f"/pairs/{index}/{side}: no colour has the role '{pair[side]}'")
    for index, surface in enumerate(data.get("surfaces", [])):
        if surface.get("mark_form", None) not in {None, *forms}:
            found.append(f"/surfaces/{index}/mark_form: the mark has no form '{surface['mark_form']}'")
        inks = {colour["role"] for colour in data.get("colours", []) if "screen_only" not in colour}
        found += [f"/surfaces/{index}/colours: no printed colour has the role '{role}'" for role in surface.get("colours", []) if role not in inks]
        if "only_mark" in surface and {"dieline", "layout", "artwork", "poses", "label"} & set(surface):
            found.append(f"/surfaces/{index}/only_mark: this surface also has artwork of its own; take out one of the two")
        if surface["material"] != "screen" and "process" not in surface:
            found.append(f"/surfaces/{index}/process: say how it is printed; the limits of offset and flexo differ")
        found += _repeats(surface.get("printer_limits", []), "limit", f"/surfaces/{index}/printer_limits")
    if data.get("type"):
        covered = {language for face in data["type"] for language in face["languages"]}
        for language in data["identity"]["languages"]:
            if language not in covered:
                found.append(f"/type: no font covers '{language}', which the brand uses")
    for index, rule in enumerate(data.get("rules", [])):
        if rule["basis"] in ("source", "measured") and "evidence" not in rule:
            found.append(f"/rules/{index}/evidence: a rule with basis '{rule['basis']}' needs evidence")
    return found
