"""What keeps a tool from writing over a file that is not its own: the approved mark, a picture of the owner, a film that somebody cut.

`checks/made.json` in the brand folder holds the SHA-256 of each film, list and page as its tool left it. A file that is there and not in that list was made
by somebody else. One that differs from it was changed since. Both stay.
"""
import hashlib
import json
import os
import re
import tempfile
from contextlib import contextmanager
from pathlib import Path

from PIL import Image
from PIL.PngImagePlugin import PngInfo

from design_os_brand import record as rec

MADE = "checks/made.json"
SHEET = "design-os-brand, a sheet to look at"


def _made(folder):
    try:
        held = json.loads(rec.inside(folder, MADE).read_text(encoding="utf-8"))
    except (OSError, ValueError):                                # without the list no file counts as our own
        return {}
    return held if isinstance(held, dict) else {}


def _name(folder, out):
    root, out = rec.inside(folder, "."), Path(out).resolve()
    return out.relative_to(root).as_posix() if out.is_relative_to(root) else str(out)


def remember(folder, *outs):
    """Write down how the tool left these files."""
    held = {**_made(folder), **{_name(folder, out): rec.digest(out) for out in outs}}
    path = rec.inside(folder, MADE)
    path.parent.mkdir(exist_ok=True)
    with whole(path) as part:
        part.write_text(json.dumps(dict(sorted(held.items())), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def changed(folder, out):
    """Whether a tool made this file and somebody changed it since."""
    held = _made(folder).get(_name(folder, out))
    return held is not None and Path(out).is_file() and held != rec.digest(out)


def _texts(value):
    if isinstance(value, str):
        yield value
    for one in value.values() if isinstance(value, dict) else value if isinstance(value, list) else ():
        yield from _texts(one)


def _same(a, b):
    """One file, however it is written: this computer may not tell capitals apart."""
    return str(a).casefold() == str(b).casefold() or os.path.exists(a) and os.path.exists(b) and os.path.samefile(a, b)


def taken(folder, data, out):
    """Why `out` belongs to something else in the record, or nothing."""
    root, out = rec.inside(folder, "."), Path(out).resolve()
    # a film is what a tool makes, and a list is what a film writes, so naming one of those gives the file no other purpose
    places = [one for one in data.get("places", {}).get("seen_in", []) if one.get("kind") != "list"]
    others = {**data, "approvals": [], "places": places, "motion": {**data.get("motion", {}), "films": []}}
    if any(_same(out, os.path.normpath(os.path.join(root, text))) for text in [rec.FILE, *_texts(others)]):
        return f"{_name(folder, out)} is a file that the record names; give the table or the picture another name"
    return None


def refused(folder, data, out):
    """Why a tool must not write `out`, or nothing."""
    why, name = taken(folder, data, out), _name(folder, out)
    if why or not Path(out).exists():
        return why
    if name not in _made(folder):
        return f"{name} is there and this tool did not make it; move it away, or give the table another name"
    return f"{name} was changed after this tool made it, so it is kept; move it away, or give the table another name" if changed(folder, out) else None


def guard(out):
    """For a tool that is told where to write: stop when `out` lies in the folder of a brand and its record names that file."""
    for folder in Path(out).resolve().parents:
        if (folder / rec.FILE).is_file():
            why = taken(folder, rec.load(folder), out)
            if why:
                raise rec.RecordError(why)
            return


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


def _signature(page):
    return f"{SHEET} {hashlib.sha256(page.convert('RGB').tobytes()).hexdigest()}"


def _our_sheet(path):
    """A sheet carries the hash of its own picture, because it may lie outside the brand folder."""
    try:
        with Image.open(path) as picture:
            return picture.info.get("comment") == _signature(picture)
    except (OSError, ValueError, SyntaxError):
        return False


def sheet_refused(folder, data, out):
    """Why a tool must not write a sheet of moments to `out`, or nothing."""
    why = taken(folder, data, out)
    if why:
        return why
    if not re.search(r"\.png$", str(out), re.I):
        return f"{out}: a sheet is a PNG file; give it a name that ends with .png"
    if Path(out).exists() and not _our_sheet(out):
        return f"{_name(folder, out)} is there and this tool did not make it as it is now; move it away, or give the sheet another name"
    return None


def save_sheet(page, out):
    signed = PngInfo()
    signed.add_text("comment", _signature(page))
    with whole(out) as part:
        page.save(part, pnginfo=signed)
