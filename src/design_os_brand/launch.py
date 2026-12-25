"""The launch table: one file with every picture and every post, and what must be true before each post goes out.

studio/launch.py makes the pictures from the table and writes what it measured into made.json beside them. The check `launch` reads both. It never posts.
"""
import hashlib
import json
from datetime import date, timedelta
from importlib import resources
from math import isfinite
from posixpath import commonpath, dirname, normpath, relpath

from PIL import Image, UnidentifiedImageError

from design_os_brand import blanks, limits, record as rec, schema as schema_checker

MADE = "made.json"


class LaunchError(Exception):
    """The launch table cannot be read. The message says what to do."""


def schema():
    return json.loads(resources.files("design_os_brand").joinpath("data/launch.schema.json").read_text(encoding="utf-8"))


def _once(pairs):
    names = [name for name, _ in pairs]
    twice = next((name for name in names if names.count(name) > 1), None)
    if twice:
        raise ValueError(f"`{twice}` is written twice, and only one of the two would count")
    return dict(pairs)


def _number(text):
    if not isfinite(float(text)):
        raise ValueError(f"{text} is no number; write the real one")
    return float(text)


def _texts(value):
    if isinstance(value, str):
        yield value
    for one in value.values() if isinstance(value, dict) else value if isinstance(value, list) else ():
        yield from _texts(one)


def _name(path):
    return normpath(path).casefold()


def _problems(data, rows):
    for name, key in (("pictures", "file"), ("posts", "id")):
        seen = [row[key] for row in rows.get(name, [])]
        yield from (f"/{name}: {key} '{one}' is used twice" for one in dict.fromkeys(seen) if seen.count(one) > 1)
    sources = {_name(text) for part, value in data.items() if part not in ("approvals", "launch") for text in _texts(value)} | {_name(row["picture"]) for row in rows["pictures"] if "picture" in row}
    yield from (f"/pictures: {row['file']} is also a source; the finished picture would overwrite it, so give it a name of its own" for row in rows["pictures"] if _name(row["file"]) in sources)
    for place, day in [("/day", rows.get("day")), *((f"/posts/{post['id']}/met/on", post["met"]["on"]) for post in rows.get("posts", []) if "met" in post)]:
        try:
            date.fromisoformat(day or "2026-01-01")
        except ValueError:
            yield f"{place}: {day} is not a day of the calendar"
    for post in rows.get("posts", []):
        try:
            date.fromisoformat(rows.get("day") or "2026-01-01") + timedelta(days=int(post["day"]))
        except OverflowError:
            yield f"/posts/{post['id']}/day: {post['day']} days from the launch day is past the last day of the calendar; correct `day`"
        except ValueError:
            pass                                                    # named above
    yield from (f"/posts/{post['id']}/met/{key}: nobody can read this; write down what the person said, in their own words"
                for post in rows.get("posts", []) if "met" in post for key in ("who", "words") if not any(one.isalnum() for one in post["met"][key]))


def table(folder, data=None):
    """The table of a brand, or an error that lists every problem in it."""
    data = data or rec.load(folder)
    if "launch" not in data:
        raise LaunchError(f"{rec.FILE} names no launch table; write \"launch\": \"launch/launch.json\"")
    try:
        rows = json.loads(rec.inside(folder, data["launch"]).read_text(encoding="utf-8"), object_pairs_hook=_once, parse_float=_number, parse_constant=_number)
    except (OSError, ValueError) as error:
        raise LaunchError(f"{data['launch']} cannot be read: {error}") from None
    found = schema_checker.check(schema(), rows) or list(_problems(data, rows))
    if _name(data["launch"]) == _name(made_file(data)):
        raise LaunchError(f"{data['launch']} is the name under which this tool writes its own list; give the table another name, such as launch.json")
    if found:
        raise LaunchError(f"{data['launch']} has problems:\n  " + "\n  ".join(found))
    for post in rows.get("posts", []):
        post["day"] = int(post["day"])
    return rows


def handed(names):
    """Where each picture goes when it leaves the brand folder: its own path without the folders that all of them share, so that two never meet."""
    plain = {name: normpath(name) for name in names}
    shared = commonpath([dirname(path) or "." for path in plain.values()]) if plain else ""
    return {name: relpath(path, shared or ".") for name, path in plain.items()}


def size_of(row):
    """Width, height and the free edges as shares (top, right, bottom, left), with where the numbers come from. `told` is false when nobody says what an app covers."""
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
    return {"px": px, "from": source, "safe": [max(own, sourced) for own, sourced in zip(size.get("safe", [0] * 4), edges)], "told": "safe" in size or any(edges)}


def opened(path):
    """The size of a picture file, or nothing when it is no picture."""
    try:
        with Image.open(path) as shot:
            return list(shot.size)
    except (OSError, UnidentifiedImageError, Image.DecompressionBombError):
        return None


