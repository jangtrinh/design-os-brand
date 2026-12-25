"""The table of a brand page, read and checked. Every fault is one sentence that says what to change.

`studio/site.py` describes the keys. Nothing here writes a file.
"""
import json
import re
from pathlib import Path
from xml.etree import ElementTree

from PIL import Image

from page import rec

import repeat

from design_os_brand import kit

KINDS = ("picture", "drawing", "film", "goods", "surface", "mark")
TOP = {"top", "chapters", "end", "style"}
CHAPTER = {"id", "then", "says", "words", "layout", "show", "lead"}
ITEM = {*KINDS, "alt", "shows", "note", "enter", "file", "poster", "play", "tile"}
LAYOUTS = {"full": (1, 1), "beside": (1, 1), "pair": (2, 2), "join": (2, 4), "row": (2, 8), "steps": (2, 5), "drop": (2, 8)}   # fewest and most things shown
THEN = ("but", "so")
RASTER = {".jpg", ".jpeg", ".png", ".webp"}
SLUG = re.compile(r"[a-z][a-z0-9-]*")


class SiteError(Exception):
    """The page cannot be made. The message says what to change."""


def read(path):
    """The table as written, with no key said twice."""
    def once(pairs):
        keys = [key for key, _ in pairs]
        twice = next((key for key in keys if keys.count(key) > 1), None)
        if twice:
            raise SiteError(f"{path.name}: '{twice}' is written twice in one object; keep one")
        return dict(pairs)
    try:
        return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=once)
    except FileNotFoundError:
        raise SiteError(f"{path.name} is not there; write the table of the page first") from None
    except (json.JSONDecodeError, UnicodeDecodeError) as error:
        raise SiteError(f"{path.name} is not valid JSON ({error}); correct it") from None


def keys(value, allowed, where, needed=()):
    if not isinstance(value, dict):
        raise SiteError(f"{where} must be an object in braces")
    extra = sorted(set(value) - set(allowed))
    if extra:
        raise SiteError(f"{where}: '{extra[0]}' is not a key here; use one of {', '.join(sorted(allowed))}")
    for key in needed:
        if key not in value:
            raise SiteError(f"{where}: add '{key}'")
    return value


def text(value, where):
    if not isinstance(value, str) or not value.strip():
        raise SiteError(f"{where} must be words in quotes, not empty")
    return value.strip()


def listed(value, where):
    if not isinstance(value, list):
        raise SiteError(f"{where} must be a list in square brackets")
    return value


