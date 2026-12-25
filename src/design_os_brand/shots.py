"""Does a studio picture, or a film, still show what the brand makes now?

A picture stands beside its scene, with the same name: goods/shirt.json and goods/shirt.jpg. `scripts/gallery.py` writes into the picture a hash of
everything it was made from. When a print file, a colour, a place or a pack changes later, the hash no longer fits and the picture is old.
The studio's own scripts are not part of it: a better cotton does not make a true picture false.
A print on a side that the picture does not show counts too: one picture too many is made again, and none is trusted wrongly.
"""
import ast
import hashlib
import json
import re

from PIL import Image, UnidentifiedImageError

from design_os_brand import placing, record as rec


def scene_of(folder, picture):
    """The scene beside a picture, or nothing."""
    path = rec.inside(folder, picture).with_suffix(".json")
    try:
        return path if isinstance(json.loads(path.read_text(encoding="utf-8")).get("items"), list) else None
    except (OSError, ValueError, AttributeError):
        return None


def _maker(path):
    """A maker and the helpers beside it that it imports."""
    found, left = set(), [path]
    while left:
        one = left.pop()
        if one not in found:
            found.add(one)
            for line in ast.walk(ast.parse(one.read_text(encoding="utf-8"))):
                names = [n.name for n in line.names] if isinstance(line, ast.Import) else [line.module] if isinstance(line, ast.ImportFrom) else []
                left += [one.with_name(f"{name}.py") for name in names if name and one.with_name(f"{name}.py").is_file()]
    return found


def _plain(value):
    """The same value however somebody wrote it: 260 and 260.0 are one number."""
    if isinstance(value, dict):
        return {key: _plain(one) for key, one in value.items()}
    if isinstance(value, list):
        return [_plain(one) for one in value]
    return int(value) if isinstance(value, float) and value.is_integer() else value


def _strings(value):
    if isinstance(value, str):
        yield value
    for one in value.values() if isinstance(value, dict) else value if isinstance(value, list) else ():
        yield from _strings(one)


def _hash(path):
    """What a file is worth. A remark in a drawing changes nothing that people see."""
    held = path.read_bytes()
    return hashlib.sha256(re.sub(rb"<!--.*?-->", b"", held, flags=re.S) if path.suffix.lower() == ".svg" else held).hexdigest()


def sources(folder, scene):
    """Every file the picture of this scene is made from, in one fixed order, and every value it takes from the record."""
    data, used, files, things, plan_of = rec.load(folder), set(), set(), {}, json.loads(scene.read_text(encoding="utf-8"))
    colours = {row["role"]: row["srgb"] for row in data["colours"]}
    for item in plan_of["items"]:
        files |= {rec.inside(folder, value) for value in item.values() if isinstance(value, str) and "/" in value and not value.startswith("#")}
        if "maker" in item:
            files |= _maker(rec.inside(folder, item["maker"]))
        if "goods" in item:
            thing = next(row for row in data.get("goods", []) if row["id"] == item["goods"])
            files |= {rec.inside(folder, one["file"]) for one in thing["prints"]}
            things[thing["id"]] = [thing["kind"], colours.get(thing["colour"]), _size(thing), [[one[key] for key in ("face", "process", "width_mm", "at")] for one in thing["prints"]]]
        elif "pack" in item:
            plan = json.loads(rec.inside(folder, item["pack"]).read_text(encoding="utf-8"))["poses"]
            used |= {pack["surface"] for pose in plan for pack in pose["packs"]}
        elif "label" in item:
            used.add(item["label"])
        else:                                                      # it does not say what it shows, so it may show anything
            used |= {surface["id"] for surface in data["surfaces"] if "artwork" in surface}
    for surface in data["surfaces"]:
        if surface["id"] in used:
            files |= {rec.inside(folder, surface["artwork"]), rec.inside(folder, surface["dieline"]["svg"])}
    return sorted(files), _plain({"scene": plan_of, "things": things, "colours": {name: colours[name] for name in _strings(plan_of) if name in colours}})


def _size(thing):
    """The size it is made in, with what the record leaves out."""
    try:
        return placing.size_of(thing) if thing["kind"] in placing.SIZES else thing.get("size", {})
    except placing.PlaceError:
        return thing.get("size", {})


def digest(folder, scene):
    files, values = sources(folder, scene)
    return rec.canonical_digest({"files": [_hash(path) for path in files], "values": values})


def film(folder, table):
    """What a film of `studio/film.py` is made from: its table, its pictures, the mark and its move, the letters, the colours and the words beside AI pictures."""
    data, plan = rec.load(folder), json.loads(table.read_text(encoding="utf-8"))
    files = [data["mark"]["master"], data["motion"].get("mark"), plan.get("music"), *(face["file"] for face in data["type"])]
    files += [row.get("picture") for shot in plan["shots"] for row in (shot, shot.get("tall", {}))]
    said = [plan, data["motion"], {row["role"]: row["srgb"] for row in data["colours"]}, {one["file"]: one["label"] for one in data.get("pictures", []) if "label" in one}]
    return rec.canonical_digest({"files": [_hash(rec.inside(folder, name)) for name in files if name], "said": _plain(said)})


def state(folder, picture):
    """`current`, `old`, `no scene` or `not signed`: the last two mean that nobody can tell."""
    scene = scene_of(folder, picture)
    if scene is None:
        return "no scene"
    try:
        with Image.open(rec.inside(folder, picture)) as image:
            note = image.info.get("comment", b"")
        said = note.decode("ascii", "replace") if isinstance(note, bytes) else str(note)
    except (OSError, UnidentifiedImageError):
        return "not signed"
    if not said:
        return "not signed"
    try:
        return "current" if said == digest(folder, scene) else "old"
    except (OSError, ValueError, KeyError, StopIteration, SyntaxError):   # something it was made from is gone
        return "old"
