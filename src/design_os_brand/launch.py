"""The launch table: one file with every picture and every post, and what must be true before each post goes out.

studio/launch.py makes the pictures from the table and writes what it measured into made.json beside them. This check reads both. It never posts.
"""
import hashlib
import json
import re
from datetime import date, timedelta
from importlib import resources

from PIL import Image

from design_os_brand import blanks, kit, limits, record as rec, schema as schema_checker

MADE = "made.json"
NUMBER = re.compile(r"\d+(?:[.,:/]\d+)*")
SEEN_WIDE = 390                                                 # a phone in points; only for the size that is told, nothing is judged by it


class LaunchError(Exception):
    """The launch table cannot be read. The message says what to do."""


def schema():
    return json.loads(resources.files("design_os_brand").joinpath("data/launch.schema.json").read_text(encoding="utf-8"))


def table(folder, data=None):
    """The table of a brand, or an error that lists every problem in it."""
    data = data or rec.load(folder)
    if "launch" not in data:
        raise LaunchError(f"{rec.FILE} names no launch table; write \"launch\": \"launch/launch.json\"")
    path = rec.inside(folder, data["launch"])
    try:
        rows = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise LaunchError(f"{data['launch']} cannot be read: {error}") from None
    found = schema_checker.check(schema(), rows)
    if not found:
        for name, key in (("pictures", "file"), ("posts", "id")):
            seen = [row[key] for row in rows.get(name, [])]
            found += [f"/{name}: {key} '{one}' is used twice" for one in dict.fromkeys(seen) if seen.count(one) > 1]
    if found:
        raise LaunchError(f"{data['launch']} has problems:\n  " + "\n  ".join(found))
    return rows


def size_of(row):
    """Width, height and the free edges as shares (top, right, bottom, left), with where the numbers come from."""
    size, known = row["size"], limits.table()
    if "limit" in size:
        name = f"picture-{size['limit']}"
        if f"{name}-width" not in known:
            names = sorted({key.removeprefix("picture-").removesuffix("-width") for key in known if key.startswith("picture-") and key.endswith("-width")})
            raise LaunchError(f"{row['file']}: no sourced size called {size['limit']}; there are {', '.join(names)}, or write px and from")
        px, source = [round(float(known[f"{name}-{side}"]["value"])) for side in ("width", "height")], name
        edges = [float(known[f"{name}-safe-{side}"]["value"]) / 100 if f"{name}-safe-{side}" in known else 0 for side in ("top", "side", "bottom", "side")]
    elif "px" in size and "from" in size:
        px, source, edges = size["px"], size["from"], [0] * 4
    else:
        raise LaunchError(f"{row['file']}: `size` needs a sourced `limit`, or `px` with `from`: the page where the size was read, and the day")
    return {"px": px, "from": source, "safe": [max(own, sourced) for own, sourced in zip(size.get("safe", [0] * 4), edges)]}


def lacks(folder, data, row):
    """What must be there before this picture can be made, one line each."""
    roles = {one["role"] for one in data["colours"]}
    lines = [f"`{key}` is {row[key]}, and no colour has that role" for key in ("ink", "ground") if key in row and row[key] not in roles]
    for name in dict.fromkeys([data["mark"]["master"], *([row["picture"]] if "picture" in row else [])]):
        path = rec.inside(folder, name)
        if not path.is_file():
            lines.append(f"{name} is not there")
        elif path.suffix.lower() == ".svg" and "viewBox" not in path.read_text(encoding="utf-8", errors="replace"):
            lines.append(f"{name} has no viewBox, so its size is not known")
    return lines


def digest(folder, data, row):
    """What a picture is made from. When any of it changes, the picture is old."""
    files = [data["mark"]["master"], *(face["file"] for face in data["type"]), *([row["picture"]] if "picture" in row else [])]
    said = json.dumps([row, size_of(row), data["colours"], data["mark"]["clear_space"]], ensure_ascii=False, sort_keys=True)
    parts = [said.encode(), *(rec.inside(folder, name).read_bytes() for name in files)]
    return hashlib.sha256(b"".join(hashlib.sha256(part).digest() for part in parts)).hexdigest()


def made_file(data):
    return data["launch"].rpartition("/")[0] + "/" * ("/" in data["launch"]) + MADE


def _made(folder, data):
    path = rec.inside(folder, made_file(data))
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}