def mark_file(data, row):
    """The mark on this picture: the master, or the form that `mark_form` names, for a ground where the master cannot be seen."""
    return next((form["file"] for form in data["mark"].get("forms", []) if form["id"] == row.get("mark_form")), data["mark"]["master"])


def lacks(folder, data, row):
    """What must be there before this picture can be made, one line each."""
    roles, forms = {one["role"] for one in data["colours"]}, [form["id"] for form in data["mark"].get("forms", [])]
    lines = [f"`{key}` is {row[key]}, and no colour has that role" for key in ("ink", "ground") if key in row and row[key] not in roles]
    lines += [f"`mark_form` is {row['mark_form']}, and the mark has no form with that id"] if "mark_form" in row and row["mark_form"] not in forms else []
    lines += [f"{name} is not there" for name in dict.fromkeys(face["file"] for face in data["type"]) if not rec.inside(folder, name).is_file()]
    for name in dict.fromkeys([mark_file(data, row), *([row["picture"]] if "picture" in row else [])]):
        path = rec.inside(folder, name)
        if not path.is_file():
            lines.append(f"{name} is not there")
        elif path.suffix.lower() == ".svg" and "viewBox" not in path.read_text(encoding="utf-8", errors="replace"):
            lines.append(f"{name} has no viewBox, so its size is not known")
        elif path.suffix.lower() != ".svg" and not opened(path):
            lines.append(f"{name} is no picture that can be opened")
    return lines


def digest(folder, data, row):
    """What a picture is made from. When any of it changes, the picture is old."""
    files = [mark_file(data, row), *(face["file"] for face in data["type"]), *([row["picture"]] if "picture" in row else [])]
    said = json.dumps([row, size_of(row), data["colours"], data["mark"]["clear_space"]], ensure_ascii=False, sort_keys=True)
    parts = [said.encode(), *(rec.inside(folder, name).read_bytes() for name in files)]
    return hashlib.sha256(b"".join(hashlib.sha256(part).digest() for part in parts)).hexdigest()


def seal(note):
    """One hash over everything that is written down about a picture, so that a number edited by hand is seen."""
    return rec.canonical_digest({key: value for key, value in note.items() if key != "seal"})


def made_file(data):
    return data["launch"].rpartition("/")[0] + "/" * ("/" in data["launch"]) + MADE


def made(folder, data):
    """What studio/launch.py wrote about each picture. A file that nobody can read counts as nothing made."""
    try:
        notes = json.loads(rec.inside(folder, made_file(data)).read_text(encoding="utf-8"))
        return {name: note for name, note in notes.items() if {"from", "sha256"} <= set(note) and all(len(one["box"]) == 4 and one["what"] for one in note["boxes"])}
    except (OSError, ValueError, AttributeError, TypeError, KeyError):
        return {}


def files(folder, data):
    """The table, the list of what was made, each finished picture, each photo that a picture starts from, and every other picture of a post."""
    rows = table(folder, data)
    return list(dict.fromkeys([data["launch"], made_file(data), *(row[key] for row in rows["pictures"] for key in ("file", "picture") if key in row),
                               *(name for post in rows.get("posts", []) for name in post["pictures"])]))


def approved(folder, data):
    """The table without what people confirm later, so that an approval lasts while the posts go out one by one."""
    path = rec.inside(folder, data["launch"])
    try:
        rows = json.loads(path.read_text(encoding="utf-8"))
        return rec.canonical_digest({**rows, "posts": [{key: value for key, value in post.items() if key != "met"} for post in rows.get("posts", [])]})
    except (ValueError, TypeError, AttributeError):
        return rec.digest(path)                                     # a table that nobody can read is not the one the owner saw


def carried(rows, name):
    """All the words that stand on a picture or beside it, one text for each way people meet it."""
    own = " ".join(next((row["words"] for row in rows["pictures"] if row["file"] == name), []))
    return [f"{own} {post['words']}" for post in rows.get("posts", []) if name in post["pictures"]] or [own]


def waiting(post):
    """Why a post cannot go out yet. An agent never fills `met`: a person says so, for each need by its own words."""
    open_ = [f"blank {name}" for name in dict.fromkeys(blanks.BLANK.findall(post["words"]))]
    return open_ + [need for need in post["needs"] if need not in post.get("met", {}).get("needs", [])]


def days(rows):
    """Each post with its real day, when the launch day is known."""
    first = date.fromisoformat(rows["day"]) if "day" in rows else None
    return {post["id"]: (first + timedelta(days=post["day"])).isoformat() if first else f"day {post['day']:+d}" if post["day"] else "launch day"
            for post in rows.get("posts", [])}
