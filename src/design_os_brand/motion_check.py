"""Whether the motion of a brand is safe and true: no film flashes, a page has a still version, and the moving mark ends on the approved one.

What needs eyes is told and not judged: whether the move is recognised, and whether the page still says everything with motion switched off.
"""
import io
import re
import subprocess
from shutil import which

import numpy as np
from PIL import Image

from design_os_brand import flashes, limits, motion, record as rec

MOVES = re.compile(r"@keyframes|\banimation(-name)?\s*:|\btransition(-property)?\s*:|\.animate\(|requestAnimationFrame|<animate|<video[^>]*\bautoplay|scroll-behavior\s*:\s*smooth", re.I)
STILL = re.compile(r"prefers-reduced-motion", re.I)
BESIDE = re.compile(r"""<(?:link\b[^>]*\bhref|script\b[^>]*\bsrc)\s*=\s*["']([^"']+\.(?:css|js|mjs))[^"']*["']""", re.I)
CODED = 14                                                      # how far, of 255, a square of a film may lie from the drawing: what the coding of a film changes


def pages(data):
    return [one for one in data.get("places", {}).get("seen_in", []) if one["kind"] == "page"]


def films(folder, data):
    """Every film of the record: the ones that it names, and the mark in motion when it has been made."""
    said = data["motion"]
    named = [(one["id"], one["file"]) for one in said.get("films", [])]
    beside = re.sub(r"\.json$", ".mp4", said.get("mark", ""))
    return named + ([("mark", beside)] if beside and rec.inside(folder, beside).is_file() else [])


def _page(folder, one):
    """Whether a page moves, whether it has a still version, and what could not be read."""
    path = rec.inside(folder, one["file"])
    text, unread = path.read_text(encoding="utf-8"), []
    for name in BESIDE.findall(text):
        try:
            text += rec.inside(folder, str((path.parent / name).resolve().relative_to(rec.inside(folder, ".").resolve()))).read_text(encoding="utf-8")
        except (OSError, ValueError, rec.RecordError):
            unread.append(name)
    return bool(MOVES.search(text)), bool(STILL.search(text)), unread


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
    missing = [path.name for path in beside.values() if not path.is_file()]
    if missing:
        return [{"kind": "not-made", "where": said, "advice": f"{' and '.join(missing)} not there; run `python studio/motion.py BRAND`"}], []
    if beside[".svg"].read_text(encoding="utf-8") != motion.animated(scene):
        return [{"kind": "old-file", "where": beside[".svg"].name, "advice": "the mark, the table or the times changed since it was made; run `python studio/motion.py BRAND`"}], []
    if not (which("rsvg-convert") and flashes.ready()):
        return [], [f"{beside['.mp4'].name}: whether it ends on the approved mark; it needs rsvg-convert and ffmpeg"]
    drawn = subprocess.run(["rsvg-convert"], input=motion.picture(scene, scene["plan"]["seconds"] + 1).encode(), capture_output=True, check=True, timeout=60).stdout
    want, have = Image.open(io.BytesIO(drawn)).convert("RGB"), _last(beside[".mp4"])
    small = (max(1, want.width // 8), max(1, want.height // 8))
    far = np.abs(np.asarray(want.resize(small, Image.BOX), int) - np.asarray(have.resize(small, Image.BOX), int)).max() if have.size == want.size else 255
    return ([{"kind": "ends-on-another-mark", "where": beside[".mp4"].name, "advice": "its last picture is not the approved mark; run `python studio/motion.py BRAND`"}] if far > CODED else []), []


def check(folder):
    """{"ok", "films": {id: numbers}, "told", "findings"}"""
    data = rec.load(folder)
    said, found, told, measured = data["motion"], [], [], {}
    if said["times"]["small_ms"] >= said["times"]["large_ms"]:
        found.append({"kind": "times", "where": "motion.times", "advice": "a large change takes longer than a small one; the record says the opposite"})
    most = limits.pick("flash-area", "screen")["value"] / 100
    for name, file in films(folder, data):
        if not flashes.ready():
            told.append(f"not verified: {file}, whether it flashes; that needs ffmpeg")
            continue
        try:
            measured[name] = one = flashes.measure(rec.inside(folder, file))
        except flashes.FilmError as error:
            found.append({"kind": "unreadable-film", "where": file, "advice": str(error)})
            continue
        found += [{"kind": "flashes", "where": f"{file} at {one[kind]['at']:g} s", "advice": f"more than three {'red ' * (kind == 'red')}flashes in a second over {one[kind]['share']:.0%} "
                   f"of the field of view, and {most:.0%} is the most; slow the change down or make it smaller"} for kind in ("light", "red") if one[kind]["share"] > most]
    if "mark" in said:
        try:
            wrong, open_ = _mark(folder, data)
            found, told = found + wrong, told + [f"not verified: {line}" for line in open_]
        except motion.MotionError as error:
            found.append({"kind": "table", "where": said["mark"], "advice": str(error)})
        except flashes.FilmError:
            pass                                                # `films` holds this file too, and the loop above has named it
    for one in pages(data):
        moves, still, unread = _page(folder, one)
        told += [f"not verified: {one['file']}, {name} is not in the brand folder, so its motion was not read" for name in unread]
        if moves and not still:
            found.append({"kind": "no-still-version", "where": one["file"], "advice": "it moves and never asks `prefers-reduced-motion`; add a version that stands still"})
        elif moves:
            told.append(f"{one['file']}: look at it with motion switched off; every word and picture must still be there")
    return {"ok": not found, "films": measured, "told": told, "findings": found}
