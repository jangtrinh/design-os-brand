"""The kit around the pack: every part has a place where people see it, every pattern has a job and joins, and no page says what the brand refuses.

A page is read, not believed. It names the parts it shows with data-part="drawings/road mark/master" on the element that shows them.
A film, a book or a shop has a list: a JSON file with {"where, such as 0:12 or page 8": ["mark/master", ...]}.
Each picture of the launch table names what it shows in `shows`, so the table counts as a place without being listed.
A part inside a `template` or a `hidden` element is not counted: people must come upon it without a click.
A picture that a page loads or a list names is shown there, with or without data-part, and the record must say what it is.
"""
import json
from xml.etree import ElementTree

from design_os_brand import launch, named, record as rec, shots, onpage, tiles, words as say

BY_ID = {"surfaces": "id", "drawings": "id", "pictures": "id", "goods": "id", "colours": "role", "type": "role"}
PICTURES = (".jpg", ".jpeg", ".png", ".webp")


class KitError(Exception):
    """A page, a list or a pattern cannot be read. The message says what to do."""


def parts(data):
    """Every part of the kit that a person could see, by the name a page uses for it."""
    found = ["mark/master", *(f"mark/{form['id']}" for form in data["mark"].get("forms", []))] if data.get("mark") else []
    found += [f"{section}/{one[key]}" for section, key in BY_ID.items() for one in data.get(section, [])]
    return found + [part for part in ("voice", "motion") if data.get(part)]


def _needs(folder, place):
    """(the files behind one place, what it names and nobody has): those that a list names, or everything that a page leads to in the brand folder."""
    text = _text(folder, place)
    if place["kind"] == "list":
        text = "\n".join(where for at in _read(folder, place)[0].values() for where in at)
        return named.read(folder, place["file"], text, text)
    return named.read(folder, place["file"], text)


def _there(folder, name):
    path = rec.inside(folder, name)
    return path.is_file() and path.stat().st_size > 0


def _lost(folder, place, have, lost):
    """One finding for each file that a place names and the folder lacks."""
    other = {name.casefold(): name for name in named.there(folder)}
    for name, at in {**lost, **{name: place["file"] for name in have if not _there(folder, name)}}.items():
        near = other.get(name.casefold(), name)
        yield {"kind": "no-such-file", "place": place["id"], "text": name, "advice": "people are sent to this file, and the brand folder has none with something in it"
               + (f"; the folder has {near}, so write the capitals as on the disk" if near != name else "") + (f"; {at} names it" if at != place["file"] else "")}


def needed(folder, data):
    """The files behind every place, so that a copy of the brand carries them, and what a place names and nobody has. A place that cannot be read is named by the check."""
    found = []
    for place in data.get("places", {}).get("seen_in", []):
        try:
            have, lost, _ = _needs(folder, place)
        except KitError:
            continue
        found += [*have, *(name for name in lost if not name.startswith("../"))]
    return list(dict.fromkeys(found))


def _text(folder, place):
    try:
        return rec.inside(folder, place["file"]).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as error:
        raise KitError(f"place {place['id']}: {place['file']} cannot be read: {error}") from None


def _page(folder, place):
    page = onpage.Page()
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


def _pictured(folder, data, place):
    """The pictures that a page loads, or that the lines of a list name."""
    if place["kind"] == "page":
        values = _page(folder, place).loads
    else:
        values = [where for at in _read(folder, place)[0].values() for where in at]
    return [name for name in onpage.files(folder, place["file"], values) if onpage.raster(name)]


def _files_as_parts(folder, data):
    """The part that a picture file is. A finished launch picture is also the photo it was made from, unless the words of that photo are printed on it."""
    found = {onpage.plain(folder, one["file"]): f"{section}/{one['id']}" for section in ("drawings", "pictures") for one in data.get(section, [])}
    labels = {onpage.plain(folder, one["file"]): one["label"] for one in data.get("pictures", []) if "label" in one}
    for row in launch.table(folder, data)["pictures"] if "launch" in data else ():
        source = onpage.plain(folder, row["picture"]) if "picture" in row else None
        if source in labels and not say.holds(" ".join(row["words"]), labels[source]):
            found[onpage.plain(folder, row["file"])] = found[source]
    return found


