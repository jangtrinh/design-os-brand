"""The kit around the pack: every part has a place where people see it, every pattern has a job and joins, and no page says what the brand refuses.

A page is read, not believed. It names the parts it shows with data-part="drawings/road mark/master" on the element that shows them.
A film, a book or a shop has a list: a JSON file with {"where, such as 0:12 or page 8": ["mark/master", ...]}.
Each picture of the launch table names what it shows in `shows`, so the table counts as a place without being listed.
A part inside a `template` or a `hidden` element is not counted: people must come upon it without a click.
"""
import json
import posixpath
import re
from html.parser import HTMLParser
from urllib.parse import unquote

from shapely.affinity import translate
from shapely.geometry import LineString
from shapely.ops import unary_union

from design_os_brand import launch, record as rec, svg, words as say

BY_ID = {"surfaces": "id", "drawings": "id", "pictures": "id", "goods": "id", "colours": "role", "type": "role"}
SILENT = ("script", "style", "template")
INSIDE = ("a", "abbr", "b", "bdi", "cite", "code", "em", "font", "i", "mark", "s", "small", "span", "strong", "sub", "sup", "tspan", "u", "wbr")   # these do not end a word
EMPTY = ("area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr")
FILE = re.compile(r"\.(jpe?g|png|svg|pdf|mp4|webm|html?)$", re.I)
LOADS = {"img": ("src",), "source": ("src",), "video": ("src", "poster"), "audio": ("src",), "script": ("src",), "link": ("href",), "iframe": ("src",)}
SAME_MM = 0.05                                                  # how near two edges are one edge; a tolerance of the sum, no limit of a printer


class KitError(Exception):
    """A page, a list or a pattern cannot be read. The message says what to do."""


class _Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts, self.words, self.open, self.files = {}, [], [], []

    def handle_starttag(self, tag, attrs):
        have = dict(attrs)
        unseen = tag in SILENT or "hidden" in have or any(quiet for _, quiet in self.open)
        for part in (have.get("data-part") or "").split() * (not unseen):
            self.parts.setdefault(part, []).append(have.get("id") or tag)
        self.files += [have[name] for name in LOADS.get(tag, ()) if have.get(name)]
        self.words += [f" {have[name]} " for name in ("alt", "title", "aria-label", "content", "placeholder") if have.get(name)]
        self.words += [" "] * (tag not in INSIDE)
        if tag not in EMPTY:
            self.open.append((tag, unseen))

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in EMPTY:
            self.handle_endtag(tag)

    def handle_endtag(self, tag):
        self.words += [" "] * (tag not in INSIDE)
        last = next((n for n in range(len(self.open) - 1, -1, -1) if self.open[n][0] == tag), None)
        if last is not None:
            del self.open[last:]

    def handle_data(self, data):
        if not any(quiet for _, quiet in self.open):
            self.words.append(data)


def parts(data):
    """Every part of the kit that a person could see, by the name a page uses for it."""
    named = ["mark/master", *(f"mark/{form['id']}" for form in data["mark"].get("forms", []))] if data.get("mark") else []
    named += [f"{section}/{one[key]}" for section, key in BY_ID.items() for one in data.get(section, [])]
    return named + [part for part in ("voice", "motion") if data.get(part)]


def _needs(folder, place):
    """The files one place needs: those that a list names, or the pictures, films and styles that a page loads from the brand folder."""
    if place["kind"] == "list":
        return list(dict.fromkeys(where for at in _read(folder, place)[0].values() for where in at if FILE.search(where)))
    beside = posixpath.dirname(place["file"])
    found = [name.split("?")[0].split("#")[0] for name in _page(folder, place).files if not re.match(r"[a-z][a-z0-9+.-]*:|//|#|$", name, re.I)]
    return list(dict.fromkeys(posixpath.normpath(posixpath.join(beside, unquote(name))) for name in found if name))


def needed(folder, data):
    """The files behind every place, so that a copy of the brand carries them. A place that cannot be read is named by the check."""
    found = []
    for place in data.get("places", {}).get("seen_in", []):
        try:
            found += _needs(folder, place)
        except KitError:
            continue
    return list(dict.fromkeys(found))


def _text(folder, place):
    try:
        return rec.inside(folder, place["file"]).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as error:
        raise KitError(f"place {place['id']}: {place['file']} cannot be read: {error}") from None


def _page(folder, place):
    page = _Page()
    page.feed(_text(folder, place))
    return page


