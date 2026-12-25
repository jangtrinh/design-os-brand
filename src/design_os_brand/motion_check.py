"""Whether the motion of a brand is safe and true: no film flashes, a page has a still version, and the moving mark ends on the approved one.

A film is one that the record names, the tall one beside it, the mark in motion, or anything that a page plays.

What needs eyes is told and not judged: whether the move is recognised, and whether the page still says everything with motion switched off.
"""
import base64
import io
import json
import posixpath
import re
import subprocess
from html.parser import HTMLParser
from shutil import which
from urllib.parse import unquote

import numpy as np
from PIL import Image

from design_os_brand import flashes, limits, motion, named, record as rec, shots

MOVES = re.compile(r"@keyframes|\banimation(-name)?\s*:|\btransition(-property)?\s*:|\.animate\(|requestAnimationFrame|<animate|<video[^>]*\bautoplay|scroll-behavior\s*:\s*smooth", re.I)
STILL = re.compile(r"prefers-reduced-motion", re.I)
BESIDE = re.compile(r"""<(?:link\b[^>]*\bhref|script\b[^>]*\bsrc)\s*=\s*["']([^"']+\.(?:css|js|mjs))[^"']*["']""", re.I)
VIDEO = (".mp4", ".m4v", ".mov", ".webm", ".mkv", ".ogv")
REMARK = re.compile(r"<!--.*?-->", re.S)
TEXT = r""""(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*'"""                    # a string, which may hold what looks like the start of a remark
CSS_REMARK = re.compile(rf"({TEXT})|/\*.*?\*/", re.S)
JS_REMARK = re.compile(rf"({TEXT}|`(?:\\.|[^`\\])*`)|/\*.*?\*/|//[^\n]*", re.S)
CSS_URL = re.compile(r"""url\(\s*["']?([^"')]+)""", re.I)
CODED = 14                                                      # how far, of 255, a square of a film may lie from the drawing: what the coding of a film changes


def pages(data):
    return [one for one in data.get("places", {}).get("seen_in", []) if one["kind"] == "page"]


def _tall(file):
    """The tall film that `studio/film.py` writes beside a wide one."""
    stem, end = posixpath.splitext(file)
    return f"{stem}-tall{end}"


def _made(folder, data):
    """The films that the record names, the tall one beside each, and the mark in motion when it has been made."""
    said = data["motion"]
    found = [(one["id"], one["file"]) for one in said.get("films", [])]
    found += [(f"{name}-tall", _tall(file)) for name, file in found if rec.inside(folder, _tall(file)).is_file()]
    beside = re.sub(r"\.json$", ".mp4", said.get("mark", ""))
    found += [("mark", beside)] if beside and rec.inside(folder, beside).is_file() else []
    return list({file: (name, file) for name, file in reversed(found)}.values())[::-1]


class _Page(HTMLParser):
    """What a page plays, the style and script that it holds, and the ones that it links."""

    def __init__(self):
        super().__init__()
        self.played, self.code, self.linked = [], [], []           # played: (address, inside a video, it loops)
        self.video, self.inside = None, ""

    def handle_starttag(self, tag, attrs):
        held = dict(attrs)
        if tag == "video":
            self.video = "loop" in held
        if tag in ("video", "source", "img"):
            sizes = [part.split()[0] for part in (held.get("srcset") or "").split(",") if part.strip()]
            self.played += [(one, tag != "img" and self.video is not None, bool(self.video)) for one in [held.get("src"), *sizes] if one]
        if held.get("media"):
            self.code.append(CSS_REMARK.sub(lambda m: m[1] or " ", held["media"]))
        self.linked += [re.split(r"[?#]", one)[0] for one in [held.get("href") if tag == "link" else held.get("src") if tag == "script" else None] if one]
        self.inside = tag if tag in ("style", "script") else ""

    def handle_endtag(self, tag):
        self.video, self.inside = None if tag == "video" else self.video, ""

    def handle_data(self, data):
        if self.inside:
            self.code.append((CSS_REMARK if self.inside == "style" else JS_REMARK).sub(lambda m: m[1] or " ", data))


def _read(folder, one):
    """A page: its parts, its text with every linked file, the linked style and script that are real, and what could not be read."""
    path = rec.inside(folder, one["file"])
    text, unread = path.read_text(encoding="utf-8"), []
    page, code = _Page(), []
    page.feed(text)
    whole = text
    for name in BESIDE.findall(text):
        try:
            beside = rec.inside(folder, str((path.parent / name).resolve().relative_to(rec.inside(folder, ".").resolve()))).read_text(encoding="utf-8")
        except (OSError, ValueError, rec.RecordError):
            unread.append(name)
            continue
        whole += beside
        if name in page.linked:
            code.append((CSS_REMARK if name.lower().endswith(".css") else JS_REMARK).sub(lambda m: m[1] or " ", beside))
    return page, text, whole, page.code + code, unread


