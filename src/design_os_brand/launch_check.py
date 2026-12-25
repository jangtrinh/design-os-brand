"""What is wrong with the launch pictures and the posts, what nobody could judge, and what each post still waits for."""
from datetime import datetime, timedelta, timezone

from design_os_brand import blanks, compose, gates, kit, launch, limits, record as rec, onpage, words

SEEN_WIDE = 390                                                 # a phone in points; only for sizes that are told, nothing is judged by it


def _picture(folder, data, row, note):
    """What is wrong with one finished picture."""
    path, size = rec.inside(folder, row["file"]), launch.size_of(row)
    missing = launch.lacks(folder, data, row)
    if missing:
        yield from ({"kind": "cannot-be-made", "advice": line} for line in missing)
        return
    if not path.is_file() or not note:
        yield {"kind": "not-made", "advice": "run `python studio/launch.py BRAND`"}
        return
    measured = " ".join(one["what"] for one in note["boxes"] if "size" in one).split() == " ".join(row["words"]).split()
    measured &= (row.get("mark") == "none") != any("size" not in one for one in note["boxes"])
    edited = "seal" in note and note["seal"] != launch.seal(note)                 # the measured numbers are bound to the picture and the table
    if edited or note["sha256"] != rec.digest(path) or note["from"] == launch.digest(folder, data, row) and not measured:
        yield {"kind": "changed-by-hand", "advice": "change the table and make the picture again; a picture or a list that is edited by hand is lost at the next change"}
        return
    if note["from"] != launch.digest(folder, data, row):
        yield {"kind": "old-picture", "advice": "the table, a colour, the mark or the photo changed; run `python studio/launch.py BRAND`"}
        return
    px = launch.opened(path)
    if px != size["px"]:
        yield {"kind": "wrong-size", "measured": px, "advice": f"{size['from']} asks for {size['px'][0]} x {size['px'][1]} px"}
        return
    yield from _boxes(data, row, note, size, px)
    if note.get("stretched", 0) > 1:
        yield {"kind": "soft-picture", "measured": note["stretched"], "advice": "the photo has fewer pixels than the place it fills; render or take a larger one"}


def _boxes(data, row, note, size, px):
    """The words and the mark: inside what the app leaves free, dark or light enough, and the mark as wide as the record asks."""
    top, right, bottom, left = size["safe"]
    room = (left * px[0], top * px[1], (1 - right) * px[0], (1 - bottom) * px[1])
    for one in note["boxes"]:
        (x0, y0, x1, y1), is_mark = one["box"], "size" not in one
        if x0 < room[0] - 1 or y0 < room[1] - 1 or x1 > room[2] + 1 or y1 > room[3] + 1:
            yield {"kind": "outside-the-safe-area", "text": one["what"], "advice": f"the app covers this part of the picture; see {size['from']}"}
        least = limits.pick("contrast-graphic" if is_mark else "contrast-text", "screen")
        clear = min(_inks(data, row, one)[0].values(), default=None) if is_mark else one.get("contrast", 0)
        if clear is not None and clear < least["value"]:
            yield {"kind": "contrast", "text": one["what"], "measured": clear, "limit": least,
                   "advice": "the picture behind this is too near its colour; move it, crop another part, or take a plain ground"}
        if is_mark and x1 - x0 < data["mark"]["min_width_px"] - 0.5:
            yield {"kind": "small-mark", "measured": round(x1 - x0), "limit": data["mark"]["min_width_px"], "advice": "the record asks for a wider mark; raise `mark_share`, or write \"mark\": \"none\""}


def _inks(data, row, one):
    """The colours of a mark whose contrast counts, and the others. `mark.name_in` names the colour that carries the name in the master. In a form of the mark,
    and without `name_in`, every colour counts."""
    inks = one.get("inks", {})
    if row.get("mark_form"):
        return inks, {}
    name = next((compose.hex_of(colour["srgb"]).lower() for colour in data["colours"] if colour["role"] == data["mark"].get("name_in")), None)
    counts = {ink: ratio for ink, ratio in inks.items() if ink == name} or inks
    return counts, {ink: ratio for ink, ratio in inks.items() if ink not in counts}


