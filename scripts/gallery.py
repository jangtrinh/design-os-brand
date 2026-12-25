#!/usr/bin/env python3
"""Keep the studio pictures the front page shows, and drop one as soon as its pack has changed.

A picture stands beside its scene, with the same name: stage/climb.json and stage/climb.jpg. It carries the hash of everything it was made
from, which `studio/stage.py` writes into the PNG and `design_os_brand.shots` works out: the scene, the positions, the dielines, the artwork, the print files, the maker and its helpers. When one
of those changes the page no longer shows the picture, and the check `kit` calls it old.

Usage: python scripts/gallery.py BRAND SCENE.json PICTURE.png [HEIGHT]
HEIGHT in pixels is 1000 without it. A picture that a launch table crops needs all its pixels: write the height of the scene.
"""
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "src"))

from design_os_brand import shots  # noqa: E402

TALL = 1000


def current(folder):
    """The pictures that still show what the print files hold."""
    for scene in sorted(folder.glob("stage/*.json")):
        shot = scene.with_suffix(".jpg")
        if shot.is_file() and shots.state(folder, shot.relative_to(folder)) == "current":
            yield shot


def keep(folder, scene, picture, tall=TALL):
    shot, now = scene.with_suffix(".jpg"), shots.digest(folder, scene)
    with Image.open(picture) as image:
        if image.info.get("made_from") != now:
            raise SystemExit(f"cannot keep {picture}: " + ("a file of the scene changed after it was rendered; run studio/export.py and studio/stage.py again" if "made_from" in image.info
                                                           else "it does not say what it was made from; render it with studio/export.py and studio/stage.py, and keep the PNG as it is"))
        small = image.convert("RGB")
        small.thumbnail((tall * 3, tall), Image.LANCZOS)
        small.save(shot, quality=92 if tall > TALL else 84, optimize=True, progressive=True, comment=now.encode("ascii"))
    return shot


if __name__ == "__main__":
    if set(sys.argv[1:]) & {"-h", "--help"}:
        print(__doc__)
        raise SystemExit(0)
    if len(sys.argv) not in (4, 5):
        raise SystemExit(__doc__)
    brand = Path(sys.argv[1]).resolve()
    print(f"wrote {keep(brand, Path(sys.argv[2]).resolve(), sys.argv[3], *map(int, sys.argv[4:]))}")