def _still_inside(address):
    """A still picture written into the page itself, such as the one dot that holds a place."""
    head, _, body = address.strip().partition(",")
    if not (head.lower().startswith("data:image/") and head.lower().endswith(";base64")):
        return False
    try:
        with Image.open(io.BytesIO(base64.b64decode(body))) as picture:
            return not getattr(picture, "is_animated", False)
    except (OSError, ValueError):
        return False


def _plays(folder, one):
    """({file of the brand that the page plays: whether it loops}, what it plays that is not in the brand folder)."""
    page, text, whole, _, _ = _read(folder, one)
    loaded, _ = named.read(folder, one["file"], REMARK.sub("", text))
    found = {name: False for name in loaded if name.lower().endswith(VIDEO) or name.lower().endswith(flashes.PICTURES) and flashes.moves(rec.inside(folder, name))}
    away = []
    # a file that a style names is found by `named`, from the folder of the style; only what is not a file is left to find here
    styled = [address for address in CSS_URL.findall(REMARK.sub("", whole)) if named.WEB.match(address.strip())]
    addresses = [*page.played, *((address, False, False) for address in styled)]
    addresses = [one for one in addresses if not _still_inside(one[0])]
    for address, video, loops in addresses:
        bare = re.split(r"[?#]", address.strip())[0]
        film = video or bare.lower().endswith(VIDEO) or address.strip().lower().startswith(("data:image/gif", "data:video"))
        if not (film or bare.lower().endswith((".gif", ".apng")) or named.WEB.match(address.strip()) and bare.lower().endswith(".webp")):
            continue
        near = posixpath.normpath(posixpath.join("" if bare.startswith("/") else posixpath.dirname(one["file"]), unquote(bare).lstrip("/")))
        here = None if named.WEB.match(address.strip()) else next((name for name in named.there(folder) if name == near), None)
        if here is None:
            away.append(address.strip()[:120])
        elif loops:
            found[here] = True
        elif video:
            found.setdefault(here, False)
    return found, list(dict.fromkeys(away))


def films(folder, data):
    """Every film of the record as (name, file): those that were made, and those that a page plays."""
    found = _made(folder, data)
    for one in pages(data):
        try:
            found += [(file, file) for file in _plays(folder, one)[0] if file not in [held for _, held in found]]
        except (OSError, UnicodeDecodeError):                    # `check` names a page that cannot be read
            continue
    return found


def _old(folder, file):
    """Whether a film was made from its table as it is now. A film without a table beside it was made elsewhere, so nobody can tell."""
    path = rec.inside(folder, file)
    table = path.with_name(re.sub(r"(-tall)?$", "", path.stem) + ".json")
    if not table.is_file():
        return False
    held = json.loads(table.read_text(encoding="utf-8"))
    if not isinstance(held, dict):
        raise ValueError("it is not a table")
    if "shots" not in held:
        return False
    note = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(path), "-f", "ffmetadata", "-"], capture_output=True, timeout=60).stdout.decode("utf-8", "replace")
    try:
        return f"comment={shots.film(folder, table)}" not in note
    except (OSError, KeyError, ValueError, TypeError, AttributeError):  # something it was made from is gone, or the table is broken
        return True


def _page(folder, one):
    """Whether a page moves, whether it has a still version, and what could not be read."""
    _, _, whole, code, unread = _read(folder, one)
    return bool(MOVES.search(whole)), any(map(STILL.search, code)), unread


def _last(path):
    """The last frame of a film, as numbers."""
    shot = subprocess.run(["ffmpeg", "-loglevel", "error", "-sseof", "-0.5", "-i", str(path), "-update", "1", "-f", "image2pipe", "-c:v", "png", "-"], capture_output=True, timeout=60).stdout
    if not shot:
        raise flashes.FilmError(f"{path} has no last picture")
    return Image.open(io.BytesIO(shot[shot.rindex(b"\x89PNG"):])).convert("RGB")


