"""The kit around the pack: every part has a place where people see it, every pattern has a job and joins, and no page says what the brand refuses.

A page is read, not believed. It names the parts it shows with data-part="drawings/road mark/master" on the element that shows them.
A film, a book or a shop has a list: a JSON file with {"where, such as 0:12 or page 8": ["mark/master", ...]}.
Each picture of the launch table names what it shows in `shows`, so the table counts as a place without being listed.
"""
import json
import re
import unicodedata
from html.parser import HTMLParser

from shapely.affinity import translate
from shapely.geometry import LineString
from shapely.ops import unary_union

from design_os_brand import record as rec, svg

BY_ID = {"surfaces": "id", "drawings": "id", "pictures": "id", "colours": "role", "type": "role"}
SILENT = ("script", "style", "template")
JOIN_MM = 0.05


class KitError(Exception):
    """A page, a list or a pattern cannot be read. The message says what to do."""


class _Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts, self.words, self.quiet = {}, [], 0

    def handle_starttag(self, tag, attrs):
        self.quiet += tag in SILENT
        have = dict(attrs)
        for part in (have.get("data-part") or "").split():
            self.parts.setdefault(part, []).append(have.get("id") or tag)
        self.words += [have[name] for name in ("alt", "title", "aria-label", "content", "placeholder") if have.get(name)]

    def handle_endtag(self, tag):
        self.quiet -= tag in SILENT and self.quiet > 0

    def handle_data(self, data):
        if not self.quiet:
            self.words.append(data)


def parts(data):
    """Every part of the kit that a person could see, by the name a page uses for it."""
    named = ["mark/master", *(f"mark/{form['id']}" for form in data["mark"].get("forms", []))] if data.get("mark") else []
    named += [f"{section}/{one[key]}" for section, key in BY_ID.items() for one in data.get(section, [])]
    return named + (["voice"] if data.get("voice") else [])


def _read(folder, place):
    """The parts one place shows, each with where, and all the words in it."""
    text = rec.inside(folder, place["file"]).read_text(encoding="utf-8")
    if place["kind"] == "page":
        page = _Page()
        page.feed(text)
        return page.parts, " ".join(page.words)
    try:
        rows = json.loads(text)
        shown = {}
        for where, names in rows.items():
            for name in names:
                shown.setdefault(name, []).append(where)
    except (json.JSONDecodeError, AttributeError, TypeError):
        raise KitError(f'{place["file"]} is not a list of places; write {{"0:12": ["mark/master"]}}') from None
    return shown, " ".join(rows)


def _launch(folder, data):
    """What the launch pictures show, as the parts of one more place."""
    if "launch" not in data:
        return {}
    from design_os_brand import launch
    shown = {}
    for row in launch.table(folder, data)["pictures"]:
        for name in row["shows"]:
            shown.setdefault(name, []).append(row["file"])
    return shown


def _plain(text):
    return " ".join(unicodedata.normalize("NFC", text).casefold().split())


def refused(voice, text):
    """The phrases the brand never writes that stand in this text as whole words."""
    text = _plain(text)
    return [phrase for phrase in [*voice["never"], *(pair["instead_of"] for pair in voice["pairs"])]
            if re.search(rf"(?<!\w){re.escape(_plain(phrase))}(?!\w)", text)]


def _on_packs(folder, data):
    """The words that this tool sets on each surface."""
    for surface in data.get("surfaces", []):
        if "layout" in surface:
            plan = json.loads(rec.inside(folder, surface["layout"]).read_text(encoding="utf-8"))
            lines = [line for item in plan.get("items", []) for line in item.get("lines", [])]
            yield surface["id"], " ".join(line if isinstance(line, str) else json.dumps(line, ensure_ascii=False) for line in lines)


def seams(path):
    """How many mm of a pattern miss each other where two copies meet, for each pair of edges. Only a shape that runs over an edge can miss."""
    drawing = svg.read(path)
    left, top, wide, high = drawing.view_box
    edges = {"left and right": (LineString([(left, top), (left, top + high)]), wide, 0),
             "top and bottom": (LineString([(left, top), (left + wide, top)]), 0, high)}
    by_fill = {}
    for shape in drawing.shapes:
        by_fill.setdefault(shape.fill, []).append(shape.area)
    missed = {name: round(sum(_missed(areas, *edge) for areas in by_fill.values()), 2) for name, edge in edges.items()}
    return {name: gap for name, gap in missed.items() if gap > JOIN_MM}


