"""One page that shows a brand: words as outlines of its own fonts, its drawings, its pictures. The brand page and the book are made of it."""
import base64
import io
import re
import sys
from pathlib import Path

from PIL import Image
from shapely import line_merge

ROOT = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]

from design_os_brand import dieline, record as rec, typeface  # noqa: E402

import needs  # noqa: E402

LETTERS = {"vi": ("ĂÂĐÊÔƠƯ ăâđêôơư 0123456789", "Chỗ nghỉ giữa ngõ, gió vẫn thổi nhẹ"),
           "en": ("ABCDEFGHJKM abcdefghjkm 0123456789", "Quick wizards jump over the lazy fox")}
MIX = {"vi": ("Mực pha riêng, gần với {0}", "Giấy để trắng", " và "), "en": ("Its own mixed ink, near {0}", "Bare paper", " and ")}
USES = {"vi": {"display": "chữ lớn", "text": "chữ đọc", "label": "chữ nhỏ trên bao bì"}, "en": {"display": "large words", "text": "running words", "label": "small words on packs"}}


def hex_of(srgb):
    return "#" + "".join(f"{round(v * 255):02x}" for v in srgb)


def on_white(ink, share):
    return "#" + "".join(f"{round(int(ink[i:i + 2], 16) * share + 255 * (1 - share)):02x}" for i in (1, 3, 5))


def plain(strip):
    """Nothing but table along this edge: no step in its colour from one place to the next. Table alone steps by 4 at most, an object by 13 or more."""
    tones = [strip.getpixel((0, y)) for y in range(strip.height)]
    return all(abs(a - b) < 8 for one, two in zip(tones, tones[1:]) for a, b in zip(one, two))


