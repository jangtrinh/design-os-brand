"""What a page plays, and the style and script that it moves by. `motion` asks whether any of it flashes and whether the page can stand still."""
import base64
import io
import posixpath
import re
from html.parser import HTMLParser
from urllib.parse import unquote

from PIL import Image

from design_os_brand import flashes, named, record as rec

MOVES = re.compile(r"""@keyframes|\banimation(-name)?\s*:|\btransition(-property)?\s*:|\.style\.(?:transition|animation)|(?:setProperty\(|style\[)\s*["'`](?:transition|animation)"""
                   r"|\.animate\(|requestAnimationFrame|<animate|<video[^>]*\bautoplay|scroll-behavior\s*:\s*smooth", re.I)
STILL = re.compile(r"prefers-reduced-motion", re.I)
IMPORTS = {"style": re.compile(r"""@import\s+(?:url\(\s*)?["']?([^"')\s;]+)""", re.I), "script": re.compile(r"""\b(?:import|from)\s*\(?\s*["']((?:\.{0,2}/|[a-z]+:)[^"']+)["']""")}
VIDEO = (".mp4", ".m4v", ".mov", ".webm", ".mkv", ".ogv")
REMARK = re.compile(r"<!--.*?-->", re.S)
TEXT = r""""(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*'"""                    # a string, which may hold what looks like the start of a remark
CSS_REMARK = re.compile(rf"({TEXT})|/\*.*?\*/", re.S)
JS_REMARK = re.compile(rf"({TEXT}|`(?:\\.|[^`\\])*`)|/\*.*?\*/|//[^\n]*", re.S)
CSS_URL = re.compile(r"""url\(\s*["']?([^"')]+)""", re.I)


def pages(data):
    return [one for one in data.get("places", {}).get("seen_in", []) if one["kind"] == "page"]


def _bare(kind, text):
    """Style or script without its remarks, in which nothing moves."""
    return (CSS_REMARK if kind == "style" else JS_REMARK).sub(lambda m: m[1] or " ", text)


class _Page(HTMLParser):
    """What a page plays, the style and script that it holds, and the files of them that it links."""

    def __init__(self):
        super().__init__()
        self.played, self.code, self.linked = [], [], []           # played: (address, inside a video, it loops); the other two: (kind, text or address)
        self.video, self.inside, self.framed = None, "", []       # framed: pages inside this page

    def handle_starttag(self, tag, attrs):
        held = dict(attrs)
        if tag == "video":
            self.video = "loop" in held
        if tag in ("video", "source", "img"):
            sizes = [part.split()[0] for part in (held.get("srcset") or "").split(",") if part.strip()]
            self.played += [(one, tag != "img" and self.video is not None, bool(self.video)) for one in [held.get("src"), *sizes] if one]
        self.framed += [address for address in [held.get("data" if tag == "object" else "src")] if address and tag in ("iframe", "embed", "object")]
        if held.get("media"):
            self.code.append(("style", _bare("style", held["media"])))
        address = held.get("href") if tag == "link" else held.get("src") if tag == "script" else None
        end = posixpath.splitext(re.split(r"[?#]", address or "")[0])[1].lower()
        if address and (tag == "script" or end in (".js", ".mjs")):
            self.linked.append(("script", address))
        elif address and (end == ".css" or "stylesheet" in (held.get("rel") or "").lower()):
            self.linked.append(("style", address))
        self.inside = tag if tag in ("style", "script") else ""

    def handle_endtag(self, tag):
        self.video, self.inside = None if tag == "video" else self.video, ""

    def handle_data(self, data):
        if self.inside:
            self.code.append((self.inside, _bare(self.inside, data)))