def _missed(areas, near, dx, dy):
    """What runs over one edge and meets nothing at the other, one tile away."""
    far = translate(near, dx, dy)

    def on(edge, grow, home=(0, 0)):
        cut = unary_union([area.buffer(grow).intersection(edge) for area in areas])
        return translate(cut, *home)
    over = ((on(near, -JOIN_MM), on(far, JOIN_MM, (-dx, -dy))), (on(far, -JOIN_MM, (-dx, -dy)), on(near, JOIN_MM)))
    return sum(runs.difference(meets).length for runs, meets in over)


def check(folder):
    """Read every place, then name what has none, what is unknown, what does not join and what the brand would not say."""
    data = rec.load(folder)
    known, found, seen, words = parts(data), [], {}, {}
    places = data.get("places", {"seen_in": []})
    for place in places["seen_in"]:
        shown, words[place["id"]] = _read(folder, place)
        for part, where in shown.items():
            if part in known:
                seen.setdefault(part, {})[place["id"]] = where
            else:
                found.append({"kind": "unknown-part", "place": place["id"], "part": part, "advice": f"the record has no such part; {rec.FILE} decides the names"})
    for part, where in _launch(folder, data).items():
        if part in known:                                       # the launch check names the others
            seen.setdefault(part, {})["launch"] = where
    listed = [place["id"] for place in places["seen_in"]] + ["launch"] * ("launch" in data)
    left_out = {row["part"]: row["why"] for row in places.get("left_out", [])}
    found += [{"kind": "no-place", "part": part, "advice": "nobody sees it; show it on a page or in a list, or say why not in `places.left_out`"}
              for part in known if listed and part not in seen and part not in left_out]
    found += [{"kind": "left-out-but-shown", "part": part, "advice": "`places.left_out` says nobody sees it, and a place shows it; correct one of the two"}
              for part in left_out if part in seen]
    found += [*_pictures(data, seen, words), *_patterns(folder, data)]
    if data.get("voice"):
        found += [{"kind": "refused-words", "place": where, "text": phrase, "advice": "the brand never writes this; see `voice`"}
                  for where, text in [*words.items(), *_on_packs(folder, data)] for phrase in refused(data["voice"], text)]
    count = {place: sum(place in at for at in seen.values()) for place in listed}
    unseen = [] if listed else [{"surface": "places", "why": "nobody has written yet where people see each part of the kit"}]
    return {"ok": not found and not unseen, "surfaces": unseen, "parts": len(known), "seen": count, "left_out": left_out, "where": seen, "findings": found}


def _pictures(data, seen, words):
    for one in data.get("pictures", []):
        name = f"pictures/{one['id']}"
        if one["shows"] == "person" and "allowed_by" not in one:
            yield {"kind": "person-not-asked", "part": name, "advice": "write in `allowed_by` who in the picture said yes, and to what"}
        if one["made"] == "ai" and "label" not in one:
            yield {"kind": "ai-not-said", "part": name, "advice": "write in `label` the words that stand beside it, such as `Picture made with AI`"}
        for place in seen.get(name, {}):
            if "label" in one and _plain(one["label"]) not in _plain(words[place]) and _is_page(data, place):
                yield {"kind": "label-not-shown", "part": name, "place": place, "advice": f"the page shows the picture without its words: {one['label']}"}


def _is_page(data, ident):
    return any(place["id"] == ident and place["kind"] == "page" for place in data.get("places", {}).get("seen_in", []))


def _patterns(folder, data):
    for one in data.get("drawings", []):
        if one["kind"] == "pattern" and one["file"].lower().endswith(".svg"):
            for edge, gap in seams(rec.inside(folder, one["file"])).items():
                yield {"kind": "does-not-join", "part": f"drawings/{one['id']}", "edges": edge, "measured": gap,
                       "advice": "draw what runs over one edge again at the other edge, one tile away"}