def _measured(row, note):
    """How large the smallest words and the mark are on a phone, in points."""
    scale = row["size"].get("seen_wide", SEEN_WIDE) / launch.size_of(row)["px"][0]
    said = [one["size"] * scale for one in note.get("boxes", []) if "size" in one]
    marks = [(one["box"][2] - one["box"][0]) * scale for one in note.get("boxes", []) if "size" not in one]
    return {**({"smallest_words_px_on_a_phone": round(min(said), 1)} if said else {}), **({"mark_px_on_a_phone": round(marks[0], 1)} if marks else {})}


def _numbers(rows):
    """(where, number, unit, whether a fact says the same, the fact without a unit that covers it) for each number that people will read."""
    known = {pair: fact["says"] for fact in rows["facts"] for pair in words.numbers(fact["says"])}
    for where, text in _said(rows):
        for number, unit in words.numbers(blanks.BLANK.sub(" . ", text)):
            yield where, number, unit, (number, unit) in known, None if unit in words.MEASURES else known.get((number, ""))


def _facts(rows):
    """Numbers and blanks. A number is matched with what it counts, so 50 g is no source for 50 people, and a sign or a unit must be the same."""
    for fact in rows["facts"]:
        for name in blanks.BLANK.findall(f"{fact['says']} {fact['from']}"):
            yield {"kind": "blank-in-a-fact", "place": "facts", "text": name, "advice": "a fact with a blank is no source; take it out until somebody knows it"}
    known = [pair for fact in rows["facts"] for pair in words.numbers(fact["says"])]
    for where, number, unit, same, bare in _numbers(rows):
        if not same and bare is None:
            near = [f"{number} {other}".strip() for n, other in known if n == number]
            yield {"kind": "number-without-source", "place": where, "text": f"{number} {unit}".strip(),
                   "advice": f"{'the facts only have ' + ', '.join(near) + '; ' if near else ''}write it into `facts` with where it was read, or take it out"}


def _said(rows):
    """Every text people will read, with where it stands."""
    return [(row["file"], ". ".join(row["words"])) for row in rows["pictures"]] + [(post["id"], post["words"]) for post in rows.get("posts", [])]


def _posts(folder, data, rows):
    made = {row["file"] for row in rows["pictures"]}
    for post in rows.get("posts", []):
        for name in post["pictures"]:
            path = rec.inside(folder, name)
            if name not in made and not path.is_file():
                yield {"kind": "no-picture", "place": post["id"], "text": name, "advice": "the table makes no such picture"}
            elif name not in made and not launch.opened(path):
                yield {"kind": "not-a-picture", "place": post["id"], "text": name, "advice": "a post carries a picture file such as .jpg or .png"}
            elif name not in made and onpage.unknown(folder, data, [onpage.plain(folder, name)]):
                yield {"kind": "picture-nobody-described", "place": post["id"], "text": name, "advice": "write it into `pictures`: what it shows, how it was made, and who in it said yes"}
        met, known = post.get("met"), [*data["identity"]["owners"], post["posted_by"]]
        if met and met["on"] > datetime.now(timezone(timedelta(hours=14))).date().isoformat():   # no clock on earth is further ahead
            yield {"kind": "met-on-a-day-to-come", "place": post["id"], "text": met["on"], "advice": "nobody can have said it yet; write the day on which the person said it"}
        if met and met["who"] not in known:
            yield {"kind": "nobody-we-know", "place": post["id"], "text": met["who"], "advice": f"only a person can say that a need is met: {', '.join(dict.fromkeys(known))}"}
        if met and set(met["needs"]) - set(post["needs"]):
            yield {"kind": "met-something-else", "place": post["id"], "text": "; ".join(sorted(set(met["needs"]) - set(post["needs"]))), "advice": "`met` repeats needs by their own words; ask the person again when a need changed"}


def _parts(data, rows):
    known, declared = set(kit.parts(data)), {one["file"] for one in data.get("pictures", [])}
    for row in rows["pictures"]:
        yield from ({"kind": "unknown-part", "place": row["file"], "part": part, "advice": f"the record has no such part; {rec.FILE} decides the names"} for part in row["shows"] if part not in known)
        if "picture" in row and row["picture"] not in declared and not row["picture"].lower().endswith(".svg"):
            yield {"kind": "picture-nobody-described", "place": row["file"], "text": row["picture"],
                   "advice": "write it into `pictures`: what it shows, how it was made, and who in it said yes"}
        yield from ({"kind": "blank-in-picture", "place": row["file"], "text": name, "advice": "a picture cannot wait for a fact; leave the line out until somebody knows it"}
                    for name in blanks.BLANK.findall(" ".join(row["words"])))


