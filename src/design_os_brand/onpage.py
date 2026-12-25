"""What a person meets on a page: the parts it names, the words it says and the pictures it loads. And which pictures the brand knows about.

A link that waits for a click shows nothing by itself, and neither does a `template` or a `hidden` element.
"""
import posixpath
import re
import unicodedata
from html.parser import HTMLParser
from xml.etree import ElementTree

from PIL import Image

from design_os_brand import launch, named, record as rec, shots, words

SILENT = ("script", "style", "template")
INSIDE = ("a", "abbr", "b", "bdi", "cite", "code", "em", "font", "i", "mark", "s", "small", "span", "strong", "sub", "sup", "tspan", "u", "wbr")   # these do not end a word
QUIET = re.compile(r"display\s*:\s*none|visibility\s*:\s*hidden", re.I)       # on the element itself; what a style sheet hides stays unknown
EMPTY = ("area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr")
SHOWS = ("src", "srcset", "poster", "data", "style")                            # what a browser loads without a click
RASTER = (".jpg", ".jpeg", ".png", ".webp", ".gif", ".avif", ".heic", ".heif", ".tif", ".tiff", ".bmp")


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts, self.words, self.aside, self.open, self.loads = {}, [], [], [], []      # aside: words that nobody sees beside a picture

    def handle_starttag(self, tag, attrs):
        have = dict(attrs)
        hidden = tag == "template" or "hidden" in have or any(quiet == "hidden" for _, quiet, _ in self.open)
        unseen = "hidden" if hidden else tag in SILENT or any(quiet for _, quiet, _ in self.open)
        for part in (have.get("data-part") or "").split() * (not unseen):
            self.parts.setdefault(part, []).append(have.get("id") or tag)
        if not hidden:
            link = ("href", "xlink:href") if tag in ("image", "use") or tag == "link" and "stylesheet" in (have.get("rel") or "").lower() else ()
            self.loads += [have[name] for name in (*SHOWS, *link) if have.get(name)]
        self.aside += [have[name] for name in ("alt", "title", "aria-label", "content", "placeholder") if have.get(name)]
        self.words += [" "] * (tag not in INSIDE)
        if tag not in EMPTY:
            self.open.append((tag, unseen, tag == "title" or bool(QUIET.search(have.get("style") or ""))))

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
        if not any(quiet for _, quiet, _ in self.open):
            (self.aside if any(away for _, _, away in self.open) else self.words).append(data)
        elif self.open[-1][0] == "style" and not any(quiet == "hidden" for _, quiet, _ in self.open):
            self.loads += [" ".join(pair) for pair in named.IN_STYLE.findall(data)]


def raster(name):
    return name.lower().endswith(RASTER)


def files(folder, name, values):
    """Every file that these values load, from the folder of `name`, with what a style or a drawing among them loads in turn."""
    there, found, left = named.there(folder), {}, [(posixpath.dirname(name), values)]
    while left:
        base, said = left.pop()
        for one in named.matches(folder, base, "\n".join(said), there):
            if one not in found:
                found[one] = True
                if one.lower().endswith((".css", ".svg")):
                    inner = named.content(folder, one)
                    left.append((posixpath.dirname(one), [named.loads(one, inner)]))
    return list(found)


def drawn_from(folder, data, names):
    """The drawing behind each drawn picture among these files and those of the posts. A copy of the brand needs it to know that the brand made the picture."""
    try:
        posts = [name for post in launch.table(folder, data).get("posts", []) for name in post["pictures"]] if "launch" in data else []
    except launch.LaunchError:                                       # the launch check says why
        posts = []
    twins = (posixpath.splitext(name)[0] + ".svg" for name in [*names, *posts] if raster(name))
    return [name for name in twins if rec.inside(folder, name).is_file()]


def signed(folder, name):
    """Whether the picture carries the hash that `scripts/gallery.py` writes into a render."""
    try:
        with Image.open(rec.inside(folder, name)) as image:
            return bool(re.fullmatch(rb"[0-9a-f]{64}", image.info.get("comment", b"")))
    except (OSError, ValueError, TypeError):
        return False


def plain(folder, name):
    """One spelling for a file, however the record writes it."""
    return unicodedata.normalize("NFC", rec.inside(folder, name).relative_to(rec.inside(folder, ".")).as_posix())


def unknown(folder, data, names):
    """The pictures among these files about which the brand says nothing: not in `pictures` or `drawings`, and not made by the brand itself."""
    records = [*data.get("pictures", []), *data.get("drawings", []), *data.get("goods", [])]
    known = {one["file"] for one in records if "file" in one} | {print_["file"] for thing in data.get("goods", []) for print_ in thing["prints"]}
    known |= {surface["artwork"] for surface in data.get("surfaces", []) if "artwork" in surface}
    mark = data.get("mark", {})                                  # the brand's own, also when it is a picture file
    known |= {name for name in (mark.get("master"), *(form["file"] for form in mark.get("forms", [])), data.get("today", {}).get("mark")) if name}
    known = {plain(folder, name) for name in known}
    there = set(named.there(folder))
    posters = {posixpath.splitext(plain(folder, one["file"]))[0] for one in data.get("motion", {}).get("films", [])}
    return [name for name in names if raster(name) and name not in known and posixpath.splitext(name)[0] not in posters
            and posixpath.splitext(name)[0] + ".svg" not in there and shots.scene_of(folder, name) is None and not signed(folder, name)]


def as_parts(folder, data):
    """The part that a picture file is. A finished launch picture is also the photo it was made from, unless the words of that photo are printed on it."""
    found = {plain(folder, one["file"]): f"{section}/{one['id']}" for section in ("drawings", "pictures") for one in data.get(section, [])}
    labels = {plain(folder, one["file"]): one["label"] for one in data.get("pictures", []) if "label" in one}
    for row in launch.table(folder, data)["pictures"] if "launch" in data else ():
        source = plain(folder, row["picture"]) if "picture" in row else None
        if source in labels and not words.holds(" ".join(row["words"]), labels[source]):
            found[plain(folder, row["file"])] = found[source]
    return found


def live_text(folder, name):
    """The words of a drawing that holds them as text, or None when it holds none that can be read."""
    try:
        raw = rec.inside(folder, name).read_text(encoding="utf-8")
        root = None if "<!ENTITY" in raw else ElementTree.fromstring(raw)
    except (OSError, UnicodeDecodeError, ElementTree.ParseError):
        return None
    return None if root is None else " ".join("".join(node.itertext()) for node in root.iter() if node.tag.split("}")[-1] == "text").strip() or None
