"""One shot of a film at one size: the picture and its slow push, the words and how they come in, or the mark in motion.

`film.py` puts shots in a row and writes the film. The keys of a shot are described there.
"""
import io
import re
import subprocess
from functools import lru_cache

from PIL import Image

from design_os_brand import motion, typeface
import repeat
from launch import LEAD, READ, SMALL
from page import Page, hex_of, rec

EDGE, BIG = 0.07, 0.11                                          # the free edge and the large words, as shares of the shorter side
SPARE = 1.1                                                     # a drawing is drawn this much larger than its room, for the push
FALL = 0.3                                                      # how far a word may come from above or below, in its own size; further, and it crosses the line next to it


class FilmError(Exception):
    """The film cannot be made. The message says what to change."""


def raster(body, wide, high):
    try:
        done = subprocess.run(["rsvg-convert", "--unlimited"], input=f'<svg xmlns="http://www.w3.org/2000/svg" width="{wide}" height="{high}" viewBox="0 0 {wide} {high}">{body}</svg>'.encode(),
                              capture_output=True, check=True, timeout=60)
    except subprocess.CalledProcessError as error:
        raise FilmError(f"rsvg-convert cannot draw a shot: {error.stderr.decode('utf-8', 'replace').strip()}") from None
    except (OSError, subprocess.TimeoutExpired):
        raise FilmError("rsvg-convert did not run; install it, or make the pictures of the film smaller") from None
    return Image.open(io.BytesIO(done.stdout)).convert("RGBA")


