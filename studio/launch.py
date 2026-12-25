#!/usr/bin/env python3
"""Every launch picture of a brand, made from one table. Change a word in the table and make them again; nobody edits a finished picture.

    python studio/launch.py BRAND [WORD ...]          makes the pictures of the table, or only those whose file name holds a WORD
    python studio/launch.py BRAND --templates OUT     the same pictures as SVG files with live text, one picture to replace and the safe area as a hidden layer

The table is the file that `launch` names in the brand record. `design-os-brand launch` checks what was made. For each picture:

    size       {"limit": "instagram-story-ad"}: a size with a source, see `design-os-brand limits picture`; or {"px": [1200, 630], "from": "page, day"}.
               `safe` adds free edges, as shares of the side: top, right, bottom, left
    layout     over: words stand on the picture; above: the picture is above the words; beside: the picture is to the right of the words
    picture    a photo or a drawing in the brand folder; `crop` is left, top and width as shares of its width; `share` is how much of the page it takes
    tile       a drawing with the kind `pattern` fills its room with tiles; this is the width of one, as a share of the shorter side, 0.25 without it
    words      the first line is large, the others are small. `big` is the height of the large letters as a share of the shorter side
    stand      where the words stand on a picture that fills the page: top, bottom, top-right or bottom-right
    ink, ground, mark, mark_share     colour roles, the corner of the mark, and its width as a share of the page. `mark_form` takes a form of the mark instead
               of the master, for a ground where the master cannot be seen

It never writes over a file that it did not make itself, and `made.json` tells which those are: a picture that somebody changed is kept and named.
`--templates` takes a new or empty folder, or one that holds only templates of this tool that nobody has changed.
"""
import argparse
import hashlib
import html
import io
import json
import subprocess
from pathlib import Path

from fontTools.ttLib import TTFont, TTLibError
from PIL import Image

import repeat
from page import Page, hex_of, rec

from design_os_brand import colour, launch, mark, svg, typeface

SMALL, LEAD, READ = 0.42, 1.14, 1.42             # small words over large ones, and the steps between lines
MARGIN = 0.065                                   # of the shorter side, where the size gives no free edge
SIGNED = "<!-- studio/launch.py "                 # a template ends with this and the hash of what stands before it
BIG, MARK = 0.105, 0.24


class Sheet(Page):
    """A page that remembers where its words and its mark stand, and what it looked like before the words came."""

    def __init__(self, brand, row):
        self.row, self.size = row, launch.size_of(row)
        wide, high = self.size["px"]
        super().__init__(brand, wide, high)
        self.ground = hex_of(self.known[row["ground"]]["srgb"]) if "ground" in row else "#ffffff"
        self.pen = hex_of(self.known[row["ink"]]["srgb"]) if "ink" in row else self.ink
        self.out = [f'<path d="M0 0H{wide}V{high}H0Z" fill="{self.ground}"/>']
        edge = MARGIN * min(wide, high)
        top, right, bottom, left = self.size["safe"]
        self.room = [max(edge, left * wide), max(edge, top * high), wide - max(edge, right * wide), high - max(edge, bottom * high)]
        self.boxes, self.live, self.stretched, self.bare, self.under = [], [], 0, None, None

    def picture(self, x, y, wide, tall):
        file, crop = rec.inside(self.brand, self.row["picture"]), self.row.get("crop")
        repeat.refuse(self.data, self.row, self.row["picture"])
        if repeat.is_pattern(self.data, self.row["picture"]) and not crop:
            repeat.lay(self, self.row["picture"], x, y, wide, tall, self.row.get("tile", repeat.TILE))
            return
        if file.suffix.lower() == ".svg":
            _, _, w, h = self.box(file)
            across = crop[2] * w if crop else min(w, h * wide / tall)
            left, top = (crop[0] * w, crop[1] * w) if crop else ((w - across) / 2, h - across * tall / wide)
            self.part(self.row["picture"], (left, top, across), x, y, wide, tall)
            return
        self.photo(file, x, y, wide, tall, crop)
        with Image.open(file) as shot:
            used = crop[2] * shot.width if crop else min(shot.width, shot.height * wide / tall)
        self.stretched = round(wide / used, 2)

    def set_mark(self, taken):
        """The mark in one corner of the free room. `taken` is how much of the page the picture leaves to it."""
        where, share = self.row.get("mark", "top-left"), self.row.get("mark_share", MARK)
        if where == "none":
            return None
        name = launch.mark_file(self.data, self.row)
        _, _, w, h = self.box(rec.inside(self.brand, name))
        wide = share * self.wide
        tall, (x0, y0, x1, y1) = wide * h / w, taken
        x, y = x0 if "left" in where else x1 - wide, y0 if "top" in where else y1 - tall
        self.under = len(self.out)
        self.drawing(name, x, y, wide, tall)
        self.boxes.append({"what": "mark", "box": [x, y, x + wide, y + tall]})
        return y, tall

    def write(self, room, foot):
        """The words in a room, from its top, or down to its foot."""
        self.bare, (x, y0, x1, y1) = len(self.out), room
        big, lines = self.row.get("big", BIG) * min(self.wide, self.high), []
        for n, words in enumerate(self.row["words"]):
            font, size = (self.text, big * SMALL) if n else (self.bold, big)
            for line in self.lines(words, size, x1 - x, font):
                size = self.fitted(line, size, font, x1 - x)
                lines.append((line, font, size, size * (READ if n else LEAD)))
        heights = [step for *_, step in lines]
        y = y1 - sum(heights) if foot else y0
        for n, (line, font, size, step) in enumerate(lines):
            base = y + size * 0.86 + (step - size * LEAD) * bool(n)
            self.say(x, base, line, size, font, self.pen)
            made = typeface.outline(font, line, size)
            self.boxes.append({"what": line, "box": [x, base - size * 0.78, x + made.width, base + size * 0.22], "size": size})
            self.live.append((x, base, line, size, font))
            y += step

    def build(self):
        row, (x0, y0, x1, y1) = self.row, self.room
        kind = row.get("layout") or ("beside" if self.wide > 1.3 * self.high else "above")
        gap, words = 0.05 * min(self.wide, self.high), [x0, y0, x1, y1]
        if "picture" in row and kind == "over":
            self.picture(0, 0, self.wide, self.high)
            if "right" in row.get("stand", "top"):
                words[0] = self.wide * (1 - row.get("share", 0.5))
            elif self.wide > 1.3 * self.high:
                words[2] = self.wide * row.get("share", 0.5)
        elif "picture" in row and kind == "above":
            tall = self.high * row.get("share", 0.62)
            self.picture(0, 0, self.wide, tall)
            words[1] = max(y0, tall + gap)
        elif "picture" in row:
            left = self.wide * (1 - row.get("share", 0.55))
            self.picture(left, 0, self.wide - left, self.high)
            words[2] = left - gap
        foot = "bottom" in row.get("stand", "top")
        spot = self.set_mark(words if kind != "over" else self.room)
        if spot and spot[0] < self.high / 2 and not foot:
            words[1] = max(words[1], spot[0] + spot[1] + gap)
        elif spot and spot[0] > self.high / 2 and foot:
            words[3] = min(words[3], spot[0] - gap)
        self.write(words, foot)
        return self


