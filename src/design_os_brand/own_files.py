"""What keeps the tools that write films from writing over a file that is not theirs: the approved mark, a picture of the owner, a film made elsewhere."""
import json
import os
import re
import subprocess
import tempfile
from contextlib import contextmanager
from pathlib import Path

from PIL import Image

from design_os_brand import record as rec

NOTE = "design-os-brand, the mark in motion"                    # the comment in the film of the mark
SHEET = "design-os-brand, a sheet to look at"
OWN_SVG = re.compile(r'<svg xmlns="http://www.w3.org/2000/svg" viewBox="[^"<>]*"><style>@media \(prefers-reduced-motion:no-preference\)\{@keyframes go\{')


def _comment(path):
    """The comment in a film, "" when it has none, or nothing when this is no film."""
    asked = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format_tags=comment", "-of", "json", str(path)], capture_output=True, timeout=60)
    return None if asked.returncode else json.loads(asked.stdout).get("format", {}).get("tags", {}).get("comment", "")


def made_svg(path):
    with open(path, "rb") as held:
        return bool(OWN_SVG.match(held.read(400).decode("utf-8", "replace")))


def made_mark_film(path):
    """A film with the tool's comment. One from before the comment has the encoder's setting that the tool uses, and stands beside an SVG that the tool made."""
    said, beside = _comment(path), path.with_suffix(".svg")
    return said == NOTE or said == "" and b"crf=14.0" in path.read_bytes() and beside.is_file() and made_svg(beside)


def made_film(path):
    """A film of `studio/film.py` holds the hash of what it was made from as its comment."""
    return bool(re.fullmatch(r"[0-9a-f]{64}", _comment(path) or ""))


def made_sheet(path):
    try:
        with Image.open(path) as picture:
            return picture.info.get("comment") in (SHEET, SHEET.encode())
    except OSError:
        return False


def _texts(value):
    if isinstance(value, str):
        yield value
    for one in value.values() if isinstance(value, dict) else value if isinstance(value, list) else ():
        yield from _texts(one)


def _same(a, b):
    """One file, however it is written: this computer may not tell capitals apart."""
    return str(a).casefold() == str(b).casefold() or os.path.exists(a) and os.path.exists(b) and os.path.samefile(a, b)


def refused(folder, data, out, ours):
    """Why a tool must not write `out`, or nothing. `ours` says whether a file that is there was made by that tool."""
    root, out = rec.inside(folder, "."), Path(out).resolve()
    name = out.relative_to(root).as_posix() if out.is_relative_to(root) else str(out)
    # a film is what a tool makes, and a list is what a film writes, so naming one of those gives the file no other purpose
    places = [one for one in data.get("places", {}).get("seen_in", []) if one.get("kind") != "list"]
    others = {**data, "approvals": [], "places": places, "motion": {**data.get("motion", {}), "films": []}}
    if any(_same(out, os.path.normpath(os.path.join(root, text))) for text in _texts(others)):
        return f"{name} is a file that the record names; give the table or the picture another name"
    if out.exists() and not ours(out):
        return f"{name} is there and this tool did not make it; move it away, or give the table another name"
    return None


@contextmanager
def whole(out):
    """A place to write beside `out`. It takes the place of `out` only when the writing went well."""
    handle, name = tempfile.mkstemp(dir=Path(out).parent, prefix=".made-", suffix=Path(out).suffix)
    os.close(handle)
    try:
        yield Path(name)
        os.chmod(name, 0o644)
        os.replace(name, out)
    finally:
        Path(name).unlink(missing_ok=True)


def save_sheet(page, out):
    """A sheet of moments, signed so that the next run may write over it."""
    from PIL.PngImagePlugin import PngInfo
    signed = PngInfo()
    signed.add_text("comment", SHEET)
    with whole(out) as part:
        page.save(part, pnginfo=signed, comment=SHEET.encode())
