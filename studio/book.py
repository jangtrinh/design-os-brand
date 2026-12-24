#!/usr/bin/env python3
"""The brand book as one PDF: why, mark, inks, letters, rules, every pack, the screen set, the flat print files and what is still open.

    python studio/book.py BRAND OUT.pdf

It reads the brand record and BRAND/board/board.json, the file of the brand page, with more keys:

    objects   [{"scene": a scene with a kept picture, "name": ..., "line": one sentence, "crop": optional}]
              an empty list until there are studio pictures
    screens   optional, pictures in the brand folder: the avatar, the cover, then the posts
    front     optional, the first page: a drawing, written like "pattern", or {"scene": ..., "crop": optional}; without it, every pack as a drawing
    open      what nobody has tested yet, one plain sentence each
    leave     optional, print files that are not part of this range, such as an older pack: their surface ids
    drawings  optional, what a maker needs beside the print files: [{"file": a measured drawing, "name": ..., "size": ...}]
              "titled": true when the drawing carries its own title, so the page does not say it twice
    together  optional, words that never part at the end of a line: ["range of motion"]
    white     optional, {"ground": a colour role, "line": ...}: the mark all in white on that colour

A picture that no longer shows the print files stops the book.
"""
import subprocess
import tempfile
from pathlib import Path

from PIL import Image

import flats
from design_os_brand.colour import lab_of
from board import kept, plan_of, range_of
from page import LETTERS, Page, hex_of, needs, on_white, rec

W, H, SIDE, PHOTO = 2400, 1800, 130, 1500
WORDS = {
    "vi": {"who": "Cho ai", "proof": "Vì sao tin", "never": "Không làm", "seed": "Cảm hứng", "free": "Khoảng trống quanh logo bằng {0}% chiều cao logo",
           "least": "Trên màn hình không nhỏ hơn {0} px chiều ngang", "ratio": "chữ {0} trên {1}, tương phản {2}", "flat": "File in",
           "draft": "bản nháp", "final": "bản đã duyệt", "none": "chưa có file in", "folded": "gấp xong {0}", "cut": "Nét hồng: cắt.", "fold": "Nét xanh đứt: gấp.", "units": "Bản vẽ cho xưởng, đơn vị mm. Trang này đã thu nhỏ: làm theo số ghi trên hình.", "equal": "{0} tấm, mỗi tấm {1}", "sheet": "cả tờ {0}", "open": "Còn phải thử", "avoid": "Tránh"},
    "en": {"who": "For", "proof": "Proof", "never": "Never", "seed": "Where it comes from", "free": "Free space round the mark: {0}% of its height",
           "least": "On a screen no narrower than {0} px", "ratio": "{0} text on {1}, contrast {2}", "flat": "Print files",
           "draft": "draft", "final": "approved", "none": "no print file yet", "folded": "{0} when folded", "cut": "Pink: cut.", "fold": "Blue dashes: fold.", "units": "Drawing for the maker, in mm. This page is reduced: go by the numbers.", "equal": "{0} pieces, {1} each", "sheet": "whole sheet {0}", "open": "Still to be tested", "avoid": "Avoid"},
}


