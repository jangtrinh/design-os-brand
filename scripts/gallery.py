#!/usr/bin/env python3
"""Keep the studio pictures the front page shows, and drop one as soon as its pack has changed.

A picture stands beside its scene, with the same name: stage/climb.json and stage/climb.jpg. It carries the hash of everything it was made
from: the scene, the positions, the dielines, the artwork, the maker and its helpers. When one of those changes the page no longer shows the picture.

Usage: python scripts/gallery.py BRAND SCENE.json PICTURE.png
"""
import ast
import hashlib
import json
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "src"))

from design_os_brand import compose, record as rec  # noqa: E402

TALL = 1000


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
    """Every file the picture of this scene is made from, in one fixed order."""
    data, used, files = rec.load(folder), set(), {scene}
    for item in json.loads(scene.read_text(encoding="utf-8"))["items"]:
        files |= {rec.inside(folder, value) for value in item.values() if isinstance(value, str) and "/" in value}
        if "maker" in item:
            files |= _maker(rec.inside(folder, item["maker"]))
        if "pack" in item:
            plan = json.loads(rec.inside(folder, item["pack"]).read_text(encoding="utf-8"))["poses"]
            used |= {pack["surface"] for pose in plan for pack in pose["packs"]}
        elif "label" in item:
            used.add(item["label"])
        else:                                                      # it does not say what it shows, so it may show anything
            used |= {surface["id"] for surface in data["surfaces"] if "artwork" in surface}
    for ident in used:
        surface = compose.find_surface(data, ident)
        files |= {rec.inside(folder, surface["artwork"]), rec.inside(folder, surface["dieline"]["svg"])}
    return sorted(files)


def digest(folder, scene):
    total = hashlib.sha256()
    for path in sources(folder, scene):
        total.update(hashlib.sha256(path.read_bytes()).digest())
    return total.hexdigest()


def current(folder):
    """The pictures that still show what the print files hold."""
    for scene in sorted(folder.glob("stage/*.json")):
        shot = scene.with_suffix(".jpg")
        if shot.is_file():
            with Image.open(shot) as image:
                if image.info.get("comment", b"").decode("ascii", "replace") == digest(folder, scene):
                    yield shot


def keep(folder, scene, picture):
    shot = scene.with_suffix(".jpg")
    with Image.open(picture) as image:
        small = image.convert("RGB")
        small.thumbnail((TALL * 3, TALL), Image.LANCZOS)
        small.save(shot, quality=84, optimize=True, progressive=True, comment=digest(folder, scene).encode("ascii"))
    return shot


if __name__ == "__main__":
    if set(sys.argv[1:]) & {"-h", "--help"}:
        print(__doc__)
        raise SystemExit(0)
    if len(sys.argv) != 4:
        raise SystemExit(__doc__)
    brand = Path(sys.argv[1]).resolve()
    print(f"wrote {keep(brand, Path(sys.argv[2]).resolve(), sys.argv[3])}")
