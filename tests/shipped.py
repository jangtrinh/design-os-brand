"""The example brands of this repository: found by looking, never by name, and copied with a press profile this machine has."""
import json
import shutil
import sys
from functools import lru_cache
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from design_os_brand import dieline, profiles, record as rec  # noqa: E402

FOLDERS = [path.parent for path in sorted(ROOT.glob("examples/*/brand.json"))]


@lru_cache
def coated():
    """Any FOGRA39 profile. The examples name one file by its hash; another file of the same condition stands in for it in a copy."""
    return next((p for p in profiles.find() if "fogra39" in (p["name"] + p["path"]).lower()), None)


needs_press = pytest.mark.skipif(coated() is None, reason="no FOGRA39 profile on this machine")


def with_style(*styles):
    return next(folder for folder in FOLDERS if any(s["dieline"]["style"] in styles for s in rec.load(folder)["surfaces"]))


LABEL, BOX = with_style(dieline.FLAT), with_style(*dieline.BOXES)


def change(folder, name, function):
    path = Path(folder) / name
    data = json.loads(path.read_text(encoding="utf-8"))
    function(data)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def first_surface(data):
    """The record of a brand that has one printed thing and nothing past the pack."""
    data["surfaces"] = data["surfaces"][:1]
    for part in ("voice", "drawings", "pictures", "goods", "launch", "places"):
        data.pop(part, None)


def copy(source, room):
    folder = Path(shutil.copytree(source, Path(room) / Path(source).name))
    here = coated()

    def use(data):
        for surface in data["surfaces"]:
            if "press" in surface and here and not profiles.by_hash(surface["press"]["profile_sha256"]):
                surface["press"].update(profile_name=here["name"], profile_sha256=here["sha256"])
    change(folder, rec.FILE, use)
    return folder


def surface_of(folder):
    return rec.load(folder)["surfaces"][0]
