"""What the goods have in common, without Blender: their usual sizes, where a print stands on a face, and where a slow result is kept."""
import hashlib
import json
import tempfile
from pathlib import Path

SIZES = {
    "shirt": {"chest": 580, "long": 720, "sleeve": "short"},
    "bag": {"wide": 380, "high": 420, "handle": 300, "strap": 28},
    "mug": {"wide": 82, "high": 96},
    "cup": {"wide": 84, "high": 90},
    "bottle": {"wide": 70, "high": 235},
    "cap": {"round": 580, "front": 105},
}
FACES = {"shirt": ("back", "front", "side"), "bag": ("front", "back", "side"), "mug": ("round",), "cup": ("round",), "bottle": ("round",), "cap": ("front", "back", "side")}
PROCESSES = {
    "shirt": ("screen-print", "dtf", "dtg", "embroidery", "woven"), "bag": ("screen-print", "dtf", "embroidery", "woven"), "cap": ("embroidery", "screen-print", "dtf", "woven"),
    "mug": ("sublimation", "uv-print", "screen-print"), "cup": ("sublimation", "uv-print", "screen-print"), "bottle": ("engraving", "uv-print", "screen-print"),
}


class GoodsError(Exception):
    """This thing cannot be made. The message says what to change."""


def size_of(goods):
    """The size of one thing: what the brand wrote, and the usual size for the rest."""
    kind = goods["kind"]
    if kind not in SIZES:
        raise GoodsError(f"{goods['id']}: no maker for a {kind}; there are {', '.join(SIZES)}")
    unknown = sorted(set(goods.get("size", {})) - set(SIZES[kind]))
    if unknown:
        raise GoodsError(f"{goods['id']}: a {kind} has no size called {', '.join(unknown)}; it has {', '.join(SIZES[kind])}")
    return {**SIZES[kind], **goods.get("size", {})}


def prints_on(goods, face):
    """The prints of one face, each with its box in mm: left and right from the middle of the face, top and bottom below the top edge of the face."""
    found = []
    for one in goods.get("prints", ()):
        if one["face"] not in FACES[goods["kind"]]:
            raise GoodsError(f"{goods['id']}: a {goods['kind']} has no face called {one['face']}; it has {', '.join(FACES[goods['kind']])}")
        if one["process"] not in PROCESSES[goods["kind"]]:
            raise GoodsError(f"{goods['id']}: nobody puts {one['process']} on a {goods['kind']} here; choose from {', '.join(PROCESSES[goods['kind']])}")
        if one["face"] == face:
            across, down = one["at"]
            tall = one["width_mm"] * one["page"][3] / one["page"][2]
            found.append({**one, "box": [across - one["width_mm"] / 2, down, across + one["width_mm"] / 2, down + tall]})
    return found


def kept(name, values, suffix):
    """Where a slow result is kept between two runs: the system's folder for temporary files, one file for each set of values."""
    folder = Path(tempfile.gettempdir()) / "design-os-brand-goods"
    folder.mkdir(exist_ok=True)
    return folder / f"{name}-{hashlib.sha256(json.dumps(values, sort_keys=True).encode()).hexdigest()[:16]}{suffix}"
