"""Does a studio picture, or a film, still show what the brand makes now?

A picture stands beside its scene, with the same name: goods/shirt.json and goods/shirt.jpg. `scripts/gallery.py` writes into the picture a hash of
everything it was made from. When a print file, a colour, a place or a pack changes later, the hash no longer fits and the picture is old.
The studio's own scripts are not part of it: a better cotton does not make a true picture false.
"""
import ast
import hashlib
import json

from PIL import Image, UnidentifiedImageError

from design_os_brand import record as rec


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


def sources(folder, scene):
    """Every file the picture of this scene is made from, in one fixed order, and the values of each thing in it."""
    data, used, files, things = rec.load(folder), set(), {scene}, {}
    colours = {row["role"]: row["srgb"] for row in data["colours"]}
    for item in json.loads(scene.read_text(encoding="utf-8"))["items"]:
        files |= {rec.inside(folder, value) for value in item.values() if isinstance(value, str) and "/" in value and not value.startswith("#")}
        if "maker" in item:
            files |= _maker(rec.inside(folder, item["maker"]))
        if "goods" in item:
            thing = next(row for row in data.get("goods", []) if row["id"] == item["goods"])
            files |= {rec.inside(folder, one["file"]) for one in thing["prints"]}
            things[thing["id"]] = [thing["kind"], colours.get(thing["colour"]), thing.get("size", {}), [[one[key] for key in ("id", "face", "process", "width_mm", "at")] for one in thing["prints"]]]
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
    return sorted(files), things


def digest(folder, scene):
    files, things = sources(folder, scene)
    total = hashlib.sha256()
    for path in files:
        total.update(hashlib.sha256(path.read_bytes()).digest())
    if things:
        total.update(rec.canonical_digest(things).encode("ascii"))
    return total.hexdigest()


def film(folder, table):
    """What a film of `studio/film.py` is made from: its table, its pictures, the mark and its move, the letters, the colours and the words beside AI pictures."""
    data, plan = rec.load(folder), json.loads(table.read_text(encoding="utf-8"))
    files = [data["mark"]["master"], data["motion"].get("mark"), plan.get("music"), *(face["file"] for face in data["type"])]
    files += [row.get("picture") for shot in plan["shots"] for row in (shot, shot.get("tall", {}))]
    said = [plan, data["motion"], {row["role"]: row["srgb"] for row in data["colours"]}, {one["file"]: one["label"] for one in data.get("pictures", []) if "label" in one}]
    parts = [hashlib.sha256(rec.inside(folder, name).read_bytes()).hexdigest() for name in files if name]
    return rec.canonical_digest({"files": parts, "said": said})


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
