"""What the goods have in common, without Blender: where a print stands on a face, and where a slow result is kept.

The usual sizes, the processes and the places where a print may stand come from `design_os_brand.placing`, the same file that the check `goods` reads.
"""
import hashlib
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from design_os_brand import placing  # noqa: E402

SIZES, FACES, PROCESSES, size_of = placing.SIZES, placing.FACES, placing.PROCESSES, placing.size_of
GoodsError = placing.PlaceError


def prints_on(goods, face):
    """The prints of one face, each with its box in mm: left and right from the middle of the face, top and bottom below the top edge of the face."""
    found = []
    for one in goods.get("prints", ()):
        tall = one["width_mm"] * one["page"][3] / one["page"][2]
        why = placing.misplaced(goods, one, tall)
        if why:
            raise GoodsError(f"{goods['id']}: print {one['id']}: {why}")
        if one["face"] == face:
            across, down = one["at"]
            found.append({**one, "box": [across - one["width_mm"] / 2, down, across + one["width_mm"] / 2, down + tall]})
    return found


def kept(name, values, suffix):
    """Where a slow result is kept between two runs: the system's folder for temporary files, one file for each set of values."""
    folder = Path(tempfile.gettempdir()) / "design-os-brand-goods"
    folder.mkdir(exist_ok=True)
    return folder / f"{name}-{hashlib.sha256(json.dumps(values, sort_keys=True).encode()).hexdigest()[:16]}{suffix}"