def _launch(folder, data):
    """What the launch pictures show, as the parts of one more place, and the words that go out with each part."""
    shown, texts = {}, {}
    rows = launch.table(folder, data) if "launch" in data else {"pictures": []}
    known = {one["file"]: f"pictures/{one['id']}" for one in data.get("pictures", [])}
    for row in rows["pictures"]:
        for part in dict.fromkeys([*row["shows"], *([known[row["picture"]]] if row.get("picture") in known else [])]):
            shown.setdefault(part, []).append(row["file"])
            texts.setdefault(part, []).extend((row["file"], text) for text in launch.carried(rows, row["file"]))
    for post in rows.get("posts", []):
        for name in post["pictures"]:
            if name in known:
                shown.setdefault(known[name], []).append(post["id"])
                texts.setdefault(known[name], []).append((post["id"], post["words"]))
    return shown, texts


def _live_text(folder, name):
    """The words of a drawing that holds them as text, or None when it holds none that can be read."""
    try:
        raw = rec.inside(folder, name).read_text(encoding="utf-8")
        root = None if "<!ENTITY" in raw else ElementTree.fromstring(raw)
    except (OSError, UnicodeDecodeError, ElementTree.ParseError):
        return None
    return None if root is None else " ".join("".join(node.itertext()) for node in root.iter() if node.tag.split("}")[-1] == "text").strip() or None


def _on_packs(folder, data):
    """The words on each surface: those that this tool sets from a layout, or else the text in the artwork; nothing when nobody can read them."""
    for surface in data.get("surfaces", []):
        if "layout" in surface:
            try:
                plan = json.loads(rec.inside(folder, surface["layout"]).read_text(encoding="utf-8"))
                lines = [line for item in plan.get("items", []) for line in item.get("lines", [])]
            except (OSError, ValueError, AttributeError, TypeError) as error:
                raise KitError(f"surface {surface['id']}: {surface['layout']} cannot be read: {error}") from None
            yield surface["id"], " ".join(line if isinstance(line, str) else json.dumps(line, ensure_ascii=False) for line in lines)
        elif "artwork" in surface:
            yield surface["id"], _live_text(folder, surface["artwork"])


def check(folder):
    """Read every place, then name what has none, what is unknown, what does not join and what the brand would not say."""
    data = rec.load(folder)
    known, found, seen, words, behind, web = parts(data), [], {}, {}, {}, {}
    places, as_part, nobody = data.get("places", {"seen_in": []}), _files_as_parts(folder, data), []
    found += [{"kind": "no-such-file", "place": f"pictures/{one['id']}", "text": one["file"], "advice": "`pictures` names this file, and the brand folder has none with something in it"}
              for one in data.get("pictures", []) if not _there(folder, one["file"])]
    for place in places["seen_in"]:
        shown, words[place["id"]] = _read(folder, place)
        have, lost, away = _needs(folder, place)
        found += _lost(folder, place, have, lost)
        found += [{"kind": "only-on-this-computer", "place": place["id"], "text": address, "advice": "it works only on this computer or its own network; copy the file into the brand folder and write its path"
                   + (f"; {at} names it" if at != place["file"] else "")} for address, at in away.items() if named.only_here(address)]
        web[place["id"]] = [address for address in away if not named.only_here(address)]
        if rec.inside(folder, ".").as_posix() in _text(folder, place):
            found.append({"kind": "only-on-this-computer", "place": place["id"], "text": place["file"], "advice": "it names a file by its place on this computer; write the path from the brand folder"})
        behind.update(dict.fromkeys(have, place["id"]))
        pictured = _pictured(folder, data, place)
        for name in pictured:
            if name in as_part:
                seen.setdefault(as_part[name], {}).setdefault(place["id"], [name])
        rendered = {onpage.plain(folder, row["file"]) for row in launch.table(folder, data)["pictures"]} if "launch" in data else set()
        found += [{"kind": "picture-nobody-described", "place": place["id"], "text": name,
                   "advice": "people see it there, and the record does not say what it is: write it into `pictures`, with what it shows and how it was made, or into `drawings` when it only decorates"}
                  for name in onpage.unknown(folder, data, pictured) if name not in rendered and name not in as_part]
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
    found += [*_named(data, known, left_out), *_old(folder, data, behind), *_pictures(folder, data, seen, words, texts), *_patterns(folder, data)]
    packs = list(_on_packs(folder, data)) if data.get("voice") else []
    unread = [surface for surface, text in packs if text is None]
    if data.get("voice"):
        found += [{"kind": "refused-words", "place": where, "text": phrase, "advice": "the brand never writes this; see `voice`"}
                  for where, text in [*words.items(), *packs] if text is not None for phrase in say.refused(data["voice"], text)]
    count = {place: sum(place in at for at in seen.values()) for place in listed}
    return {"ok": not found, "parts": len(known), "seen": count, "left_out": left_out, "where": seen, "told": [*_told(folder, data, seen, listed, web),
            *([f"not verified: nobody read the words on {', '.join(unread)}: there is no layout and the artwork holds no live text; read it for what the brand never writes"] if unread else [])], "findings": found}


