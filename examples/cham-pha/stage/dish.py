"""The lid of the bowl alone on the table, used as the dish, with some salt in it."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import crushed  # noqa: E402
import lid  # noqa: E402


def make(item, plan):
    g = json.loads((Path(plan["brand"]) / item["geometry"]).read_text(encoding="utf-8"))["lid"]
    lid.piece(studio, g)  # noqa: F821
    salt = crushed.Salt(studio, item.get("share", 0.24), seed=item.get("seed", 5))  # noqa: F821
    lid.serve(salt, g, lambda x, y, z: (x, y, z), part=item.get("part", 1.0), at=item.get("heap_at", (0, 0)))
