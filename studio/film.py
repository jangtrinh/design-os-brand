#!/usr/bin/env python3
"""A short film of a brand from one table: its pictures, its words, its own way to move. Wide and tall from the same table, without a voice.

    python studio/film.py BRAND [film/film.json] [--stills OUT.png] [--only wide|tall]

The table lies beside its films. `--stills` writes no film; it puts the middle of each shot on one sheet, to look at first.

    size, tall     [1920, 1080] and [1080, 1920]; `tall` may be left out. `ground` and `ink` are colour roles for every shot that names none
    music          a sound file in the brand folder; it ends with the film. Write where it comes from and what its licence allows into `music_from`
    shots          {"mark": true}: the mark in motion, from the table in `motion.mark`; or
                   {"picture": FILE, "seconds": 4, "words": [LARGE, small ...], "shows": [PART ...]}
                   `from` and `to` are the two ends of a slow push: left, top and width as shares of the picture's width
                   `layout`: over, words stand on the picture; beside, on the ground next to it. `stand`: top-left, bottom-left, top-right or bottom-right
                   `share` is how much the words may take over, or the picture beside; `big` is the size of the large words as a share of the shorter side
                   `tall` in a shot holds what differs in the tall film

Words and new pictures come in the way that `motion.enter` says, in the times of the record. The tool writes the list of its shots beside the film, so that `kit` knows
what people see in it, and sets the words of an AI picture on the shot. It says how fast people must read, and where words are weak. It does not judge either.
"""
import argparse
import io
import json
import re
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from pathlib import Path

from PIL import Image

from launch import LEAD, READ, SMALL, behind
from page import Page, hex_of, rec

from design_os_brand import motion, typeface

FPS, EDGE, BIG = 30, 0.07, 0.11                                 # frames in a second; the free edge and the large words as shares of the shorter side
KEYS = {"mark", "picture", "seconds", "words", "shows", "from", "to", "layout", "stand", "share", "big", "ink", "ground", "tall"}


class FilmError(Exception):
    """The film cannot be made. The message says what to change."""


def raster(body, wide, high):
    done = subprocess.run(["rsvg-convert", "--unlimited"], input=f'<svg xmlns="http://www.w3.org/2000/svg" width="{wide}" height="{high}" viewBox="0 0 {wide} {high}">{body}</svg>'.encode(),
                          capture_output=True, check=True, timeout=60)
    return Image.open(io.BytesIO(done.stdout)).convert("RGBA")


class Shot:
    """One shot at one size: what it looks like at any moment."""

    def __init__(self, brand, plan, row, size):
        self.brand, self.row, (self.wide, self.high) = brand, {**row, **(row.get("tall", {}) if size[1] > size[0] else {})}, size
        self.page, said = Page(brand, *size), rec.load(brand)["motion"]
        self.enter, self.curve = said.get("enter", {"from": [0, 0.6]}), said["ease"]
        self.quick, self.slow = said["times"]["small_ms"] / 1000, said["times"]["large_ms"] / 1000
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
        self.photo = Image.open(rec.inside(self.brand, self.row["picture"])).convert("RGB")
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
                body.append(f'<path opacity="{min(1, share * 2.5):.3f}" d="{made.d}" fill="{self.ink}" transform="translate({x + dx * size * left:.2f} {y + dy * size * left:.2f}) '
                            f'rotate({self.enter.get("turn", 0) * left:.2f} {made.width / 2:.1f} {-size * 0.35:.1f})"/>')
        for one in self.page.data.get("pictures", []):
            if one["file"] == self.row.get("picture") and "label" in one:
                self.page.out = []
                self.page.say(EDGE * self.high * 0.4, self.high * 0.975, one["label"], 0.024 * min(self.wide, self.high), None, self.ink)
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
        if self.words:
            over = self._done() if t >= self.settled else self._lettered(t)
            out.paste(over, (0, 0), over)
        return out


def frame(shots, starts, n):
    """One frame of the film. A new shot comes in over the last one, from the side that the brand's move comes from."""
    now = n / FPS
    k = max(i for i, start in enumerate(starts) if start <= now + 1e-6)
    shot, t = shots[k], now - starts[k]
    if not k or t >= shot.slow or (shots[k - 1].row.get("mark") and shot.row.get("mark")):
        return shot.at_time(t)
    (dx, dy), left = shot.enter["from"], 1 - motion.eased(shot.curve, t / shot.slow)
    out, new = shots[k - 1].at_time(shots[k - 1].seconds + t), shot.at_time(t)
    out.paste(new, (round((dx > 0) - (dx < 0)) * round(shot.wide * left), 0) if abs(dx) > abs(dy) else (0, ((dy > 0) - (dy < 0)) * round(shot.high * left)))
    return out


