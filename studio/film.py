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
                   `tile` is the width of one tile of a pattern, as a share of the shorter side; `tall` in a shot holds what differs in the tall film

A picture is a photo or an SVG drawing. It fills its room, so its edges are cut where the shapes differ. Take a photo without words: a launch picture has its own words
near the edge, and a film cuts through them.

Words and new pictures come in the way that `motion.enter` says, in the times of the record. The tool writes the list of its shots beside the film, so that `kit` knows
what people see in it, and sets the words of an AI picture on the shot. It says how fast people must read, and where words are weak. It does not judge either.
It does not write over a file that the record names for another purpose, over one that it did not make, or over one that somebody changed since.
"""
import argparse
import json
import re
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image

from design_os_brand import launch, motion, own_files, shots as making, svg, typeface
from film_shot import FilmError, Shot
from launch import behind
from page import rec

FPS = 30                                                        # frames in a second
TOP = {"size", "tall", "ground", "ink", "music", "music_from", "shots"}
KEYS = {"mark", "picture", "seconds", "words", "shows", "from", "to", "layout", "stand", "share", "big", "ink", "ground", "tile", "tall"}


def frame(shots, starts, n):
    """One frame of the film. A new shot opens over the last one from the side that the brand's move comes from. It stands still while it opens: a pattern that slides past
    is a row of flashes for the eye, and `motion` measures it so."""
    now = n / FPS
    k = max(i for i, start in enumerate(starts) if start <= now + 1e-6)
    shot, t = shots[k], now - starts[k]
    if not k or t >= shot.slow or (shots[k - 1].row.get("mark") and shot.row.get("mark")):
        return shot.at_time(t)
    (dx, dy), left = shot.enter["from"], 1 - motion.eased(shot.curve, t / shot.slow)
    out, new = shots[k - 1].at_time(shots[k - 1].seconds + t), shot.at_time(t)
    x, y = (round(shot.wide * left), 0) if abs(dx) > abs(dy) else (0, round(shot.high * left))
    seen = (x * (dx > 0), y * (dy > 0), shot.wide - x * (dx < 0), shot.high - y * (dy <= 0))
    if seen[0] < seen[2] and seen[1] < seen[3]:
        out.paste(new.crop(seen), seen[:2])
    return out


def write(shots, starts, seconds, music, note, out):
    with own_files.whole(out) as part:
        encode(shots, starts, seconds, music, note, part)


def encode(shots, starts, seconds, music, note, out):
    wide, high = shots[0].wide, shots[0].high
    sound = ["-i", str(music), "-af", f"afade=t=out:st={seconds - 1.5:.2f}:d=1.5", "-c:a", "aac", "-b:a", "192k", "-t", f"{seconds:.3f}"] if music else []
    run = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{wide}x{high}", "-r", str(FPS), "-i", "-", *sound,
                            "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", "-c:v", "libx264", "-crf", "24", "-preset", "slow", "-colorspace", "bt709",
                            "-color_primaries", "bt709", "-color_trc", "bt709", "-metadata", f"comment={note}", "-movflags", "+faststart", str(out)], stdin=subprocess.PIPE)
    whole = round(seconds * FPS)
    try:
        with ThreadPoolExecutor(6) as many:
            for first in range(0, whole, 24):
                for made in many.map(lambda n: frame(shots, starts, n), range(first, min(whole, first + 24))):
                    run.stdin.write(made.tobytes())
        run.stdin.close()
    except BrokenPipeError:
        pass                                                    # ffmpeg has stopped; its exit code is read below
    except BaseException:
        run.kill()
        raise
    if run.wait(timeout=600):
        raise FilmError("ffmpeg stopped; read its message above")


def stills(shots, out):
    tiles = [shot.at_time(shot.seconds * 0.75) for shot in shots]
    k = 480 / tiles[0].width if tiles[0].width > tiles[0].height else 270 / tiles[0].width
    wide, high = round(tiles[0].width * k), round(tiles[0].height * k)
    page = Image.new("RGB", (4 * (wide + 10) + 10, -(-len(tiles) // 4) * (high + 10) + 10), "white")
    for n, tile in enumerate(tiles):
        page.paste(tile.resize((wide, high), Image.LANCZOS), (10 + n % 4 * (wide + 10), 10 + n // 4 * (high + 10)))
    own_files.save_sheet(page, out)


def listing(path):
    """The list that a table writes: `seen.json` beside `film.json`, and `NAME-seen.json` beside any other table, so that two films in one folder never share one."""
    return path.with_name("seen.json" if path.stem == "film" else f"{path.stem}-seen.json")


def tell(name, shots, starts, worded=()):
    """What a person must look at: the reading speed, pictures that are too small, and words on a weak ground."""
    for shot, start in zip(shots, starts):
        count, where = sum(len(line.split()) for line in shot.row.get("words", [])), f"{name} {start:5.1f} s"
        if count:
            print(f"{where}: {count} words in {shot.seconds:g} s, {count / shot.seconds:.1f} a second")
        if shot.stretched > 1.15:
            print(f"{where}: {shot.row['picture']} is stretched {shot.stretched:.2f} times; make it larger")
        lost = 1 - (shot.ends[0][2] - shot.ends[0][0]) * (shot.ends[0][3] - shot.ends[0][1]) / (shot.photo.width * shot.photo.height) if "picture" in shot.row else 0
        if lost > 0.02 and shot.row["picture"] in worded:
            print(f"{where}: {shot.row['picture']} has words of its own, and the film cuts away {lost:.0%} of it; take the photo that it was made from")
        weak = [behind(shot.bare(shot.seconds * share), (x, y - size * 0.78, x + made.width, y + size * 0.22), size, shot.ink) for share in (0.3, 1) for made, x, y, size, _ in shot.words]
        if weak and min(weak) < 4.5:
            print(f"{where}: the weakest word has a contrast of {min(weak):.2f} on this picture")


def table(path, name):
    """The table of a film, or a sentence that says what to change in it."""
    try:
        plan = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(plan, dict):
            raise ValueError("it is not a table in braces")
    except ValueError as error:
        raise FilmError(f"{name} is not valid JSON; fix it: {error}") from None
    if not isinstance(plan.get("shots"), list) or not plan["shots"]:
        raise FilmError("`shots`: write a list with at least one shot")
    wrong = [f"shot {n}: {line}" for n, row in enumerate(plan["shots"], 1) for line in shot_faults(row)]
    wrong += [f"the table: {key} is not a key" for key in sorted(set(plan) - TOP)] + [f"the table: {key} is missing" for key in ("ground", "ink") if key not in plan]
    if wrong:
        raise FilmError("; ".join(wrong))
    return plan


def shot_faults(row):
    if not isinstance(row, dict):
        return ["write it in braces, with `mark`, or `picture` and `seconds`"]
    if set(row) - KEYS or not (row.get("mark") or {"picture", "seconds"} <= set(row)):
        return [", ".join(sorted(set(row) - KEYS)) or "needs `mark`, or `picture` and `seconds`"]
    if not isinstance(row.get("tall", {}), dict):
        return ["`tall`: write what differs in braces"]
    found = []
    for one in (row, {**row, **row.get("tall", {})}):
        if "seconds" in one and not motion.number(one["seconds"], more=True):
            found.append("`seconds`: write a number above 0")
        if "tile" in one and not (motion.number(one["tile"], more=True) and one["tile"] <= 1):
            found.append("`tile`: write a share above 0 and up to 1, such as 0.25")
        if not (isinstance(one.get("words", []), list) and all(isinstance(line, str) for line in one.get("words", []))):
            found.append("`words`: write a list of lines, such as [\"Tea\"]")
    return list(dict.fromkeys(found))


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
    say.brand = say.brand.resolve()
    data, path = rec.load(say.brand), rec.inside(say.brand, say.table)
    if "motion" not in data:
        raise FilmError("the record has no `motion`; decide how the brand moves first")
    plan = table(path, say.table)
    roles = {one["role"] for one in data.get("colours", [])}
    for row in (plan, *plan["shots"], *(row.get("tall", {}) for row in plan["shots"])):
        for key in ("ground", "ink"):
            if key in row and (not isinstance(row[key], str) or row[key] not in roles):
                raise FilmError(f"`{key}`: the record has no colour {row[key]}")
    if any(row.get("mark") for row in plan["shots"]) and "mark" not in data["motion"]:
        raise FilmError('a shot shows the mark, and the record names no table in motion.mark')
    if "music" in plan and not plan.get("music_from"):
        raise FilmError("write into `music_from` where the music comes from and what its licence allows")
    names = [one for one in ("wide", "tall") if ("size" if one == "wide" else "tall") in plan and say.only in (None, one)]
    if not names:
        raise FilmError(f"the table has no `{'tall' if say.only == 'tall' else 'size'}`, so there is no film to make; write [width, height]")
    for key in ("size", "tall"):
        if key in plan and motion.size_fault(plan[key]):
            raise FilmError(f"`{key}`: {motion.size_fault(plan[key])}")
    films = {name: path.with_suffix(".mp4") if name == "wide" else path.with_name(path.stem + "-tall.mp4") for name in names}
    listed = say.only != "tall" or "size" not in plan
    if say.stills:
        stops = [own_files.sheet_refused(say.brand, data, say.stills if name == "wide" else say.stills.with_stem(say.stills.stem + "-tall")) for name in names]
    else:
        stops = [own_files.refused(say.brand, data, "film.py", out) for out in [*films.values(), *([listing(path)] if listed else [])]]
    for why in stops:
        if why:
            raise FilmError(why)
    seen = {}
    for name in names:
        shots = [Shot(say.brand, plan, row, tuple(plan["size" if name == "wide" else "tall"])) for row in plan["shots"]]
        starts = [sum(shot.seconds for shot in shots[:n]) for n in range(len(shots))]
        seconds = starts[-1] + shots[-1].seconds
        tell(name, shots, starts, {one["file"] for one in launch.table(say.brand, data)["pictures"]} if "launch" in data else ())
        if say.stills:
            stills(shots, say.stills if name == "wide" else say.stills.with_stem(say.stills.stem + "-tall"))
            continue
        out = films[name]
        write(shots, starts, seconds, rec.inside(say.brand, plan["music"]) if "music" in plan else None, making.film(say.brand, path), out)
        own_files.remember(say.brand, "film.py", out)
        print(f"wrote {out}, {seconds:.1f} s")
        seen = seen or {f"{out.relative_to(say.brand)} {int(start) // 60}:{int(start) % 60:02} {' / '.join(shot.row.get('words', [])) or ('the mark' if shot.row.get('mark') else 'no words')}": shows(data, shot.row) for shot, start in zip(shots, starts)}
    if seen and listed:
        with own_files.whole(listing(path)) as part:
            part.write_text(json.dumps(seen, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        own_files.remember(say.brand, "film.py", listing(path))


if __name__ == "__main__":
    try:
        main()
    except (FilmError, launch.LaunchError, motion.MotionError, rec.RecordError, typeface.FontError, svg.SvgError, subprocess.SubprocessError, OSError, KeyError, TypeError, ValueError) as error:
        raise SystemExit(f"cannot run: {error}") from None