def drawn(text, wide):
    done = subprocess.run(["rsvg-convert", "--unlimited", "-w", str(wide)], input=text.encode(), capture_output=True, check=True)
    return Image.open(io.BytesIO(done.stdout)).convert("RGB")


def inks(file):
    """The colours of a mark that can be seen. A picture file has no such list, so an eye must judge it."""
    return sorted(fill.lower() for fill in mark.visible_by_colour(svg.read(file).shapes)) if file.suffix.lower() == ".svg" else []


def behind(shot, box, size, ink):
    """The lowest contrast between the words and any patch of the ground they stand on."""
    x0, y0, x1, y1 = (round(v) for v in box)
    part, step = shot.crop((x0, y0, max(x1, x0 + 1), max(y1, y0 + 1))), max(1, round(size / 8))
    part = part.resize((max(1, part.width // step), max(1, part.height // step)), Image.BOX)
    tones = {part.getpixel((x, y)) for x in range(part.width) for y in range(part.height)}
    pen = [int(ink[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return round(min(colour.contrast(pen, [v / 255 for v in tone]) for tone in tones), 2)


def make(brand, row, made=()):
    target = rec.inside(brand, row["file"])
    if target.is_file() and row["file"] not in made:
        raise launch.LaunchError(f"{row['file']} is already there and this tool did not make it; move it away, or give the picture another name")
    if target.is_file() and made[row["file"]]["sha256"] != rec.digest(target):
        raise launch.LaunchError(f"{row['file']} was changed after this tool made it, so it is kept; move it away, or give the picture another name")
    sheet = Sheet(brand, row).build()
    whole, sheet.out = sheet.out, sheet.out[:sheet.bare]
    ground = drawn(sheet.svg(), sheet.wide)
    sheet.out = whole[:sheet.under]
    bare = drawn(sheet.svg(), sheet.wide) if sheet.under else None
    sheet.out, held = whole, inks(rec.inside(brand, launch.mark_file(sheet.data, row)))
    target.parent.mkdir(parents=True, exist_ok=True)
    shot = drawn(sheet.svg(), sheet.wide)
    shot.save(target, **({"format": "PNG"} if target.suffix.lower() == ".png" else {"format": "JPEG", "quality": 88, "subsampling": 0}))
    for one in sheet.boxes:
        if "size" in one:
            one["contrast"], one["size"] = behind(ground, one["box"], one["size"], sheet.pen), round(one["size"], 1)
        elif held:
            one["inks"] = {ink: behind(bare, one["box"], one["box"][3] - one["box"][1], ink) for ink in held}
        one["box"] = [round(v, 1) for v in one["box"]]
    note = {"from": launch.digest(brand, sheet.data, row), "sha256": rec.digest(target), "boxes": sheet.boxes,
            **({"stretched": sheet.stretched} if sheet.stretched else {})}
    return {**note, "seal": launch.seal(note)}


def face(font):
    """How a design tool finds this font: its family and its weight."""
    with TTFont(font) as read:
        names = read["name"]
        return names.getDebugName(16) or names.getDebugName(1), read["OS/2"].usWeightClass


def template(brand, row):
    sheet = Sheet(brand, row).build()
    held, ink = sheet.out[:sheet.bare], sheet.pen
    has_mark = row.get("mark", "top-left") != "none"
    mark = held.pop() if has_mark else ""
    text = "".join(f'<text x="{x:.1f}" y="{y:.1f}" font-family="{html.escape(face(font)[0])}" font-weight="{face(font)[1]}" font-size="{size:.1f}" fill="{ink}">{html.escape(line)}</text>'
                   for x, y, line, size, font in sheet.live)
    x0, y0, x1, y1 = sheet.room
    guide = f'<path d="M{x0:.1f} {y0:.1f}H{x1:.1f}V{y1:.1f}H{x0:.1f}Z" fill="none" stroke="#e6007e" stroke-width="3" stroke-dasharray="12 9"/>'
    layers = (("Picture", "".join(held)), ("Mark", mark), ("Words", text))
    sheet.out = [f'<g id="{name}">{body}</g>' for name, body in layers if body] + [f'<g id="Safe-area" display="none">{guide}</g>']
    return sheet.svg()


def signed(text):
    return f"{text}{SIGNED}{hashlib.sha256(text.encode()).hexdigest()} -->\n"


def ours(path):
    """Whether this tool wrote the template and nobody has changed it since."""
    try:
        text = path.read_bytes().decode("utf-8")
    except (OSError, UnicodeDecodeError):
        return False
    return signed(text.rpartition(SIGNED)[0]) == text


def templates(brand, data, rows, out):
    if out.exists() and not out.is_dir():
        raise launch.LaunchError(f"{out} is a file; name a new folder")
    other = next((path for path in sorted(out.rglob("*")) if path.is_file() and not path.name.startswith(".") and not ours(path)), None)
    if other:
        raise launch.LaunchError(f"{other} is not a template that this tool made and nobody changed, so nothing is written; name an empty folder")
    every = launch.handed(row["file"] for row in launch.table(brand, data)["pictures"])
    stems = [Path(to).with_suffix(".svg") for to in every.values()]
    for row in rows:
        to = Path(every[row["file"]])
        if stems.count(to.with_suffix(".svg")) > 1:                    # a.jpg and a.png
            to = to.with_name(f"{to.stem}-{to.suffix[1:]}{to.suffix}")
        path = out / to.with_suffix(".svg")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(signed(template(brand, row)), encoding="utf-8", newline="")
        print("wrote", path)
    print("install these fonts before you open a template:", ", ".join(dict.fromkeys(one["file"] for one in (data["type"][0], data["type"][-1]))))


def main():
    ask = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ask.add_argument("brand", type=Path)
    ask.add_argument("words", nargs="*", metavar="WORD")
    ask.add_argument("--templates", type=Path, metavar="OUT")
    args = ask.parse_args()
    data = rec.load(args.brand)
    absent = [part for part in ("mark", "colours", "type", "launch") if not data.get(part)]
    if absent:
        raise SystemExit(f"cannot run yet. {rec.FILE} has no {', '.join(absent)}")
    rows = [row for row in launch.table(args.brand, data)["pictures"] if not args.words or any(word in row["file"] for word in args.words)]
    if not rows:
        raise SystemExit("cannot run: no picture of the table has this in its name")
    missing = [f"{row['file']}: {line}" for row in rows for line in launch.lacks(args.brand, data, row)]
    if missing:
        raise SystemExit("cannot run yet. Still missing:\n" + "\n".join(f"  {line}" for line in missing))
    if args.templates:
        templates(args.brand, data, rows, args.templates)
        return
    kept, made = rec.inside(args.brand, launch.made_file(data)), launch.made(args.brand, data)
    names = [row["file"] for row in launch.table(args.brand, data)["pictures"]]
    for row in rows:
        try:
            made[row["file"]] = make(args.brand, row, made)
        except (typeface.FontError, svg.SvgError, rec.RecordError, OSError) as error:
            raise launch.LaunchError(f"{row['file']}: {error}") from None
        except (subprocess.CalledProcessError, ValueError, OverflowError, MemoryError, Image.DecompressionBombError):
            raise launch.LaunchError(f"{row['file']}: the picture cannot be drawn; check `size`, `big` and `mark_share` in the table") from None
        kept.write_text(json.dumps({name: made[name] for name in names if name in made}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")   # after each one, so a stop loses none
        print("wrote", row["file"], *launch.size_of(row)["px"])


if __name__ == "__main__":
    try:
        main()
    except (launch.LaunchError, rec.RecordError, typeface.FontError, svg.SvgError, TTLibError, OSError) as error:
        raise SystemExit(f"cannot run: {error}") from None