def _named(data, known, left_out):
    """Names that point at nothing."""
    things = {*known, *(name.split("/", 1)[1] for name in known if "/" in name), *(place["id"] for place in data.get("places", {}).get("seen_in", []))}
    yield from ({"kind": "unknown-part", "place": "places.left_out", "part": part, "advice": f"the record has no such part; {rec.FILE} decides the names"} for part in left_out if part not in known)
    yield from ({"kind": "unknown-part", "place": f"drawings/{one['id']}", "part": name, "advice": "`used_on` names a surface, a thing in `goods` or a place"}
                for one in data.get("drawings", []) for name in one["used_on"] if name not in things)


def _old(folder, data, behind):
    """Rendered pictures that no longer show the print files: those in `pictures`, and every other one that a place sends people to."""
    named_as = {one["file"]: f"pictures/{one['id']}" for one in data.get("pictures", []) if one["made"] == "render"}
    for file in dict.fromkeys([*named_as, *(name for name in behind if name.lower().endswith(PICTURES))]):
        if shots.state(folder, file) == "old":
            yield {"kind": "old-picture", **({"part": named_as[file]} if file in named_as else {"place": behind[file], "text": file}),
                   "advice": "a print file, a colour, a place or a pack changed after it was made; render its scene again and keep it with `scripts/gallery.py`"}


def _pictures(folder, data, seen, words, texts):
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
            for edge, gap in tiles.seams(rec.inside(folder, one["file"])).items():
                yield {"kind": "does-not-join", "part": f"drawings/{one['id']}", "edges": edge, "measured": gap,
                       "advice": "draw what runs over one edge again at the other edge, one tile away"}


def _told(folder, data, seen, listed, web):
    """What this check cannot judge. Each line says what a person must look at."""
    if not listed:
        yield "not verified: nobody has written yet in `places` where people see each part of the kit; the `launch` gate waits for it"
    for one in data.get("drawings", []):
        if one["kind"] == "pattern" and not one["file"].lower().endswith(".svg"):
            yield f"not verified: drawings/{one['id']} is no SVG file, so nobody measured whether it joins; lay four copies side by side and look"
        elif one["kind"] == "pattern":
            yield from (f"not verified: drawings/{one['id']} stops exactly on an edge for {gap} mm, {edge}, and meets nothing there; a stripe may, a drawing that was cut off may not; lay four copies side by side and look"
                        for edge, gap in tiles.stops(rec.inside(folder, one["file"])).items())
    if data.get("drawings"):
        yield f"not verified: whether {', '.join(one['id'] for one in data['drawings'])} can be seen where `used_on` says; look at each thing"
    for one in data.get("pictures", []):
        why = {"no scene": "has no scene beside it", "not signed": "does not carry what it was made from; keep it with `scripts/gallery.py`"}.get(shots.state(folder, one["file"]) if one["made"] == "render" else "")
        if why:
            yield f"not verified: pictures/{one['id']} {why}, so nobody can tell whether it still shows the print files; compare them by eye"
    yield from (f"not verified: {place} sends people to {addresses[0]}{f' and {len(addresses) - 1} more' * (len(addresses) > 1)}, and this check stays offline; open it"
                for place, addresses in web.items() if addresses)
    lists = {place["id"] for place in data.get("places", {}).get("seen_in", []) if place["kind"] == "list"}
    yield from (f"not verified: {place} shows pictures/{one['id']}; look there for its words: {one['label']}"
                for one in data.get("pictures", []) if "label" in one for place in seen.get(f"pictures/{one['id']}", {}) if place in lists)
