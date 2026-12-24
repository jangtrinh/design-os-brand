"""What the page, the book and the folder need from a brand, told all at once before anything is drawn."""
import sys
from pathlib import Path

from design_os_brand import record as rec

PARTS = {"page": ("mark", "colours", "type", "rules"), "book": ("foundation", "taste", "mark", "colours", "pairs", "type", "rules", "surfaces")}
PAGE = {"inks": "colour roles, in order", "pattern": '{"file": a drawing in the brand folder, "crop": [left, top, width] in its own units}',
        "sample": "a word or two to set large"}
KEYS = {"page": PAGE, "book": {**PAGE, "open": "what nobody has tested yet, one plain sentence each"}}
PHOTOS = (".png", ".jpg", ".jpeg", ".webp")


def asked(argv, least, most, text):
    """The words after the command. Help is an answer, a wrong call is not."""
    if set(argv) & {"-h", "--help"}:
        print(text)
        raise SystemExit(0)
    if not least <= len(argv) <= most:
        raise SystemExit(text)
    return argv


def _drawings(data, plan, made):
    """Every drawing by the place that names it."""
    yield "the mark", data.get("mark", {}).get("master")
    yield "`pattern`", plan.get("pattern", {}).get("file")
    if made == "book":
        yield "`front`", plan.get("front", {}).get("file")
        for hero in data.get("taste", {}).get("heroes", [])[:1]:
            yield f"hero {hero['id']}", hero["file"]


def missing(brand, data, plan, made):
    lines = [f"{rec.FILE} has no `{part}`" for part in PARTS[made] if not data.get(part)]
    lines += [f"board/board.json has no `{key}`: {what}" for key, what in KEYS[made].items() if key not in plan]
    roles = {colour["role"]: colour for colour in data.get("colours", [])}
    for role in plan.get("inks", []):
        if role not in roles:
            lines.append(f"`inks` names {role}, and no colour has that role")
        elif not {"cmyk", "screen_only"} & set(roles[role]):
            lines.append(f"colour {role} has no `cmyk`; write the mix that the proof sheet shows for it")
    for place, name in _drawings(data, plan, made):
        file = rec.inside(brand, name) if name else None
        if file and not file.is_file():
            lines.append(f"{place} names {name}, which is not there")
        elif file and file.suffix.lower() not in PHOTOS and "viewBox" not in file.read_text(encoding="utf-8", errors="replace"):
            lines.append(f"{place} is {name}; it must be a picture, or an SVG with a viewBox")
    screens = plan.get("screens", [])
    if made == "book" and screens:
        lines += [f"`screens` names {name}, which is not there" for name in screens if not rec.inside(brand, name).is_file()]
        lines += ["`screens` starts with the avatar and the cover; add both, or leave `screens` out"] if len(screens) < 2 else []
    return lines


def stop(brand, data, plan, made):
    lines = missing(Path(brand), data, plan, made)
    if lines:
        raise SystemExit("cannot run yet. Still missing:\n" + "\n".join(f"  {line}" for line in lines))


def words(text, least, most):
    return asked(sys.argv[1:], least, most, text)
