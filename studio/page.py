"""One page that shows a brand: words as outlines of its own fonts, its drawings, its pictures. The brand page and the book are made of it."""
import base64
import io
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]

from design_os_brand import record as rec, typeface  # noqa: E402

LETTERS = {"vi": ("ĂÂĐÊÔƠƯ ăâđêôơư 0123456789", "Ngạ nguyễn khuỷu trở về ngõ nhỏ"),
           "en": ("ABCDEFGHJKM abcdefghjkm 0123456789", "Quick wizards jump over the lazy fox")}
MIX = {"vi": ("Mực pha riêng", "Giấy để trắng", " và "), "en": ("Its own mixed ink", "Bare paper", " and ")}


def hex_of(srgb):
    return "#" + "".join(f"{round(v * 255):02x}" for v in srgb)


def on_white(ink, share):
    return "#" + "".join(f"{round(int(ink[i:i + 2], 16) * share + 255 * (1 - share)):02x}" for i in (1, 3, 5))


def widened(shot, shape):
    """A picture much narrower than the room, with its empty table carried on to the left and right, so that nothing is cut off.
    One that is nearly as wide stays as it is: a shadow at its edge would smear, and it loses only a strip at the top and the bottom."""
    more = round((shot.height * shape - shot.width) / 2)
    if shot.width > 0.93 * shot.height * shape:
        return shot
    out = Image.new("RGB", (shot.width + 2 * more, shot.height))
    for edge, at in ((0, 0), (shot.width - 12, more + shot.width)):
        strip = shot.crop((edge, 0, edge + 12, shot.height)).resize((1, max(2, shot.height // 40)), Image.BOX)
        out.paste(strip.resize((more, shot.height), Image.BICUBIC), (at, 0))
    out.paste(shot, (more, 0))
    return out


class Page:
    def __init__(self, brand, wide, high, ground="#ffffff"):
        self.brand, self.data, self.wide, self.high = brand, rec.load(brand), wide, high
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
        out = self._broken(words, size, room, font)
        while len(out) > 1:
            closer = self._broken(words, size, room := room * 0.97, font)
            if len(closer) > len(out) or max(self.width(line, size, font or self.text) for line in closer) > room:
                break
            out = closer
        return out

    def _broken(self, words, size, room, font):
        out = [""]
        for word in words.split():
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
        found = file.read_text(encoding="utf-8").split('viewBox="')[1].split('"')[0]
        return [float(v) for v in found.replace(",", " ").split()]

    def drawing(self, name, x, y, wide, tall, view=None):
        """A drawing of the brand, or a part of it. The file goes in whole, so nothing is drawn again."""
        file = rec.inside(self.brand, name)
        left, top, w, h = self.box(file)
        body, view = base64.b64encode(file.read_bytes()).decode(), view or (left, top, w, h)
        self.out.append(f'<svg x="{x:.2f}" y="{y:.2f}" width="{wide:.2f}" height="{tall:.2f}" viewBox="{" ".join(f"{v:.3f}" for v in view)}">'
                        f'<image x="{left}" y="{top}" width="{w}" height="{h}" href="data:image/svg+xml;base64,{body}"/></svg>')

    def part(self, name, crop, x, y, wide, tall):
        """`crop` is left, top and width in the units of the drawing."""
        left, top, w = crop
        self.drawing(name, x, y, wide, tall, (left, top, w, w * tall / wide))

    def held(self, name, x, y, wide, tall):
        """The whole drawing, as large as it fits, in the middle of the room."""
        _, _, w, h = self.box(rec.inside(self.brand, name))
        k = min(wide / w, tall / h)
        self.drawing(name, x + (wide - w * k) / 2, y + (tall - h * k) / 2, w * k, h * k)
        return w * k, h * k

    def photo(self, file, x, y, wide, tall, crop=None):
        """`crop` is left, top and width as shares of the picture's width. Without it the whole picture is shown."""
        with Image.open(file) as shot:
            whole = shot.convert("RGB")
        if not crop:
            whole = widened(whole, wide / tall)
        full = min(whole.width, whole.height * wide / tall)
        left, top, w = (share * whole.width for share in crop) if crop else ((whole.width - full) / 2, (whole.height - full * tall / wide) / 2, full)
        size = [round(v * min(1, 1.25 * w / wide)) for v in (wide, tall)] if w < wide else [round(wide), round(tall)]
        cut = whole.resize(size, Image.LANCZOS, box=(left, top, left + w, min(whole.height, top + w * tall / wide)))
        room = io.BytesIO()
        cut.save(room, "JPEG", quality=90)
        self.out.append(f'<image x="{x:.1f}" y="{y:.1f}" width="{wide:.1f}" height="{tall:.1f}" preserveAspectRatio="none" '
                        f'href="data:image/jpeg;base64,{base64.b64encode(room.getvalue()).decode()}"/>')

    def mark(self, x, y, wide, tall):
        """The mark in the free space that belongs to it."""
        name, share = self.data["mark"]["master"], self.data["mark"]["clear_space"]["share_of_height"]
        _, _, w, h = self.box(rec.inside(self.brand, name))
        free = share * h
        k = min(wide / (w + 2 * free), tall / (h + 2 * free))
        self.frame(x, y, (w + 2 * free) * k, (h + 2 * free) * k)
        self.drawing(name, x + free * k, y + free * k, w * k, h * k)
        return (w + 2 * free) * k, (h + 2 * free) * k

    def mix(self, role):
        one, (own, bare, _) = self.known[role], MIX[self.language]
        return own if "spot" in one else bare if not any(one["cmyk"]) else " ".join(f"{a}{v:g}" for a, v in zip("CMYK", one["cmyk"]) if v)

    def families(self):
        names = dict.fromkeys(face["family"].replace(" Bold", "").replace(" Medium", "") for face in self.data["type"])
        return MIX[self.language][2].join(names)

    def svg(self):
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.wide} {self.high}" width="{self.wide}" height="{self.high}">'
                f'{"".join(self.out)}</svg>')
