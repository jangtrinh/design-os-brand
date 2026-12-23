#!/usr/bin/env python3
"""One page for one brand: a studio picture, the mark in its free space, the inks, the letters, the pattern and the rules.

    python studio/board.py BRAND [PICTURE.png]

It reads BRAND/board/board.json and writes board.jpg beside it. Every word, colour and shape comes from the brand record and its files.
Name the full-size picture when you have it; without one the kept picture of the scene is used.

    scene     the scene of the picture, such as stage/family.json
    crop      left, top and width of the part to show, as shares of the picture's width
    pattern   {"file": a drawing in the brand folder, "crop": [left, top, width] in its own units}
    sample    a word or two to set large
    inks      colour roles, in order
"""
import base64
import hashlib
import io
import json
import subprocess
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]

import gallery  # noqa: E402
from design_os_brand import record as rec, typeface  # noqa: E402

W, H, PHOTO, SIDE = 2400, 1740, 1130, 72
COLUMNS = (470, 700, 460, 434)                   # mark, inks, letters, pattern with the rules
TOP, TALL, SMALL, LINE = PHOTO + 76, 250, 21, 29
LETTERS, PANGRAM = "ĂÂĐÊÔƠƯ ăâđêôơư 0123456789", "Ngạ nguyễn khuỷu trở về ngõ nhỏ"
WIDE = 1800                                      # pixels of the kept page


def hex_of(srgb):
    return "#" + "".join(f"{round(v * 255):02x}" for v in srgb)


def on_white(ink, share):
    return "#" + "".join(f"{round(int(ink[i:i + 2], 16) * share + 255 * (1 - share)):02x}" for i in (1, 3, 5))


class Page:
    def __init__(self, brand):
        self.brand, self.data, self.out = brand, rec.load(brand), []
        fonts = [rec.inside(brand, face["file"]) for face in self.data["type"]]
        self.bold, self.text = fonts[0], fonts[-1]
        self.ink = hex_of(min(self.data["colours"], key=lambda c: sum(c["srgb"]))["srgb"])
        for colour in self.data["colours"]:                          # the darkest colour that is not a plain black
            if max(colour["srgb"]) - min(colour["srgb"]) > 0.02 and sum(colour["srgb"]) < 1:
                self.ink = hex_of(colour["srgb"])
                break
        self.soft, self.pale = on_white(self.ink, 0.68), on_white(self.ink, 0.3)

    def width(self, words, size, font):
        return typeface.outline(font, words, size).width

    def say(self, x, y, words, size, font, ink):
        self.out.append(f'<path transform="translate({x:.2f} {y:.2f})" d="{typeface.outline(font, words, size).d}" fill="{ink}"/>')

    def fitted(self, words, size, font, room):
        while self.width(words, size, font) > room:
            size *= 0.98
        return size

    def lines(self, words, size, room):
        out = [""]
        for word in words.split():
            longer = f"{out[-1]} {word}".strip()
            if self.width(longer, size, self.text) <= room or not out[-1]:
                out[-1] = longer
            else:
                out.append(word)
        return out

    def box(self, file):
        found = file.read_text(encoding="utf-8").split('viewBox="')[1].split('"')[0]
        return [float(v) for v in found.replace(",", " ").split()]

    def drawing(self, file, x, y, wide, tall, view):
        """Part of a drawing. The file goes in whole, so nothing is drawn again."""
        left, top, w, h = self.box(file)
        body = base64.b64encode(file.read_bytes()).decode()
        self.out.append(f'<svg x="{x:.2f}" y="{y:.2f}" width="{wide:.2f}" height="{tall:.2f}" viewBox="{" ".join(f"{v:.3f}" for v in view)}">'
                        f'<image x="{left}" y="{top}" width="{w}" height="{h}" href="data:image/svg+xml;base64,{body}"/></svg>')


def photo(page, file, crop):
    with Image.open(file) as whole:
        x, y, w = (share * whole.width for share in crop)
        cut = whole.convert("RGB").resize((W, PHOTO), Image.LANCZOS, box=(x, y, x + w, y + w * PHOTO / W))
    room = io.BytesIO()
    cut.save(room, "JPEG", quality=94)
    page.out.append(f'<image width="{W}" height="{PHOTO}" href="data:image/jpeg;base64,{base64.b64encode(room.getvalue()).decode()}"/>')


def mark(page, x, wide):
    file = rec.inside(page.brand, page.data["mark"]["master"])
    left, top, w, h = page.box(file)
    free = page.data["mark"]["clear_space"]["share_of_height"] * h
    k = min(wide / (w + 2 * free), TALL / (h + 2 * free))
    page.out.append(f'<path d="M{x} {TOP}h{(w + 2 * free) * k:.1f}v{(h + 2 * free) * k:.1f}h{-(w + 2 * free) * k:.1f}Z" fill="none" stroke="{page.pale}" '
                    'stroke-width="2" stroke-dasharray="7 7"/>')
    page.drawing(file, x + free * k, TOP + free * k, w * k, h * k, (left, top, w, h))