def _mark(folder, data):
    """What is wrong with the two files of the moving mark, and what could not be judged."""
    scene, said = motion.scene(folder, data), data["motion"]["mark"]
    beside = {end: rec.inside(folder, re.sub(r"\.json$", end, said)) for end in (".svg", ".mp4")}
    for path in beside.values():
        why = motion.refused(folder, data, path, lambda there: True)    # a film made elsewhere is judged below for what it shows
        if why:
            return [{"kind": "in-the-way", "where": said, "advice": why}], []
    missing = [path.name for path in beside.values() if not path.is_file()]
    if missing:
        return [{"kind": "not-made", "where": said, "advice": f"{' and '.join(missing)} not there; run `python studio/motion.py BRAND`"}], []
    if beside[".svg"].read_text(encoding="utf-8", errors="replace") != motion.animated(scene):
        return [{"kind": "old-file", "where": beside[".svg"].name, "advice": "the mark, the table or the times changed since it was made; run `python studio/motion.py BRAND`"}], []
    if not (which("rsvg-convert") and flashes.ready()):
        short = [] if which("rsvg-convert") else [{"kind": "not-verified", "where": beside[".mp4"].name, "advice": "install rsvg-convert, then run `motion` again"}]
        return short, [f"{beside['.mp4'].name}: whether it ends on the approved mark; it needs rsvg-convert and ffmpeg"]
    run = subprocess.run(["rsvg-convert"], input=motion.picture(scene, scene["plan"]["seconds"] + 1).encode(), capture_output=True, timeout=60)
    if run.returncode:
        raise motion.MotionError(f"rsvg-convert cannot draw the mark: {run.stderr.decode('utf-8', 'replace').strip()}")
    drawn = run.stdout
    want, have = Image.open(io.BytesIO(drawn)).convert("RGB"), _last(beside[".mp4"])
    small = (max(1, want.width // 8), max(1, want.height // 8))
    far = np.abs(np.asarray(want.resize(small, Image.BOX), int) - np.asarray(have.resize(small, Image.BOX), int)).max() if have.size == want.size else 255
    advice = "its last picture is not the approved mark; run `python studio/motion.py BRAND`, after you move away a film that you made yourself"
    return ([{"kind": "ends-on-another-mark", "where": beside[".mp4"].name, "advice": advice}] if far > CODED else []), []


def check(folder):
    """{"ok", "films": {id: numbers}, "told", "findings"}"""
    data = rec.load(folder)
    said, found, told, measured = data["motion"], [], [], {}
    if said["times"]["small_ms"] >= said["times"]["large_ms"]:
        found.append({"kind": "times", "where": "motion.times", "advice": "a large change takes longer than a small one; the record says the opposite"})
    most = limits.pick("flash-area", "screen")["value"] / 100
    loops, made = {}, [file for _, file in _made(folder, data)]
    for one in pages(data):
        try:
            plays, away = _plays(folder, one)
        except (OSError, UnicodeDecodeError):
            continue                                            # the loop over the pages below names it
        loops.update({file: loop or loops.get(file, False) for file, loop in plays.items()})
        for address in away:
            told.append(f"not verified: {one['file']} plays {address}, which is not a file of the brand folder, so nobody has seen whether it flashes")
            found.append({"kind": "not-measured", "where": one["file"], "advice": f"put {address} in the brand folder and let the page play it from there, or take it off the page"})
    for name, file in films(folder, data):
        if not rec.inside(folder, file).is_file():
            found.append({"kind": "not-made", "where": file, "advice": "the film is not there; run `python studio/film.py BRAND`, or put it in place when it is made elsewhere"})
            continue
        if not flashes.ready():
            told.append(f"not verified: {file}, whether it flashes; that needs ffmpeg")
            found.append({"kind": "not-measured", "where": file, "advice": "nobody has seen whether it flashes; install ffmpeg, which brings ffprobe, and run `motion` again"})
            continue
        try:
            measured[name] = one = flashes.measure(rec.inside(folder, file), loops.get(file, False))
        except flashes.FilmError as error:
            found.append({"kind": "unreadable-film", "where": file, "advice": str(error)})
            continue
        try:
            if file in made and _old(folder, file):
                found.append({"kind": "old-film", "where": file, "advice": "its table, a picture, the mark or a colour changed since it was made; run `python studio/film.py BRAND`"})
        except (OSError, ValueError) as error:
            found.append({"kind": "table", "where": file, "advice": f"the table beside this film cannot be read; fix it, then run `python studio/film.py BRAND`: {error}"})
        found += [{"kind": "flashes", "where": f"{file} at {one[kind]['at']:g} s", "advice": f"more than three {'red ' * (kind == 'red')}flashes in a second over {one[kind]['share']:.0%} "
                   f"of the field of view, and {most:.0%} is the most; slow the change down or make it smaller"} for kind in ("light", "red") if one[kind]["share"] > most]
    if "mark" in said:
        try:
            wrong, open_ = _mark(folder, data)
            found, told = found + wrong, told + [f"not verified: {line}" for line in open_]
        except motion.MotionError as error:
            found.append({"kind": "table", "where": said["mark"], "advice": str(error)})
        except flashes.FilmError as error:                      # the loop above names a film that cannot be read; this one it read
            name = re.sub(r"\.json$", ".mp4", said["mark"])
            if not any(one["where"] == name for one in found):
                told.append(f"not verified: {name}, whether it ends on the approved mark")
                found.append({"kind": "not-verified", "where": name, "advice": f"run `python studio/motion.py BRAND` again, after you move away a film that you made yourself: {error}"})
    for one in pages(data):
        try:
            moves, still, unread = _page(folder, one)
        except (OSError, UnicodeDecodeError) as error:
            found.append({"kind": "unreadable-page", "where": one["file"], "advice": f"put the page there, saved as UTF-8, or take it out of `places`: {error}"})
            continue
        told += [f"not verified: {one['file']}, {name} is not in the brand folder, so its motion was not read" for name in unread]
        if moves and not still:
            found.append({"kind": "no-still-version", "where": one["file"], "advice": "it moves and never asks `prefers-reduced-motion`; add a version that stands still"})
        elif moves:
            told.append(f"{one['file']}: look at it with motion switched off; every word and picture must still be there")
    return {"ok": not found, "films": measured, "told": told, "findings": found}