class Table:
    def __init__(self, brand, data, table):
        self.brand, self.record, self.table = Path(brand).resolve(), data, table
        self.parts = set(kit.parts(data))
        self.left_out = {row["part"] for row in data.get("places", {}).get("left_out", [])}

    def file(self, name, where, kinds=None):
        """A file of the brand, by a path from the brand folder."""
        text(name, where)
        if Path(name).is_absolute() or re.match(r"[a-zA-Z][a-zA-Z0-9+.-]*:|//", name) or "\\" in name:
            raise SiteError(f"{where}: write a path from the brand folder, such as stage/tea.jpg, not '{name}'")
        path = rec.inside(self.brand, name)
        if not path.is_file() or not path.stat().st_size:
            raise SiteError(f"{where}: {name} is not in the brand folder; make it or name another file")
        if kinds and path.suffix.lower() not in kinds:
            raise SiteError(f"{where}: {name} must be one of {', '.join(sorted(kinds))}")
        return path

    def size(self, name, where):
        """Width and height of a picture or drawing."""
        path = self.file(name, where, RASTER | {".svg"})
        try:
            if path.suffix.lower() == ".svg":
                root = ElementTree.parse(path).getroot()
                box = [float(v) for v in root.get("viewBox", "").replace(",", " ").split()]
                wide, high = box[2:] if len(box) == 4 else (float(root.get("width", "")), float(root.get("height", "")))
            else:
                with Image.open(path) as shot:
                    shot.verify()
                    wide, high = shot.size
        except Exception:
            raise SiteError(f"{where}: {name} cannot be read as a picture; save it again (an SVG needs a viewBox)") from None
        if wide <= 0 or high <= 0:
            raise SiteError(f"{where}: {name} has no size; give it a viewBox")
        return round(wide), round(high)

    def shows(self, value, where):
        names = listed(value, where)
        for name in names:
            if name not in self.parts:
                raise SiteError(f"{where}: the record has no part '{name}'; use a name that `design-os-brand kit` knows")
            if name in self.left_out:
                raise SiteError(f"{where}: '{name}' is in places.left_out of the record; take it out of one of the two")
        return names

    def item(self, value, where):
        keys(value, ITEM, where)
        kinds = [key for key in KINDS if key in value]
        if len(kinds) != 1:
            raise SiteError(f"{where}: name exactly one of {', '.join(KINDS)}")
        kind = kinds[0]
        out = {"kind": kind, "alt": text(value.get("alt"), f"{where}.alt"), "shows": list(self.shows(value.get("shows", []), f"{where}.shows"))}
        if "note" in value:
            out["note"] = text(value["note"], f"{where}.note")
        if not isinstance(value.get("enter", False), bool):
            raise SiteError(f"{where}.enter must be true or false")
        out["enter"] = value.get("enter", False)
        for key, only in (("poster", "film"), ("play", "film"), ("file", ("goods", "surface"))):
            if key in value and kind not in only:
                raise SiteError(f"{where}: '{key}' does not belong to a {kind}; take it out")
        self._what(out, value, kind, where)
        return out

    def _record(self, section, key, found, where):
        row = next((one for one in self.record.get(section, []) if one.get(key) == found), None)
        if row is None:
            raise SiteError(f"{where}: the record has nothing named '{found}' in `{section}`")
        return row

    def _what(self, out, value, kind, where):
        """The files behind one shown thing, and the parts of the kit that it is."""
        named = []
        if kind == "mark":
            if value["mark"] is not True or "mark" not in self.record:
                raise SiteError(f"{where}.mark: write true, and give the record a mark")
            moving = re.sub(r"\.json$", ".svg", self.record.get("motion", {}).get("mark", ""))
            out["moves"] = bool(moving) and rec.inside(self.brand, moving).is_file()
            out["src"] = moving if out["moves"] else self.record["mark"]["master"]
            named = ["mark/master", *(["motion"] if out["moves"] else [])]
        elif kind in ("picture", "drawing"):
            out["src"] = value[kind]
            self.size(value[kind], f"{where}.{kind}")
            section = "pictures" if kind == "picture" else "drawings"
            named = [f"{section}/{one['id']}" for one in self.record.get(section, []) if one.get("file") == value[kind]]
            repeat.refuse(self.record, value, value[kind])
            if repeat.is_pattern(self.record, value[kind]):
                out["tile"] = value.get("tile", repeat.TILE)
                if isinstance(out["tile"], bool) or not isinstance(out["tile"], (int, float)) or not 0 < out["tile"] <= 1:
                    raise SiteError(f"{where}.tile: write the width of one tile as a share of the room, such as 0.25")
        elif kind == "film":
            self.file(value["film"], f"{where}.film", {".mp4", ".webm"})
            if "poster" not in value:
                raise SiteError(f"{where}: a film needs a 'poster' picture")
            words = listed(value.get("play", []), f"{where}.play")
            if len(words) != 2:
                raise SiteError(f"{where}: add 'play', the two words of the film button, such as [\"Chạy phim\", \"Dừng phim\"]")
            out.update(src=value["film"], poster=value["poster"], play=[text(word, f"{where}.play") for word in words], size=self.size(value["poster"], f"{where}.poster"))
        elif kind == "goods":
            row = self._record("goods", "id", value["goods"], f"{where}.goods")
            out["src"] = value.get("file") or row["prints"][0]["file"]
            out["ground"] = None if "file" in value else row["colour"]
            named = [f"goods/{row['id']}"]
        else:
            row = self._record("surfaces", "id", value["surface"], f"{where}.surface")
            out["src"] = value.get("file") or row.get("artwork")
            if not out["src"]:
                raise SiteError(f"{where}: surface '{row['id']}' has no artwork; name a picture of it in 'file'")
            named = [f"surfaces/{row['id']}"]
        if kind != "film":
            out["size"] = self.size(out["src"], where)
            for one in self.record.get("pictures", []):
                if one.get("file") != out["src"]:
                    continue
                named.append(f"pictures/{one['id']}")
                if one.get("made") == "ai" and not one.get("label"):
                    raise SiteError(f"pictures/{one['id']} was made with AI; write its `label` in the record")
                if one.get("label"):
                    out["label"] = one["label"]
        out["shows"] = list(dict.fromkeys([*self.shows(named if kind != "mark" else [n for n in named if n not in self.left_out], where), *out["shows"]]))

    def lead(self, value, where):
        keys(value, {"still", "moves", "shows"}, where)
        if not value.get("still") and not value.get("moves"):
            raise SiteError(f"{where}: add 'still' or 'moves', a drawing that carries the reader on")
        out = {"still": None, "moves": listed(value.get("moves", []), f"{where}.moves"), "shows": self.shows(value.get("shows", []), f"{where}.shows")}
        sizes = [self.size(name, f"{where}.moves") for name in out["moves"]]
        if "still" in value:
            out["still"] = value["still"]
            sizes.append(self.size(value["still"], f"{where}.still"))
        out["size"] = sizes[-1]
        return out

    def checked(self):
        keys(self.table, TOP, "the table", ("top", "chapters", "end"))
        top = keys(self.table["top"], {"says", "button", "show"}, "top", ("says", "button", "show"))
        button = keys(top["button"], {"words", "to"}, "top.button", ("words", "to"))
        out = {"says": text(top["says"], "top.says"), "button": text(button["words"], "top.button.words"),
               "show": self.item(top["show"], "top.show"), "chapters": []}
        for number, row in enumerate(listed(self.table["chapters"], "chapters"), 1):
            out["chapters"].append(self._chapter(row, number, {one["id"] for one in out["chapters"]}))
        if not out["chapters"]:
            raise SiteError("chapters: write at least one chapter")
        out["to"] = button["to"]
        if button["to"] not in [one["id"] for one in out["chapters"]]:
            raise SiteError(f"top.button.to: no chapter has the id '{button['to']}'; point the button at one")
        end = keys(self.table["end"], {"says", "lead"}, "end", ("says",))
        out["end"] = {"says": text(end["says"], "end.says"), "lead": self.lead(end["lead"], "end.lead") if "lead" in end else None}
        out["style"] = self.style(self.table["style"]) if "style" in self.table else ""
        return out

    def _chapter(self, row, number, taken):
        where = f"chapter {number}"
        keys(row, CHAPTER, where, ("id", "says", "layout", "show"))
        ident = text(row["id"], f"{where}.id")
        if not SLUG.fullmatch(ident) or ident in taken:
            raise SiteError(f"{where}.id: '{ident}' must be its own name in small letters, numbers and hyphens")
        if number == 1 and "then" in row:
            raise SiteError("chapter 1 follows nothing; take out its 'then'")
        if number > 1 and row.get("then") not in THEN:
            raise SiteError(f"{where}: add \"then\": \"but\" or \"so\", which says how it follows from the chapter before")
        words = listed(row.get("words", []), f"{where}.words")
        if len(words) > 2:
            raise SiteError(f"{where}.words: two short paragraphs at most; cut {len(words) - 2}")
        layout = row["layout"]
        if not isinstance(layout, str) or layout not in LAYOUTS:
            raise SiteError(f"{where}.layout: use one of {', '.join(LAYOUTS)}")
        shown = listed(row["show"], f"{where}.show")
        least, most = LAYOUTS[layout]
        if not least <= len(shown) <= most:
            raise SiteError(f"{where}: the layout '{layout}' holds {least} to {most} things and 'show' has {len(shown)}")
        return {"id": ident, "then": row.get("then"), "says": text(row["says"], f"{where}.says"), "words": [text(w, f"{where}.words") for w in words], "layout": layout,
                "show": [self.item(one, f"{where}.show {n}") for n, one in enumerate(shown, 1)], "lead": self.lead(row["lead"], f"{where}.lead") if "lead" in row else None}

    def style(self, name):
        """The brand's own css. It may move things only for people who did not switch motion off, and in the times of the record."""
        path = self.file(name, "style", {".css"})
        css = path.read_text(encoding="utf-8")
        bare = re.sub(r"/\*.*?\*/", " ", css, flags=re.S)
        depth = 0
        for number, line in enumerate(re.sub(r"/\*.*?\*/", lambda m: "\n" * m[0].count("\n"), css, flags=re.S).split("\n"), 1):
            for sign in re.findall(r"[{}]", line):
                depth += 1 if sign == "{" else -1
                if depth < 0:
                    raise SiteError(f"{name}, line {number}: this }} closes nothing, and a browser drops the rule after it; take it out")
        if depth:
            raise SiteError(f"{name} opens {depth} more {{ than it closes; a browser drops what follows")
        for found, why in ((r"</style", "a closing style tag"), (r"@import", "@import"), (r"blur\s*\(", "a blur"), (r"\binfinite\b", "motion that never ends"),
                           (r"cubic-bezier|\blinear\s*\(", "an ease of its own (use var(--ease))"), (r"\\", "a backslash")):
            if re.search(found, bare, re.I):
                raise SiteError(f"{name} holds {why}; take it out")
        for target in re.findall(r"""url\(\s*["']?([^"')]*)""", bare, re.I):
            if target.startswith(("data:", "#")):
                continue
            if re.match(r"/|[a-z][a-z0-9+.-]*:", target, re.I):
                raise SiteError(f"{name}: url({target}) must be a path to a file of the brand, from the folder of the page")
            beside = (path.parent / target.split("?")[0].split("#")[0]).resolve()
            if not beside.is_file() or not beside.is_relative_to(self.brand):
                raise SiteError(f"{name}: url({target}) names no file in the brand folder")
        still, moving = outside_motion(bare)
        if re.search(r"(?<![-\w])(animation|transition)(-[a-z]+)?\s*:|@keyframes|scroll-behavior\s*:\s*smooth", still, re.I):
            raise SiteError(f"{name} moves something for everybody; put it inside @media (prefers-reduced-motion: no-preference)")
        if re.search(r"(?<![\w.-])\d*\.?\d+m?s\b", moving):
            raise SiteError(f"{name} has its own time; use var(--quick) or var(--slow), which come from the record")
        return css


def outside_motion(css):
    """The css that everybody gets, and the css inside the blocks for people who allow motion."""
    still, moving, at = [], [], 0
    for found in re.finditer(r"@media\s*\(\s*prefers-reduced-motion\s*:\s*no-preference\s*\)\s*\{", css, re.I):
        if found.start() < at:
            continue
        depth, end = 1, found.end()
        while depth and end < len(css):
            depth += {"{": 1, "}": -1}.get(css[end], 0)
            end += 1
        still.append(css[at:found.start()])
        moving.append(css[found.end():end - 1])
        at = end
    still.append(css[at:])
    return " ".join(still), " ".join(moving)