def inks(page, x, wide, roles):
    known, step = {c["role"]: c for c in page.data["colours"]}, wide / len(roles)
    for n, role in enumerate(roles):
        one, at = known[role], x + n * step
        edge = f' stroke="{page.pale}" stroke-width="2"' if min(one["srgb"]) > 0.93 else ""
        page.out.append(f'<path d="M{at:.1f} {TOP}h{step - 12:.1f}v{TALL}h{12 - step:.1f}Z" fill="{hex_of(one["srgb"])}"{edge}/>')
        below = TOP + TALL + 36
        for line in page.lines(one["name"], 23, step - 14):
            page.say(at, below, line, 23, page.text, page.ink)
            below += LINE
        mixed = "Mực pha riêng" if "spot" in one else "Giấy để trắng" if not any(one["cmyk"]) else " ".join(f"{a}{v:g}" for a, v in zip("CMYK", one["cmyk"]) if v)
        for line in page.lines(mixed, 19, step - 14):
            page.say(at, below, line, 19, page.text, page.soft)
            below += 24


def letters(page, x, wide, sample):
    size = page.fitted(sample, 300, page.bold, wide)
    y = TOP + min(TALL, size * 0.74)
    page.say(x, y, sample, size, page.bold, page.ink)
    for font, words in ((page.bold, LETTERS), (page.text, PANGRAM)):
        y += 57
        page.say(x, y, words, page.fitted(words, 34, font, wide), font, page.ink)
    names = dict.fromkeys(face["family"].replace(" Bold", "").replace(" Medium", "") for face in page.data["type"])
    page.say(x, max(y + 60, TOP + TALL + 36), " và ".join(names), 23, page.text, page.soft)


def rules(page, x, wide, pattern):
    left, top, w = pattern["crop"]
    page.drawing(rec.inside(page.brand, pattern["file"]), x, TOP, wide, TALL, (left, top, w, w * TALL / wide))
    y = TOP + TALL + 36
    for rule in page.data["rules"]:
        for line in page.lines(rule["statement"], SMALL, wide):
            page.say(x, y, line, SMALL, page.text, page.ink)
            y += LINE
        y += 10
    if y > H:
        raise SystemExit(f"cannot run: the rules end {y - H:.0f} pixels below the page; shorten a rule in brand.json")


def digest(brand):
    """What the page shows. An approval in the record does not make it old; another colour or rule does."""
    plan, data = json.loads((brand / "board/board.json").read_text(encoding="utf-8")), rec.load(brand)
    files = [data["mark"]["master"], plan["pattern"]["file"], *(face["file"] for face in data["type"])]
    said = json.dumps([plan, *(data[key] for key in ("identity", "colours", "type", "rules"))], ensure_ascii=False, sort_keys=True)
    parts = [said.encode(), *(rec.inside(brand, name).read_bytes() for name in files), gallery.digest(brand, rec.inside(brand, plan["scene"])).encode()]
    return hashlib.sha256(b"".join(hashlib.sha256(part).digest() for part in parts)).hexdigest()


def current(brand):
    """The page, while it still shows what the record and the files hold."""
    shot = brand / "board/board.jpg"
    if not shot.is_file():
        return None
    with Image.open(shot) as image:
        return shot if image.info.get("comment", b"").decode("ascii", "replace") == digest(brand) else None


def main(brand, picture=None):
    brand = Path(brand).resolve()
    plan, page = json.loads((brand / "board/board.json").read_text(encoding="utf-8")), Page(brand)
    scene = rec.inside(brand, plan["scene"])
    if picture is None and scene.with_suffix(".jpg") not in gallery.current(brand):
        raise SystemExit(f"cannot run: {plan['scene']} has no picture of the files as they are now; take it again and run scripts/gallery.py")
    photo(page, Path(picture) if picture else scene.with_suffix(".jpg"), plan["crop"])
    gap = (W - 2 * SIDE - sum(COLUMNS)) / (len(COLUMNS) - 1)
    at = [SIDE + sum(COLUMNS[:n]) + n * gap for n in range(len(COLUMNS))]
    mark(page, at[0], COLUMNS[0])
    inks(page, at[1], COLUMNS[1] + 12, plan["inks"])
    letters(page, at[2], COLUMNS[2], plan["sample"])
    rules(page, at[3], COLUMNS[3], plan["pattern"])
    text = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}"><path d="M0 0H{W}V{H}H0Z" fill="#ffffff"/>'
            f'{"".join(page.out)}</svg>')
    drawn = subprocess.run(["rsvg-convert", "--unlimited", "-w", str(W)], input=text.encode(), capture_output=True, check=True).stdout
    shot = brand / "board/board.jpg"
    with Image.open(io.BytesIO(drawn)) as image:
        image.convert("RGB").resize((WIDE, round(WIDE * H / W)), Image.LANCZOS).save(shot, quality=88, optimize=True, progressive=True,
                                                                                      comment=digest(brand).encode("ascii"))
    return shot, drawn


if __name__ == "__main__":
    if len(sys.argv) not in (2, 3) or sys.argv[1] in ("-h", "--help"):
        raise SystemExit(__doc__)
    print(f"wrote {main(*sys.argv[1:])[0]}")
