#!/usr/bin/env python3
"""One page for one brand: a studio picture, the mark in its free space, the inks, the letters, the pattern and the rules.

    python studio/board.py BRAND [PICTURE.png]

It reads BRAND/board/board.json and writes board.jpg beside it. Every word, colour and shape comes from the brand record and its files.
Name the full-size picture when you have it; without one the kept picture of the scene is used.

    scene     optional, the scene of the picture, such as stage/family.json; without it the page shows each pack as a drawing, folded from its dieline
    crop      left, top and width of the part to show, as shares of the picture's width; goes with `scene`
    pattern   {"file": a drawing in the brand folder, "crop": [left, top, width] in its own units}
    sample    a word or two to set large
    inks      colour roles, in order
    grid      optional, {"columns": 12, "gutter": 24, "margin": 0.05}; a number below 1 is a share of the page width, any other is pixels.
              The four blocks under the picture share the whole columns evenly. It moves the columns of the book too
"""
import hashlib
import io
import json
import subprocess
import tempfile
from pathlib import Path

from PIL import Image

from page import LETTERS, Grid, Page, hex_of, needs, rec

import gallery
from design_os_brand import artwork, early, proof, shots

W, H, PHOTO, SIDE = 2400, 1740, 1130, 72
COLUMNS = (470, 700, 460, 434)                   # mark, inks, letters, pattern with the rules
TOP, TALL, SMALL, LINE = PHOTO + 76, 250, 21, 29
WIDE = 1800                                      # pixels of the kept page
READ = ("crop", "grid", "inks", "pattern", "sample", "scene")


def inks(page, x, wide, roles):
    step = wide / len(roles)
    for n, role in enumerate(roles):
        one, at, below = page.known[role], x + n * step, TOP + TALL + 36
        page.field(at, TOP, step - 12, TALL, hex_of(one["srgb"]), page.pale if min(one["srgb"]) > 0.93 else None)
        below = page.tell(at, below, one["name"], 23, step - 14, LINE)
        page.tell(at, below, page.mix(role), 19, step - 14, 24, ink=page.soft)


def letters(page, x, wide, sample):
    size = page.fitted(sample, 300, page.bold, wide)
    y = TOP + min(TALL, size * 0.74)
    page.say(x, y, sample, size, page.bold)
    for font, words in zip((page.bold, page.text), LETTERS[page.language]):
        y += 57
        page.say(x, y, words, page.fitted(words, 34, font, wide), font)
    page.say(x, max(y + 60, TOP + TALL + 36), page.families(), 23, ink=page.soft)


def rules(page, x, wide, pattern):
    page.part(pattern["file"], pattern["crop"], x, TOP, wide, TALL)
    y = TOP + TALL + 36
    for rule in page.data["rules"]:
        y = page.tell(x, y, rule["statement"], SMALL, wide, LINE) + 10
    if y > H:
        raise SystemExit(f"cannot run: the rules end {y - H:.0f} pixels below the page; shorten a rule in brand.json")


def plan_of(brand):
    path = brand / "board/board.json"
    if not path.is_file():
        raise SystemExit(f"cannot run: {path} is not there yet. `python studio/board.py --help` and `python studio/book.py --help` list its keys, "
                         "and examples/lung-deo/board/board.json is a full one")
    return json.loads(path.read_text(encoding="utf-8"))


def digest(brand):
    """What the page shows. An approval in the record does not make it old; another colour or rule does."""
    whole, data = plan_of(brand), rec.load(brand)
    plan = {key: whole[key] for key in READ if key in whole}
    files = [data["mark"]["master"], plan["pattern"]["file"], *(face["file"] for face in data["type"])]
    said = json.dumps([plan, *(data[key] for key in ("identity", "colours", "type", "rules"))], ensure_ascii=False, sort_keys=True)
    parts = [said.encode(), *(rec.inside(brand, name).read_bytes() for name in files), _shown(brand, data, plan).encode()]
    return hashlib.sha256(b"".join(hashlib.sha256(part).digest() for part in parts)).hexdigest()


def _shown(brand, data, plan):
    """What the picture shows: the files of its scene, or the packs that are drawn."""
    if "scene" in plan:
        return shots.digest(brand, rec.inside(brand, plan["scene"]))
    packs = [proof.standing(brand, s) for s in data["surfaces"] if s["material"] != "screen" and not artwork.lacks(brand, s)]
    return "".join(pack[0] for pack in packs if pack)


def range_of(brand, room):
    """Every finished pack as a drawing, for a page that has no studio picture yet."""
    shot = early.packs(brand, room, least=1, names=False)
    if not shot:
        raise SystemExit("cannot run: no pack is drawn yet, and board/board.json names no `scene`")
    return shot


def current(brand):
    """The page, while it still shows what the record and the files hold."""
    shot = brand / "board/board.jpg"
    if not shot.is_file():
        return None
    with Image.open(shot) as image:
        return shot if image.info.get("comment", b"").decode("ascii", "replace") == digest(brand) else None


def kept(brand, name):
    """The kept picture of a scene. Stops when a file it shows has changed since."""
    shot = rec.inside(brand, name).with_suffix(".jpg")
    if shot not in gallery.current(brand):
        raise SystemExit(f"cannot run: {name} has no picture of the files as they are now; take it again and run scripts/gallery.py")
    return shot


def places(plan):
    """Left edge and width of the four blocks under the picture, and the side margin."""
    if "grid" in plan:
        grid = Grid(plan["grid"], W)
        return grid.blocks([1] * len(COLUMNS)), grid.margin
    gap = (W - 2 * SIDE - sum(COLUMNS)) / (len(COLUMNS) - 1)
    return [(SIDE + sum(COLUMNS[:n]) + n * gap, wide) for n, wide in enumerate(COLUMNS)], SIDE


def main(brand, picture=None):
    brand = Path(brand).resolve()
    plan, page = plan_of(brand), Page(brand, W, H)
    needs.stop(brand, page.data, plan, "page")
    at, side = places(plan)
    if picture or "scene" in plan:
        page.photo(Path(picture) if picture else kept(brand, plan["scene"]), 0, 0, W, PHOTO, plan.get("crop"))
    else:
        with tempfile.TemporaryDirectory() as room:
            page.whole(range_of(brand, room), side, SIDE, W - 2 * side, PHOTO - 2 * SIDE)
    page.mark(at[0][0], TOP, at[0][1], TALL)
    inks(page, at[1][0], at[1][1] + 12, plan["inks"])                # each chip leaves 12 pixels to the next
    letters(page, at[2][0], at[2][1], plan["sample"])
    rules(page, at[3][0], at[3][1], plan["pattern"])
    drawn = subprocess.run(["rsvg-convert", "--unlimited", "-w", str(W)], input=page.svg().encode(), capture_output=True, check=True).stdout
    shot = brand / "board/board.jpg"
    with Image.open(io.BytesIO(drawn)) as image:
        image.convert("RGB").resize((WIDE, round(WIDE * H / W)), Image.LANCZOS).save(shot, quality=88, optimize=True, progressive=True,
                                                                                      comment=digest(brand).encode("ascii"))
    return shot, drawn


if __name__ == "__main__":
    print(f"wrote {main(*needs.words(__doc__, 1, 2))[0]}")