def _read(folder, place):
    """The parts one place shows, each with where, and all the words in it."""
    if place["kind"] == "page":
        page = _page(folder, place)
        return page.parts, "".join(page.words)
    try:
        rows = json.loads(_text(folder, place))
        shown = {}
        for where, names in rows.items():
            for name in names:
                shown.setdefault(name, []).append(where)
    except (json.JSONDecodeError, AttributeError, TypeError):
        raise KitError(f'{place["file"]} is not a list of places; write {{"0:12": ["mark/master"]}}') from None
    return shown, " ".join(rows)


def _launch(folder, data):
    """What the launch pictures show, as the parts of one more place, and the words that go out with each part."""
    shown, texts = {}, {}
    rows = launch.table(folder, data) if "launch" in data else {"pictures": []}
    named = {one["file"]: f"pictures/{one['id']}" for one in data.get("pictures", [])}
    for row in rows["pictures"]:
        for part in dict.fromkeys([*row["shows"], *([named[row["picture"]]] if row.get("picture") in named else [])]):
            shown.setdefault(part, []).append(row["file"])
            texts.setdefault(part, []).extend((row["file"], text) for text in launch.carried(rows, row["file"]))
    for post in rows.get("posts", []):
        for name in post["pictures"]:
            if name in named:
                shown.setdefault(named[name], []).append(post["id"])
                texts.setdefault(named[name], []).append((post["id"], post["words"]))
    return shown, texts


def _on_packs(folder, data):
    """The words that this tool sets on each surface."""
    for surface in data.get("surfaces", []):
        if "layout" in surface:
            try:
                plan = json.loads(rec.inside(folder, surface["layout"]).read_text(encoding="utf-8"))
                lines = [line for item in plan.get("items", []) for line in item.get("lines", [])]
            except (OSError, ValueError, AttributeError, TypeError) as error:
                raise KitError(f"surface {surface['id']}: {surface['layout']} cannot be read: {error}") from None
            yield surface["id"], " ".join(line if isinstance(line, str) else json.dumps(line, ensure_ascii=False) for line in lines)


def _edges(path):
    """The two pairs of edges of a tile, and what each colour covers."""
    drawing = svg.read(path)
    left, top, wide, high = drawing.view_box
    by_fill = {}
    for shape in drawing.shapes:
        by_fill.setdefault(shape.fill, []).append(shape.area)
    return {"left and right": (LineString([(left, top), (left, top + high)]), wide, 0),
            "top and bottom": (LineString([(left, top), (left + wide, top)]), 0, high)}, list(by_fill.values())


def seams(path):
    """How many mm of a pattern miss each other where two copies meet, for each pair of edges: a shape runs over one edge and is not drawn again at the other."""
    edges, colours = _edges(path)
    missed = {name: round(sum(_missed(areas, *edge, -SAME_MM) for areas in colours), 2) for name, edge in edges.items()}
    return {name: gap for name, gap in missed.items() if gap > SAME_MM}


def stops(path):
    """How many mm of a pattern end exactly on an edge and meet nothing. A stripe may do so, and so does a drawing that was cut off: only an eye can tell."""
    edges, colours = _edges(path)
    ends = {name: round(sum(_missed(areas, *edge, SAME_MM) for areas in colours), 2) for name, edge in edges.items()}
    return {name: gap for name, gap in ends.items() if gap > 4 * SAME_MM}


def _missed(areas, near, dx, dy, reach):
    """What comes to one edge and meets nothing at the other, one tile away. `reach` below zero counts only what runs over the edge."""
    far = translate(near, dx, dy)

    def on(edge, grow, home=(0, 0)):
        cut = unary_union([area.buffer(grow).intersection(edge) for area in areas])
        return translate(cut, *home)
    over = ((on(near, reach), on(far, SAME_MM, (-dx, -dy))), (on(far, reach, (-dx, -dy)), on(near, SAME_MM)))
    return sum(runs.difference(meets).length for runs, meets in over)