def light(srgb):
    r, g, b = (v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in srgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(one, two):
    high, low = sorted((light(one), light(two)), reverse=True)
    return (high + 0.05) / (low + 0.05)


class Book:
    def __init__(self, brand):
        self.brand, self.plan, self.pages = brand, plan_of(brand), []
        self.data = rec.load(brand)
        needs.stop(brand, self.data, self.plan, "book")
        self.words = WORDS["vi" if self.data["identity"]["languages"][0] == "vi" else "en"]

    def page(self, ground="#ffffff"):
        page = Page(self.brand, W, H, ground)
        page.together = self.plan.get("together", ())
        self.pages.append(page)
        return page

    def cover(self):
        page, front = self.page(), self.plan.get("front")
        if not front:
            with tempfile.TemporaryDirectory() as room:
                page.whole(range_of(self.brand, room), SIDE, 70, W - 2 * SIDE, 860)
        elif "scene" in front:
            page.photo(kept(self.brand, front["scene"]), 0, 0, W, 960, front.get("crop"))
        else:
            page.part(front["file"], front["crop"], 0, 0, W, 960)
        page.mark(SIDE - 60, 1060, 1500, 640, shown=False)

    def why(self):
        page, base = self.page(), self.data["foundation"]
        size, y = 210, 330
        while len(page.lines(base["promise"], size, W - 2 * SIDE, page.bold)) > 3:
            size -= 6
        page.tell(SIDE, y, base["promise"], size, W - 2 * SIDE, size * 1.22, page.bold)
        room = (W - 2 * SIDE - 160) / 3
        columns = ((self.words["who"], [base["audience"]]), (self.words["proof"], base["proof"]), (self.words["never"], base["refuses"]))
        tall = max(72 + sum(50 * len(page.lines(row, 36, room)) + 18 for row in rows) for _, rows in columns)
        top = min(1180, H - SIDE - tall)                                      # a long list starts higher, never closer to the edge than the sides
        for n, (title, rows) in enumerate(columns):
            x, y = SIDE + n * (room + 80), top
            page.say(x, y, title, 48, page.bold)
            y += 72
            for row in rows:
                y = page.tell(x, y, row, 36, room, 50) + 18

    def mark(self):
        page, mark, words = self.page(), self.data["mark"], self.words
        forms, hero = mark.get("forms", []), self.data["taste"]["heroes"][0]
        x, room = 1560, W - 1560 - SIDE
        _, high = page.mark(SIDE, SIDE, 1300 if forms else W - 2 * SIDE, 900)
        y, top = SIDE + high + 80, SIDE if forms else SIDE + high + 70
        page.say(SIDE, y, words["free"].format(f"{mark['clear_space']['share_of_height'] * 100:g}"), 36)
        page.say(SIDE, y + 56, words["least"].format(mark["min_width_px"]), 36)
        tall = 520 if forms else H - SIDE - 170 - top
        page.held(hero["file"], x, top, room, tall)
        page.say(x, top + tall + 80, words["seed"], 36, page.bold)
        page.tell(x, top + tall + 136, hero["why"], 36, room, 50)
        shown = [(form["file"], form["use"], None) for form in forms]
        if "white" in self.plan:
            shown.append((mark["master"], self.plan["white"]["line"], hex_of(page.known[self.plan["white"]["ground"]]["srgb"])))
        wide = (W - 2 * SIDE - 80 * (len(shown) - 1)) / max(1, len(shown))
        for n, (file, line, ground) in enumerate(shown):
            x = SIDE + n * (wide + 80)
            if ground:
                page.field(x, 1190, min(wide, 720), 320, ground)
                page.held(file, x + 60, 1230, min(wide, 720) - 120, 240, white=True)
            else:
                page.held(file, x, 1220, min(wide, 620), 260)
            page.tell(x, 1580, line, 32, wide, 46)

    def inks(self):
        page, roles = self.page(), self.plan["inks"]
        step = W / len(roles)
        for n, role in enumerate(roles):
            one, x = page.known[role], n * step
            pale = min(one["srgb"]) > 0.93
            page.field(x, 0, step, 1130, hex_of(one["srgb"]))
            if pale:
                page.field(x, 0, step, 1130, "none", page.pale)
            y = page.tell(x + 40, 1210, one["name"], 44, step - 60, 54, page.bold)
            y = page.tell(x + 40, y + 6, page.mix(role), 30, step - 60, 42)
            page.say(x + 40, y, hex_of(one["srgb"]), 30, ink=page.soft)
            if "spot" in one:                                        # what an ink maker matches by eye and by meter
                page.say(x + 40, y + 42, "Lab D50 " + " ".join(f"{v:.0f}" for v in lab_of(one["srgb"])), 30, ink=page.soft)
        pairs = [pair for pair in self.data["pairs"] if pair["use"] == "text" and {pair["front"], pair["back"]} <= set(page.known)][:3]
        wide = (W - 2 * SIDE - 60 * (len(pairs) - 1)) / max(1, len(pairs))
        for n, pair in enumerate(pairs):
            front, back, x = page.known[pair["front"]], page.known[pair["back"]], SIDE + n * (wide + 60)
            page.field(x, 1490, wide, 170, hex_of(back["srgb"]), page.pale if min(back["srgb"]) > 0.9 else None)
            ratio = f"{contrast(front['srgb'], back['srgb']):.1f}"
            said = self.words["ratio"].format(front["name"].lower(), back["name"].lower(), ratio.replace(".", ",") if page.language == "vi" else ratio)
            page.say(x + 40, 1590, said, page.fitted(said, 38, page.text, wide - 80), ink=hex_of(front["srgb"]))

    def letters(self):
        page = self.page(Page(self.brand, 1, 1).ink)
        sample, white = self.plan["sample"], "#ffffff"
        size = page.fitted(sample, 620, page.bold, W - 2 * SIDE)
        page.say(SIDE, 250 + size * 0.72, sample, size, page.bold, white)
        for y, words, font in ((1180, LETTERS[page.language][0], page.bold), (1350, LETTERS[page.language][1], page.text)):
            page.say(SIDE, y, words, page.fitted(words, 100, font, W - 2 * SIDE), font, white)
        x = SIDE
        for name, use in page.families(full=True):
            page.say(x, H - 190, name, 44, page.bold, white)
            page.say(x, H - SIDE, use, 36, ink=white)
            x += max(page.width(name, 44, page.bold), page.width(use, 36, page.text)) + 120

    def rules(self):
        page, pattern, rows = self.page(), self.plan["pattern"], [rule["statement"] for rule in self.data["rules"]]
        page.part(pattern["file"], pattern["crop"], 0, 0, W, 1080)
        room = (W - 2 * SIDE - 80 * (len(rows) - 1)) / len(rows)
        for n, row in enumerate(rows):
            page.tell(SIDE + n * (room + 80), 1220, row, 46, min(room, 1100), 64, page.bold)
        page.say(SIDE, H - 190, f"{self.words['avoid']}:", 32, page.bold)
        page.tell(SIDE, H - 140, ". ".join(self.data["taste"]["vetoes"]) + ".", 32, W - 2 * SIDE, 46)

    def item(self, one):
        page, shot = self.page(), kept(self.brand, one["scene"])
        with Image.open(shot) as image:
            tall = image.height > image.width
        if tall:
            page.photo(shot, 0, 0, 1440, H, one.get("crop"))
            y = page.tell(1530, 1290, one["name"], 104, 760, 118, page.bold)
            page.tell(1530, y + 4, one["line"], 40, 760, 56)
        else:
            page.photo(shot, 0, 0, W, PHOTO, one.get("crop"))
            size = page.fitted(one["name"], 104, page.bold, 900)
            page.say(SIDE, 1690, one["name"], size, page.bold)
            page.tell(1110, 1640, one["line"], 40, W - 1110 - SIDE, 56)

    def screens(self):
        page, names = self.page(), self.plan["screens"]
        shots = [rec.inside(self.brand, name) for name in names]
        wide = (W - 2 * SIDE - 2 * 50) / 3
        for n, shot in enumerate(shots[2:5]):
            page.photo(shot, SIDE + n * (wide + 50), SIDE, wide, wide * 1.25)
        y = SIDE + wide * 1.25 + 70
        high = (W - 2 * SIDE - 50) / (1 + 1640 / 624)          # the avatar and the cover together are as wide as the posts
        page.photo(shots[0], SIDE, y, high, high)
        page.photo(shots[1], SIDE + high + 50, y, high * 1640 / 624, high)

    def flats(self, most=6):
        rows = [s for s in self.data["surfaces"] if "artwork" in s and "dieline" in s and s["id"] not in self.plan.get("leave", [])]
        for first in range(0, len(rows), most):
            flats.draw(self.page(on_white(Page(self.brand, 1, 1).ink, 0.09)), (W, H, SIDE), self.words, rows[first:first + most], first == 0)

    def drawings(self):
        for row in self.plan.get("drawings", []):
            flats.drawing(self.page(), (W, H, SIDE), self.words, row)

    def still_open(self):
        page, y = self.page(), 470
        page.say(SIDE, 250, self.words["open"], 120, page.bold)
        for row in self.plan["open"]:
            y = page.tell(SIDE, y, row, 48, 1900, 66) + 40

    def build(self):
        self.cover(), self.why(), self.mark(), self.inks(), self.letters(), self.rules()
        for one in self.plan.get("objects", []):
            self.item(one)
        if self.plan.get("screens"):
            self.screens()
        self.flats(), self.drawings(), self.still_open()
        for n, page in enumerate(self.pages[1:], 2):
            page.say(W - SIDE - page.width(str(n), 28, page.text), H - 60, str(n), 28, ink="#ffffff" if n == 5 else page.soft)
        return self.pages


def main(brand, out):
    with tempfile.TemporaryDirectory() as room:
        files = []
        for n, page in enumerate(Book(Path(brand).resolve()).build()):
            files.append(Path(room) / f"{n:02}.svg")
            files[-1].write_text(page.svg(), encoding="utf-8")
        subprocess.run(["rsvg-convert", "--unlimited", "-f", "pdf", "-o", str(out), *map(str, files)], check=True)
    return out, len(files)


if __name__ == "__main__":
    print("wrote {} with {} pages".format(*main(*needs.words(__doc__, 2, 2))))