def write(shots, starts, seconds, music, out):
    wide, high = shots[0].wide, shots[0].high
    sound = ["-i", str(music), "-af", f"afade=t=out:st={seconds - 1.5:.2f}:d=1.5", "-c:a", "aac", "-b:a", "192k", "-t", f"{seconds:.3f}"] if music else []
    run = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{wide}x{high}", "-r", str(FPS), "-i", "-", *sound,
                            "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", "-c:v", "libx264", "-crf", "18", "-preset", "medium", "-colorspace", "bt709",
                            "-color_primaries", "bt709", "-color_trc", "bt709", "-movflags", "+faststart", str(out)], stdin=subprocess.PIPE)
    whole = round(seconds * FPS)
    with ThreadPoolExecutor(6) as many:
        for first in range(0, whole, 24):
            for made in many.map(lambda n: frame(shots, starts, n), range(first, min(whole, first + 24))):
                run.stdin.write(made.tobytes())
    run.stdin.close()
    if run.wait(timeout=600):
        raise FilmError("ffmpeg stopped; read its message above")


def stills(shots, out):
    tiles = [shot.at_time(shot.seconds * 0.75) for shot in shots]
    k = 480 / tiles[0].width if tiles[0].width > tiles[0].height else 270 / tiles[0].width
    wide, high = round(tiles[0].width * k), round(tiles[0].height * k)
    page = Image.new("RGB", (4 * (wide + 10) + 10, -(-len(tiles) // 4) * (high + 10) + 10), "white")
    for n, tile in enumerate(tiles):
        page.paste(tile.resize((wide, high), Image.LANCZOS), (10 + n % 4 * (wide + 10), 10 + n // 4 * (high + 10)))
    page.save(out)


def tell(name, shots, starts):
    """What a person must look at: the reading speed, pictures that are too small, and words on a weak ground."""
    for shot, start in zip(shots, starts):
        count, where = sum(len(line.split()) for line in shot.row.get("words", [])), f"{name} {start:5.1f} s"
        if count:
            print(f"{where}: {count} words in {shot.seconds:g} s, {count / shot.seconds:.1f} a second")
        if shot.stretched > 1.15:
            print(f"{where}: {shot.row['picture']} is stretched {shot.stretched:.2f} times; make it larger")
        weak = [behind(shot.bare(shot.seconds * share), (x, y - size * 0.78, x + made.width, y + size * 0.22), size, shot.ink) for share in (0.3, 1) for made, x, y, size, _ in shot.words]
        if weak and min(weak) < 4.5:
            print(f"{where}: the weakest word has a contrast of {min(weak):.2f} on this picture")


def shows(data, row):
    named = [f"pictures/{one['id']}" for one in data.get("pictures", []) if one["file"] == row.get("picture")]
    return list(dict.fromkeys([*(["mark/master", "motion"] if row.get("mark") else []), *named, *row.get("shows", [])]))


def main():
    ask = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ask.add_argument("brand", type=Path)
    ask.add_argument("table", nargs="?", default="film/film.json")
    ask.add_argument("--stills", type=Path)
    ask.add_argument("--only", choices=("wide", "tall"))
    say = ask.parse_args()
    data, path = rec.load(say.brand), rec.inside(say.brand, say.table)
    if "motion" not in data:
        raise FilmError("the record has no `motion`; decide how the brand moves first")
    plan = json.loads(path.read_text(encoding="utf-8"))
    wrong = [f"shot {n + 1}: {', '.join(sorted(set(row) - KEYS)) or 'needs `mark`, or `picture` and `seconds`'}" for n, row in enumerate(plan["shots"])
             if set(row) - KEYS or not (row.get("mark") or {"picture", "seconds"} <= set(row))]
    if wrong:
        raise FilmError("; ".join(wrong))
    seen = {}
    for name in [one for one in ("wide", "tall") if ("size" if one == "wide" else "tall") in plan and say.only in (None, one)]:
        shots = [Shot(say.brand, plan, row, tuple(plan["size" if name == "wide" else "tall"])) for row in plan["shots"]]
        starts = [sum(shot.seconds for shot in shots[:n]) for n in range(len(shots))]
        seconds = starts[-1] + shots[-1].seconds
        tell(name, shots, starts)
        if say.stills:
            stills(shots, say.stills if name == "wide" else say.stills.with_stem(say.stills.stem + "-tall"))
            continue
        out = path.with_suffix(".mp4") if name == "wide" else path.with_name(path.stem + "-tall.mp4")
        write(shots, starts, seconds, rec.inside(say.brand, plan["music"]) if "music" in plan else None, out)
        print(f"wrote {out}, {seconds:.1f} s")
        seen = {f"{int(start) // 60}:{int(start) % 60:02} {' / '.join(shot.row.get('words', [])) or 'the mark'}": shows(data, shot.row) for shot, start in zip(shots, starts)}
    if seen:
        path.with_name("seen.json").write_text(json.dumps(seen, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    try:
        main()
    except (FilmError, motion.MotionError, rec.RecordError, typeface.FontError, OSError, KeyError, ValueError) as error:
        raise SystemExit(f"cannot run: {error}") from None