class Shot:
    """One shot at one size: what it looks like at any moment."""

    def __init__(self, brand, plan, row, size):
        self.brand, self.row, (self.wide, self.high) = brand, {**row, **(row.get("tall", {}) if size[1] > size[0] else {})}, size
        self.page, said = Page(brand, *size), rec.load(brand)["motion"]
        self.enter, self.curve = said.get("enter", {"from": [0, 0.6]}), said["ease"]
        self.quick, self.slow = said["times"]["small_ms"] / 1000, said["times"]["large_ms"] / 1000
        self.label = next((one.get("label") for one in self.page.data.get("pictures", []) if one["file"] == self.row.get("picture")), None)
        colour = lambda key: hex_of(self.page.known[self.row.get(key) or plan[key]]["srgb"])  # noqa: E731
        self.ink, self.ground, self.stretched, self.words = colour("ink"), colour("ground"), 1, []
        if self.row.get("mark"):
            self.scene = motion.scene(brand, self.page.data)
            self.scene["plan"].update(size=size, wide=0.7 if size[1] > size[0] else self.scene["plan"]["wide"])
            self.scene["ground"] = self.ground
            self.seconds = self.row.get("seconds", self.scene["plan"]["seconds"] + self.scene["plan"]["hold"])
        else:
            self.seconds = self.row["seconds"]
            self._place()
        self._set()

    def _place(self):
        """Where the picture stands, and the two ends of its push."""
        beside, tall, share = self.row.get("layout", "over") == "beside", self.high > self.wide, self.row.get("share", 0.6)
        self.at = (0, 0, self.wide, round(self.high * share)) if beside and tall else (round(self.wide * (1 - share)), 0, self.wide, self.high) if beside else (0, 0, self.wide, self.high)
        self.photo = self._picture((self.at[2] - self.at[0]) * SPARE, (self.at[3] - self.at[1]) * SPARE)
        w, h, shape = *self.photo.size, (self.at[3] - self.at[1]) / (self.at[2] - self.at[0])
        most = min(1, h / w / shape)
        ends = [self.row.get("from") or [(1 - most) / 2, (h / w - most * shape) / 2, most]]
        left, top, across = ends[0]
        ends.append(self.row.get("to") or [left + across * 0.03, top + across * shape * 0.03, across * 0.94])
        self.ends = [(left * w, top * w, (left + across) * w, (top + across * shape) * w) for left, top, across in ends]
        for x0, y0, x1, y1 in self.ends:
            if min(x0, y0) < -1 or x1 > w + 1 or y1 > h + 1:
                raise FilmError(f"{self.row['picture']}: `from` or `to` runs over the edge of the picture; {most:.3f} is the most that fits across at this size")
        self.ends = [(max(0, x0), max(0, y0), min(w, x1), min(h, y1)) for x0, y0, x1, y1 in self.ends]
        self.stretched = (self.at[2] - self.at[0]) / min(x1 - x0 for x0, _, x1, _ in self.ends)

    def _picture(self, wide, tall):
        """The picture of this shot. A drawing is drawn at the size that the film needs, and a pattern fills the room with its tiles."""
        name = self.row["picture"]
        file = rec.inside(self.brand, name)
        repeat.refuse(self.page.data, self.row, name)
        if file.suffix.lower() != ".svg":
            return Image.open(file).convert("RGB")
        _, _, w, h = self.page.box(file)
        tiled = repeat.is_pattern(self.page.data, name)
        k = max(wide / w, tall / h)
        page = Page(self.brand, *((round(wide), round(tall)) if tiled else (round(w * k), round(h * k))))
        if tiled:
            repeat.lay(page, name, 0, 0, page.wide, page.high, self.row.get("tile", repeat.TILE) * min(self.wide, self.high) / min(page.wide, page.high))
        else:
            page.drawing(name, 0, 0, page.wide, page.high)
        out, over = Image.new("RGB", (page.wide, page.high), self.ground), raster("".join(page.out), page.wide, page.high)
        out.paste(over, (0, 0), over)
        return out

    def _room(self):
        edge, tall, share = EDGE * min(self.wide, self.high), self.high > self.wide, self.row.get("share", 0.6)
        x0, y0, x1, y1 = edge, edge * (2 if tall else 1), self.wide - edge, self.high - edge * (3 if tall else 1)
        if self.row.get("layout", "over") == "beside":
            return (x0, self.at[3] + edge, x1, y1) if tall else (x0, y0, self.at[0] - edge, y1)
        return (x0, y0, x1, y1) if tall else (self.wide * (1 - share), y0, x1, y1) if "right" in self.row.get("stand", "") else (x0, y0, self.wide * share, y1)

    def _set(self):
        """Every word with its place, the size of its line, and its turn to come in."""
        lines, big, page = [], self.row.get("big", BIG) * min(self.wide, self.high), self.page
        middle = bool(self.row.get("mark"))
        x0, y0, x1, y1 = (self.wide * 0.1, self.high * 0.7, self.wide * 0.9, self.high * 0.9) if middle else self._room()
        for n, text in enumerate(self.row.get("words", [])):
            font, size = (page.text, big * SMALL) if n or middle else (page.bold, big)
            for line in page.lines(text, size, x1 - x0, font):
                size = page.fitted(line, size, font, x1 - x0)
                lines.append((line, font, size, size * (READ if n else LEAD), n))
        y, order = (y1 - sum(line[3] for line in lines) if "bottom" in self.row.get("stand", "top-left") else y0), 0
        for text, font, size, step, n in lines:
            base = y + size * 0.86 + (step - size * LEAD) * bool(n)
            x = (self.wide - page.width(text, size, font)) / 2 if middle else x0
            for m, word in enumerate(text.split()):
                before = " ".join(text.split()[:m])
                left = x + (page.width(before + " ", size, font) if m else 0)
                self.words.append((typeface.outline(font, word, size), left, base, size, self.slow * 0.5 + order * self.quick * 0.5 + n * self.quick))
                order += 1
            y += step
        self.settled = max((late for *_, late in self.words), default=0) + self.slow

    def _lettered(self, t):
        body = []
        for made, x, y, size, late in self.words:
            share = 1.0 if t >= late + self.slow else motion.eased(self.curve, (t - late) / self.slow) if t > late else 0
            if share:
                left, (dx, dy) = 1 - share, self.enter["from"]
                dy = max(-FALL, min(FALL, dy))
                body.append(f'<path opacity="{min(1, share * 2.5):.3f}" d="{made.d}" fill="{self.ink}" transform="translate({x + dx * size * left:.2f} {y + dy * size * left:.2f}) '
                            f'rotate({self.enter.get("turn", 0) * left:.2f} {made.width / 2:.1f} {-size * 0.35:.1f})"/>')
        if self.label:
            self.page.out = []
            self.page.say(EDGE * self.high * 0.4, self.high * 0.975, self.label, 0.024 * min(self.wide, self.high), None, self.ink)
            body += self.page.out
        return raster("".join(body), self.wide, self.high)

    @lru_cache(1)
    def _done(self):
        return self._lettered(self.settled)

    def bare(self, t):
        if self.row.get("mark"):
            end = self.scene["plan"]["seconds"]
            return self._mark_at(min(t, end)) if t < end else self._last()
        a, b = self.ends
        way = min(1, t / self.seconds)
        view = tuple(p + (q - p) * way for p, q in zip(a, b))
        shot = self.photo.resize((self.at[2] - self.at[0], self.at[3] - self.at[1]), Image.BICUBIC, box=view)
        if self.at == (0, 0, self.wide, self.high):
            return shot
        out = Image.new("RGB", (self.wide, self.high), self.ground)
        out.paste(shot, self.at[:2])
        return out

    def _mark_at(self, t):
        return raster(re.sub(r"^<svg[^>]*>|</svg>$", "", motion.picture(self.scene, t)), self.wide, self.high).convert("RGB")

    @lru_cache(1)
    def _last(self):
        return self._mark_at(self.scene["plan"]["seconds"])

    def at_time(self, t):
        out = self.bare(t).copy()
        if self.words or self.label:
            over = self._done() if t >= self.settled else self._lettered(t)
            out.paste(over, (0, 0), over)
        return out