def check(folder):
    """Read every place, then name what has none, what is unknown, what does not join and what the brand would not say."""
    data = rec.load(folder)
    known, found, seen, words = parts(data), [], {}, {}
    places = data.get("places", {"seen_in": []})
    for place in places["seen_in"]:
        shown, words[place["id"]] = _read(folder, place)
        found += [{"kind": "no-such-file", "place": place["id"], "text": where, "advice": "the list says that people see parts there, and the brand folder has no such file"}
                  for where in (dict.fromkeys(w for at in shown.values() for w in at) if place["kind"] == "list" else ()) if FILE.search(where) and not rec.inside(folder, where).is_file()]
        for part, where in shown.items():
            if part in known:
                seen.setdefault(part, {})[place["id"]] = where
            else:
                found.append({"kind": "unknown-part", "place": place["id"], "part": part, "advice": f"the record has no such part; {rec.FILE} decides the names"})
    shown, texts = _launch(folder, data)
    for part, where in shown.items():
        if part in known:                                       # the launch check names the others
            seen.setdefault(part, {})["launch"] = where
    listed = [place["id"] for place in places["seen_in"]] + ["launch"] * ("launch" in data)
    left_out = {row["part"]: row["why"] for row in places.get("left_out", [])}
    found += [{"kind": "no-place", "part": part, "advice": "nobody sees it; show it on a page or in a list, or say why not in `places.left_out`"}
              for part in known if listed and part not in seen and part not in left_out]
    found += [{"kind": "left-out-but-shown", "part": part, "advice": "`places.left_out` says nobody sees it, and a place shows it; correct one of the two"}
              for part in left_out if part in seen]
    found += [*_named(data, known, left_out), *_pictures(data, seen, words, texts), *_patterns(folder, data)]
    if data.get("voice"):
        found += [{"kind": "refused-words", "place": where, "text": phrase, "advice": "the brand never writes this; see `voice`"}
                  for where, text in [*words.items(), *_on_packs(folder, data)] for phrase in say.refused(data["voice"], text)]
    count = {place: sum(place in at for at in seen.values()) for place in listed}
    return {"ok": not found, "parts": len(known), "seen": count, "left_out": left_out, "where": seen, "told": [*_told(folder, data, seen, listed)], "findings": found}


def _named(data, known, left_out):
    """Names that point at nothing."""
    things = {*known, *(name.split("/", 1)[1] for name in known if "/" in name), *(place["id"] for place in data.get("places", {}).get("seen_in", []))}
    yield from ({"kind": "unknown-part", "place": "places.left_out", "part": part, "advice": f"the record has no such part; {rec.FILE} decides the names"} for part in left_out if part not in known)
    yield from ({"kind": "unknown-part", "place": f"drawings/{one['id']}", "part": name, "advice": "`used_on` names a surface, a thing in `goods` or a place"}
                for one in data.get("drawings", []) for name in one["used_on"] if name not in things)


def _pictures(data, seen, words, texts):
    pages = [place["id"] for place in data.get("places", {}).get("seen_in", []) if place["kind"] == "page"]
    for one in data.get("pictures", []):
        name = f"pictures/{one['id']}"
        if one["shows"] == "person" and "allowed_by" not in one:
            yield {"kind": "person-not-asked", "part": name, "advice": "write in `allowed_by` who in the picture said yes, and to what"}
        if one["made"] == "ai" and "label" not in one:
            yield {"kind": "ai-not-said", "part": name, "advice": "write in `label` the words that stand beside it, such as `Picture made with AI`"}
        beside = [(place, words[place]) for place in seen.get(name, {}) if place in pages] + texts.get(name, [])
        yield from ({"kind": "label-not-shown", "part": name, "place": place, "advice": f"people see the picture there without its words: {one['label']}"}
                    for place in dict.fromkeys(place for place, text in beside if "label" in one and not say.holds(text, one["label"])))


def _patterns(folder, data):
    for one in data.get("drawings", []):
        if one["kind"] == "pattern" and one["file"].lower().endswith(".svg"):
            for edge, gap in seams(rec.inside(folder, one["file"])).items():
                yield {"kind": "does-not-join", "part": f"drawings/{one['id']}", "edges": edge, "measured": gap,
                       "advice": "draw what runs over one edge again at the other edge, one tile away"}


def _told(folder, data, seen, listed):
    """What this check cannot judge. Each line says what a person must look at."""
    if not listed:
        yield "not verified: nobody has written yet in `places` where people see each part of the kit; the `launch` gate waits for it"
    for one in data.get("drawings", []):
        if one["kind"] == "pattern" and not one["file"].lower().endswith(".svg"):
            yield f"not verified: drawings/{one['id']} is no SVG file, so nobody measured whether it joins; lay four copies side by side and look"
        elif one["kind"] == "pattern":
            yield from (f"not verified: drawings/{one['id']} stops exactly on an edge for {gap} mm, {edge}, and meets nothing there; a stripe may, a drawing that was cut off may not; lay four copies side by side and look"
                        for edge, gap in stops(rec.inside(folder, one["file"])).items())
    lists = {place["id"] for place in data.get("places", {}).get("seen_in", []) if place["kind"] == "list"}
    yield from (f"not verified: {place} shows pictures/{one['id']}; look there for its words: {one['label']}"
                for one in data.get("pictures", []) if "label" in one for place in seen.get(f"pictures/{one['id']}", {}) if place in lists)