def _picture(folder, data, row, made):
    """What is wrong with one finished picture."""
    path, size, note = rec.inside(folder, row["file"]), size_of(row), made.get(row["file"])
    missing = lacks(folder, data, row)
    if missing:
        yield from ({"kind": "cannot-be-made", "advice": line} for line in missing)
        return
    if not path.is_file() or not note:
        yield {"kind": "not-made", "advice": "run `python studio/launch.py BRAND`"}
        return
    if note["sha256"] != rec.digest(path):
        yield {"kind": "changed-by-hand", "advice": "change the table and make the picture again; a picture that is edited by hand is lost at the next change"}
        return
    if note["from"] != digest(folder, data, row):
        yield {"kind": "old-picture", "advice": "the table, a colour, the mark or the photo changed; run `python studio/launch.py BRAND`"}
        return
    with Image.open(path) as shot:
        px = list(shot.size)
    if px != size["px"]:
        yield {"kind": "wrong-size", "measured": px, "advice": f"{size['from']} asks for {size['px'][0]} x {size['px'][1]} px"}
        return
    top, right, bottom, left = size["safe"]
    room = (left * px[0], top * px[1], (1 - right) * px[0], (1 - bottom) * px[1])
    for one in note["boxes"]:
        x0, y0, x1, y1 = one["box"]
        if x0 < room[0] - 1 or y0 < room[1] - 1 or x1 > room[2] + 1 or y1 > room[3] + 1:
            yield {"kind": "outside-the-safe-area", "text": one["what"], "advice": f"the app covers this part of the picture; see {size['from']}"}
        if "contrast" in one:
            least = limits.pick("contrast-text", "screen")
            if one["contrast"] < least["value"]:
                yield {"kind": "contrast", "text": one["what"], "measured": one["contrast"], "limit": least,
                       "advice": "the picture behind these words is too near their colour; move the words, crop another part, or take a plain ground"}
    if note.get("stretched", 0) > 1:
        yield {"kind": "soft-picture", "measured": note["stretched"], "advice": "the photo has fewer pixels than the place it fills; render or take a larger one"}


def _said(rows):
    """Every text people will read, with where it stands."""
    for row in rows["pictures"]:
        yield row["file"], " ".join(row["words"])
    for post in rows.get("posts", []):
        yield post["id"], post["words"]


def _numbers(rows):
    known = {number for fact in rows["facts"] for number in NUMBER.findall(fact["says"])}
    for where, text in _said(rows):
        for number in dict.fromkeys(NUMBER.findall(blanks.BLANK.sub("", text))):
            if number not in known:
                yield {"kind": "number-without-source", "place": where, "text": number, "advice": "write it into `facts` with where it was read, or take it out"}


def waiting(post):
    """Why a post cannot go out yet. An agent never fills `met`: a person says so."""
    open_ = [f"blank {name}" for name in dict.fromkeys(blanks.BLANK.findall(post["words"]))]
    return open_ + ([] if "met" in post else post["needs"])


def days(rows):
    """Each post with its real day, when the launch day is known."""
    first = date.fromisoformat(rows["day"]) if "day" in rows else None
    return {post["id"]: (first + timedelta(days=post["day"])).isoformat() if first else f"day {post['day']:+d}" if post["day"] else "launch day"
            for post in rows.get("posts", [])}


def check(folder):
    data = rec.load(folder)
    rows, made, found, told = table(folder, data), _made(folder, data), [], {}
    known = set(kit.parts(data))
    for row in rows["pictures"]:
        found += [{"place": row["file"], **one} for one in _picture(folder, data, row, made)]
        found += [{"kind": "unknown-part", "place": row["file"], "part": part, "advice": f"the record has no such part; {rec.FILE} decides the names"}
                  for part in row["shows"] if part not in known]
        found += [{"kind": "blank-in-picture", "place": row["file"], "text": name, "advice": "a picture cannot wait for a fact; leave the line out until somebody knows it"}
                  for name in blanks.BLANK.findall(" ".join(row["words"]))]
        words = [one for one in made.get(row["file"], {}).get("boxes", []) if "contrast" in one]
        if words:
            told[row["file"]] = {"smallest_words_px_on_a_phone": round(min(one["size"] for one in words) * row["size"].get("seen_wide", SEEN_WIDE) / size_of(row)["px"][0], 1)}
    files = {row["file"] for row in rows["pictures"]}
    found += [{"kind": "no-picture", "place": post["id"], "text": name, "advice": "the table makes no such picture"}
              for post in rows.get("posts", []) for name in post["pictures"] if name not in files and not rec.inside(folder, name).is_file()]
    found += _numbers(rows)
    if data.get("voice"):
        found += [{"kind": "refused-words", "place": where, "text": phrase, "advice": "the brand never writes this; see `voice`"}
                  for where, text in _said(rows) for phrase in kit.refused(data["voice"], text)]
    wait = {post["id"]: waiting(post) for post in rows.get("posts", [])}
    return {"ok": not found, "pictures": len(files), "posts": len(wait), "days": days(rows), "waiting": {k: v for k, v in wait.items() if v},
            "may_go_out": [k for k, v in wait.items() if not v], "measured": told, "findings": found}