def widened(shot, shape):
    """A picture much narrower than the room, with its empty table carried on to the left and right, so that nothing is cut off.
    One that is nearly as wide, or has an object at its edge, stays as it is: the edge would smear. It loses a strip at the top and the bottom."""
    more = round((shot.height * shape - shot.width) / 2)
    strips = [shot.crop((edge, 0, edge + 12, shot.height)).resize((1, max(2, shot.height // 40)), Image.BOX) for edge in (0, shot.width - 12)]
    if shot.width > 0.93 * shot.height * shape or not all(map(plain, strips)):
        return shot
    out = Image.new("RGB", (shot.width + 2 * more, shot.height))
    for strip, at in zip(strips, (0, more + shot.width)):
        out.paste(strip.resize((more, shot.height), Image.BICUBIC), (at, 0))
    out.paste(shot, (more, 0))
    return out


class Page:
    def __init__(self, brand, wide, high, ground="#ffffff"):
        self.brand, self.data, self.wide, self.high = brand, rec.load(brand), wide, high
        self.together = ()                                           # phrases that stay on one line
        self.out = [f'<path d="M0 0H{wide}V{high}H0Z" fill="{ground}"/>']
        fonts = [rec.inside(brand, face["file"]) for face in self.data["type"]]
        self.bold, self.text = fonts[0], fonts[-1]
        self.language = "vi" if self.data["identity"]["languages"][0] == "vi" else "en"
        self.known = {colour["role"]: colour for colour in self.data["colours"]}
        self.ink = hex_of(min(self.data["colours"], key=lambda c: sum(c["srgb"]))["srgb"])
        for colour in self.data["colours"]:                          # the first dark colour that is not a plain black
            if max(colour["srgb"]) - min(colour["srgb"]) > 0.02 and sum(colour["srgb"]) < 1:
                self.ink = hex_of(colour["srgb"])
                break
        self.soft, self.pale = on_white(self.ink, 0.68), on_white(self.ink, 0.3)

    def width(self, words, size, font):
        return typeface.outline(font, words, size).width

    def say(self, x, y, words, size, font=None, ink=None):
        self.out.append(f'<path transform="translate({x:.2f} {y:.2f})" d="{typeface.outline(font or self.text, words, size).d}" fill="{ink or self.ink}"/>')

    def fitted(self, words, size, font, room):
        while self.width(words, size, font) > room:
            size *= 0.98
        return size

    def lines(self, words, size, room, font=None):
        """As few lines as fit, then as even as they can be, so that no single word is left on the last one."""
        for phrase in self.together:
            words = words.replace(phrase, phrase.replace(" ", "\u00a0"))
        out = self._broken(words, size, room, font)
        while len(out) > 1:
            closer = self._broken(words, size, room := room * 0.97, font)
            if len(closer) > len(out) or max(self.width(line, size, font or self.text) for line in closer) > room:
                break
            out = closer
        return out

    def _broken(self, words, size, room, font):
        out = [""]
        for word in words.split(" "):
            longer = f"{out[-1]} {word}".strip()
            if self.width(longer, size, font or self.text) <= room or not out[-1]:
                out[-1] = longer
            else:
                out.append(word)
        return out

    def tell(self, x, y, words, size, room, step, font=None, ink=None):
        """Words over as many lines as they need. Returns the height of the next line."""
        for line in self.lines(words, size, room, font):
            self.say(x, y, line, size, font, ink)
            y += step
        return y

    def field(self, x, y, wide, high, ink, edge=None):
        line = f' stroke="{edge}" stroke-width="2"' if edge else ""
        self.out.append(f'<path d="M{x:.1f} {y:.1f}h{wide:.1f}v{high:.1f}h{-wide:.1f}Z" fill="{ink}"{line}/>')

    def frame(self, x, y, wide, high):
        self.out.append(f'<path d="M{x:.1f} {y:.1f}h{wide:.1f}v{high:.1f}h{-wide:.1f}Z" fill="none" stroke="{self.pale}" stroke-width="2" stroke-dasharray="7 7"/>')

    @staticmethod
    def box(file):
        if file.suffix.lower() in needs.PHOTOS:
            with Image.open(file) as shot:
                return [0.0, 0.0, float(shot.width), float(shot.height)]
        found = file.read_text(encoding="utf-8").split('viewBox="')[1].split('"')[0]
        return [float(v) for v in found.replace(",", " ").split()]

    def drawing(self, name, x, y, wide, tall, view=None, white=False):
        """A drawing of the brand, or a part of it. The file goes in whole, so nothing is drawn again. `white` prints it all in white."""
        file = rec.inside(self.brand, name)
        left, top, w, h = self.box(file)
        kind, held, view = "svg+xml", file.read_bytes(), view or (left, top, w, h)
        if file.suffix.lower() in needs.PHOTOS:
            with Image.open(file) as shot:
                room, kind = io.BytesIO(), "png"
                shot.convert("RGBA").save(room, "PNG")
                held = room.getvalue()
        elif white:
            held = re.sub(rb'fill="#[0-9a-fA-F]{3,6}"', b'fill="#ffffff"', held)
        body = base64.b64encode(held).decode()
        self.out.append(f'<svg x="{x:.2f}" y="{y:.2f}" width="{wide:.2f}" height="{tall:.2f}" viewBox="{" ".join(f"{v:.3f}" for v in view)}">'
                        f'<image x="{left}" y="{top}" width="{w}" height="{h}" href="data:image/{kind};base64,{body}"/></svg>')

    def part(self, name, crop, x, y, wide, tall):
        """`crop` is left, top and width in the units of the drawing."""
        left, top, w = crop
        self.drawing(name, x, y, wide, tall, (left, top, w, w * tall / wide))

    def held(self, name, x, y, wide, tall, white=False):
        """The whole drawing, as large as it fits, in the middle of the room."""
        _, _, w, h = self.box(rec.inside(self.brand, name))
        k = min(wide / w, tall / h)
        self.drawing(name, x + (wide - w * k) / 2, y + (tall - h * k) / 2, w * k, h * k, white=white)
        return w * k, h * k

    def forme(self, form, x, y, wide, tall):
        """The cutting form over a drawing that is held in the same room: cuts drawn through, folds and tear lines dashed."""
        read = dieline.read(rec.inside(self.brand, form["svg"]), form["style"], form["size_mm"])
        left, top, w, h = read.view_box
        k = min(wide / w, tall / h)
        rows = []
        for lines, ink, dash in ((read.creases, "#0077c8", f' stroke-dasharray="{7 / k:.3f} {5 / k:.3f}"'), (read.cuts, "#e6007e", "")):
            path = "".join("M" + "L".join(f"{p:.3f} {q:.3f}" for p, q in line.coords) for line in getattr(line_merge(lines), "geoms", [line_merge(lines)]) if not line.is_empty)
            rows.append(f'<path d="{path}" fill="none" stroke="{ink}" stroke-width="{2 / k:.3f}"{dash}/>')
        self.out.append(f'<svg x="{x + (wide - w * k) / 2:.2f}" y="{y + (tall - h * k) / 2:.2f}" width="{w * k:.2f}" height="{h * k:.2f}" viewBox="{left} {top} {w} {h}">{"".join(rows)}</svg>')
        return read

    def photo(self, file, x, y, wide, tall, crop=None):
        """`crop` is left, top and width as shares of the picture's width. Without it the whole picture is shown."""
        with Image.open(file) as shot:
            whole = shot.convert("RGB")
        if crop and not (crop[2] > 0 and crop[0] + crop[2] <= 1.001 and (crop[1] + crop[2] * tall / wide) * whole.width <= whole.height + 1):
            raise rec.RecordError(f"{file.name}: the crop {list(crop)} leaves the picture; a part of this shape is {tall / wide:.2f} times as high as it is wide, and the picture is {whole.height / whole.width:.2f} times")
        if not crop:
            whole = widened(whole, wide / tall)
        full = min(whole.width, whole.height * wide / tall)
        left, top, w = (share * whole.width for share in crop) if crop else ((whole.width - full) / 2, (whole.height - full * tall / wide) / 2, full)
        size = [round(v * min(1, 1.25 * w / wide)) for v in (wide, tall)] if w < wide else [round(wide), round(tall)]
        cut = whole.resize(size, Image.LANCZOS, box=(max(0, left), max(0, top), min(whole.width, left + w), min(whole.height, top + w * tall / wide)))
        room = io.BytesIO()
        cut.save(room, "JPEG", quality=90)
        self.out.append(f'<image x="{x:.1f}" y="{y:.1f}" width="{wide:.1f}" height="{tall:.1f}" preserveAspectRatio="none" '
                        f'href="data:image/jpeg;base64,{base64.b64encode(room.getvalue()).decode()}"/>')

    def whole(self, file, x, y, wide, tall):
        """A picture as large as it fits, all of it, in the middle of the room."""
        with Image.open(file) as shot:
            k = min(wide / shot.width, tall / shot.height)
            w, h = shot.width * k, shot.height * k
        self.photo(file, x + (wide - w) / 2, y + (tall - h) / 2, w, h, (0, 0, 1))

    def mark(self, x, y, wide, tall, shown=True):
        """The mark in the free space that belongs to it. `shown` draws the edge of that space."""
        name, share = self.data["mark"]["master"], self.data["mark"]["clear_space"]["share_of_height"]
        _, _, w, h = self.box(rec.inside(self.brand, name))
        free = share * h
        k = min(wide / (w + 2 * free), tall / (h + 2 * free))
        if shown:
            self.frame(x, y, (w + 2 * free) * k, (h + 2 * free) * k)
        self.drawing(name, x + free * k, y + free * k, w * k, h * k)
        return (w + 2 * free) * k, (h + 2 * free) * k

    def mix(self, role):
        one, (own, bare, _) = self.known[role], MIX[self.language]
        if "screen_only" in one:
            return {"vi": "Không in", "en": "Never printed"}[self.language]
        parts = " ".join(f"{a}{v:g}" for a, v in zip("CMYK", one["cmyk"]) if v)
        return own.format(parts) if "spot" in one else parts or bare

    def families(self, full=False):
        """The names of the letters. `full` keeps the weight and says what each is for."""
        if full:
            if len(self.data["type"]) == 1:
                return [(self.data["type"][0]["family"], {"vi": "mọi chữ", "en": "everything"}[self.language])]
            return [(face["family"], USES[self.language].get(face["role"], face["role"])) for face in self.data["type"]]
        names = dict.fromkeys(face["family"].replace(" Bold", "").replace(" Medium", "") for face in self.data["type"])
        return MIX[self.language][2].join(names)

    def svg(self):
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.wide} {self.high}" width="{self.wide}" height="{self.high}">'
                f'{"".join(self.out)}</svg>')