def read(folder, one):
    """A page: its parts, its text with every file of style and script that it brings in, the same without remarks, and the files that could not be read."""
    path, root = rec.inside(folder, one["file"]), rec.inside(folder, ".")
    text = path.read_text(encoding="utf-8")
    page = _Page()
    page.feed(text)
    whole, code, unread, met = text, [bare for _, bare in page.code], [], set()
    left = [(path.parent, kind, name) for kind, name in page.linked]
    left += [(path.parent, kind, name) for kind, bare in page.code for name in IMPORTS[kind].findall(bare)]
    while left:
        base, kind, name = left.pop(0)
        plain = unquote(re.split(r"[?#]", name)[0])
        if name.lower().startswith("data:"):
            continue
        file = None if named.WEB.match(name) else (root / plain.lstrip("/") if plain.startswith("/") else base / plain).resolve()
        if file in met and file:
            continue
        met.add(file)
        try:
            if file is None or not file.is_relative_to(root):
                raise ValueError
            beside = file.read_text(encoding="utf-8")
        except (OSError, ValueError):
            unread.append(name)
            continue
        whole, bare = whole + beside, _bare(kind, beside)
        code.append(bare)
        left += [(file.parent, kind, inner) for inner in IMPORTS[kind].findall(bare)]
    return page, text, whole, code, list(dict.fromkeys(unread))


def _still_inside(address):
    """A still picture written into the page itself, such as the one dot that holds a place."""
    head, _, body = address.strip().partition(",")
    if not (head.lower().startswith("data:image/") and head.lower().endswith(";base64")):
        return False
    try:
        with Image.open(io.BytesIO(base64.b64decode(body))) as picture:
            return not getattr(picture, "is_animated", False)
    except (OSError, ValueError):
        return False


def played(folder, one, listed=()):
    """({file of the brand that the page plays: whether it loops}, what it plays that is not in the brand folder, what may move and nobody measured, as sentences).
    `listed` holds the pages that are read by themselves."""
    page, text, whole, _, _ = read(folder, one)
    loaded, _, _ = named.read(folder, one["file"], REMARK.sub("", text))
    found = {name: False for name in loaded if name.lower().endswith(VIDEO) or name.lower().endswith(flashes.PICTURES) and flashes.moves(rec.inside(folder, name))}
    away, open_ = [], [f"{name}, a drawing that moves by itself: look whether it flashes, and whether it stands still for whoever switched motion off" for name in loaded
                       if name.lower().endswith(".svg") and re.search(rf"{MOVES.pattern}|<set\b", named.content(folder, name), re.I)]
    # a file that a style names is found by `named`, from the folder of the style; only what is not a file is left to find here
    styled = [address for address in CSS_URL.findall(REMARK.sub("", whole)) if named.WEB.match(address.strip())]
    addresses = [*page.played, *((address, False, False) for address in styled)]
    addresses = [one for one in addresses if not _still_inside(one[0])]
    for address in page.framed:
        bare = unquote(re.split(r"[?#]", address.strip())[0])
        if not bare.lower().endswith((*VIDEO, *flashes.PICTURES, ".svg", ".pdf")) and posixpath.normpath(posixpath.join(posixpath.dirname(one["file"]), bare)) not in listed:
            open_.append(f"{address.strip()[:120]} in a frame, and nobody read how that page moves: look at it, and write a page of your own into `places` too")
    for address, video, loops in addresses:
        bare = re.split(r"[?#]", address.strip())[0]
        film = video or bare.lower().endswith(VIDEO) or address.strip().lower().startswith(("data:image/gif", "data:video"))
        if named.WEB.match(address.strip()) and bare.lower().endswith(".webp"):
            open_.append(f"{address.strip()[:120]}, which is not a file of the brand folder: a picture of this kind may move")
        if not (film or bare.lower().endswith((".gif", ".apng"))):
            continue
        near = posixpath.normpath(posixpath.join("" if bare.startswith("/") else posixpath.dirname(one["file"]), unquote(bare).lstrip("/")))
        here = None if named.WEB.match(address.strip()) else next((name for name in named.there(folder) if name == near), None)
        if here is None:
            away.append(address.strip()[:120])
        elif loops:
            found[here] = True
        elif video:
            found.setdefault(here, False)
    return found, list(dict.fromkeys(away)), list(dict.fromkeys(open_))