def check(folder):
    data = rec.load(folder)
    rows, notes = launch.table(folder, data), launch.made(folder, data)
    found = [{"place": row["file"], **one} for row in rows["pictures"] for one in _picture(folder, data, row, notes.get(row["file"]))]
    found += [*_parts(data, rows), *_posts(folder, data, rows), *_facts(rows)]
    if data.get("voice"):
        found += [{"kind": "refused-words", "place": where, "text": phrase, "advice": "the brand never writes this; see `voice`"}
                  for where, text in _said(rows) for phrase in words.refused(data["voice"], text)]
    measured = {row["file"]: _measured(row, notes.get(row["file"], {})) for row in rows["pictures"]}
    wait, wrong = {post["id"]: launch.waiting(post) for post in rows.get("posts", [])}, {one["place"] for one in found}
    faulty = [post["id"] for post in rows.get("posts", []) if wrong & {post["id"], "facts", *post["pictures"]}]
    return {"ok": not found, "pictures": len(rows["pictures"]), "posts": len(wait), "days": launch.days(rows), "waiting": {name: why for name, why in wait.items() if why}, "faulty": faulty,
            "nothing_open": [name for name, why in wait.items() if not why and name not in faulty], "measured": measured, "told": _told(data, rows, notes, wait, measured), "findings": found}


def held(folder):
    """For each post, everything that still stands before it: a blank, a need, a fault, the owner's gate. An empty list means that a person may post it."""
    data, result = rec.load(folder), check(folder)
    gate = next(row for row in gates.status(folder) if row["gate"] == gates.LAUNCH)
    for post in launch.table(folder, data).get("posts", []):
        yield post["id"], {"waits": result["waiting"].get(post["id"], []), "faults": [one for one in result["findings"] if one["place"] in (post["id"], "facts", *post["pictures"])],
                           "gate": "" if gate["state"] == "approved" else gate["state"]}


def _told(data, rows, notes, wait, measured):
    """What a person must know although nothing is wrong with it."""
    lines = [f"{name}: on a phone the smallest words are {one['smallest_words_px_on_a_phone']} px high" + (f" and the mark {one['mark_px_on_a_phone']} px wide" if "mark_px_on_a_phone" in one else "")
             for name, one in measured.items() if "smallest_words_px_on_a_phone" in one]
    lines += [f"not verified: {row['file']}, no source says what an app covers on {launch.size_of(row)['from']}; look at it in the app" for row in rows["pictures"] if not launch.size_of(row)["told"]]
    lines += [f"not verified: {row['file']}, the part of the mark in {ink} is weak on this picture, contrast {ratio}; the record says that the name is in `{data['mark']['name_in']}`, and only an eye can tell whether that is so"
              for row in rows["pictures"] for one in notes.get(row["file"], {}).get("boxes", []) if "inks" in one
              for ink, ratio in _inks(data, row, one)[1].items() if ratio < limits.pick("contrast-graphic", "screen")["value"]]
    lines += [f"not verified: {row['file']}, nobody measured whether the mark can be seen: it is no SVG file, or an older version of the tool made the picture; make it again with `python studio/launch.py`" for row in rows["pictures"]
              if row.get("mark") != "none" and any("size" not in one and "inks" not in one for one in notes.get(row["file"], {}).get("boxes", []))]
    lines += [f"not verified: {where}, `{f'{number} {unit}'.strip()}` is covered by the fact \"{bare}\", which does not say {number} of what; read the two together"
              for where, number, unit, same, bare in _numbers(rows) if bare is not None and not (same and unit) and not set("/:") & set(number)]
    older = [row["file"] for row in rows["pictures"] if row["file"] in notes and "seal" not in notes[row["file"]]]
    lines += [f"not verified: {', '.join(older)}, made by an older version of the tool, so nobody can tell whether the numbers in {launch.MADE} were edited; make the pictures again"] if older else []
    lines += [f"not verified: {where}, the number written as `{one}` has no fact to be matched with" for where, text in _said(rows) for one in words.number_words(text)]
    return lines + [f"{name} waits for: {'; '.join(why)}" for name, why in wait.items() if why]
