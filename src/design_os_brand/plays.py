"""What a page plays, and the style and script that it moves by. `motion` asks whether any of it flashes and whether the page can stand still."""
import base64
import io
import posixpath
import re
from html.parser import HTMLParser
from urllib.parse import unquote

from PIL import Image

from design_os_brand import flashes, named, record as rec

BESIDE = re.compile(r"""<(?:link\b[^>]*\bhref|script\b[^>]*\bsrc)\s*=\s*["']([^"']+\.(?:css|js|mjs))[^"']*["']""", re.I)
VIDEO = (".mp4", ".m4v", ".mov", ".webm", ".mkv", ".ogv")
REMARK = re.compile(r"<!--.*?-->", re.S)
TEXT = r""""(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*'"""                    # a string, which may hold what looks like the start of a remark
CSS_REMARK = re.compile(rf"({TEXT})|/\*.*?\*/", re.S)
JS_REMARK = re.compile(rf"({TEXT}|`(?:\\.|[^`\\])*`)|/\*.*?\*/|//[^\n]*", re.S)
CSS_URL = re.compile(r"""url\(\s*["']?([^"')]+)""", re.I)


def pages(data):
    return [one for one in data.get("places", {}).get("seen_in", []) if one["kind"] == "page"]


class _Page(HTMLParser):
    """What a page plays, the style and script that it holds, and the ones that it links."""

    def __init__(self):
        super().__init__()
        self.played, self.code, self.linked = [], [], []           # played: (address, inside a video, it loops)
        self.video, self.inside = None, ""

    def handle_starttag(self, tag, attrs):
        held = dict(attrs)
        if tag == "video":
            self.video = "loop" in held
        if tag in ("video", "source", "img"):
            sizes = [part.split()[0] for part in (held.get("srcset") or "").split(",") if part.strip()]
            self.played += [(one, tag != "img" and self.video is not None, bool(self.video)) for one in [held.get("src"), *sizes] if one]
        if held.get("media"):
            self.code.append(CSS_REMARK.sub(lambda m: m[1] or " ", held["media"]))
        self.linked += [re.split(r"[?#]", one)[0] for one in [held.get("href") if tag == "link" else held.get("src") if tag == "script" else None] if one]
        self.inside = tag if tag in ("style", "script") else ""

    def handle_endtag(self, tag):
        self.video, self.inside = None if tag == "video" else self.video, ""

    def handle_data(self, data):
        if self.inside:
            self.code.append((CSS_REMARK if self.inside == "style" else JS_REMARK).sub(lambda m: m[1] or " ", data))


def read(folder, one):
    """A page: its parts, its text with every linked file, the linked style and script that are real, and what could not be read."""
    path = rec.inside(folder, one["file"])
    text, unread = path.read_text(encoding="utf-8"), []
    page, code = _Page(), []
    page.feed(text)
    whole = text
    for name in BESIDE.findall(text):
        try:
            beside = rec.inside(folder, str((path.parent / name).resolve().relative_to(rec.inside(folder, ".").resolve()))).read_text(encoding="utf-8")
        except (OSError, ValueError, rec.RecordError):
            unread.append(name)
            continue
        whole += beside
        if name in page.linked:
            code.append((CSS_REMARK if name.lower().endswith(".css") else JS_REMARK).sub(lambda m: m[1] or " ", beside))
    return page, text, whole, page.code + code, unread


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


def played(folder, one):
    """({file of the brand that the page plays: whether it loops}, what it plays that is not in the brand folder)."""
    page, text, whole, _, _ = read(folder, one)
    loaded, _, _ = named.read(folder, one["file"], REMARK.sub("", text))
    found = {name: False for name in loaded if name.lower().endswith(VIDEO) or name.lower().endswith(flashes.PICTURES) and flashes.moves(rec.inside(folder, name))}
    away = []
    # a file that a style names is found by `named`, from the folder of the style; only what is not a file is left to find here
    styled = [address for address in CSS_URL.findall(REMARK.sub("", whole)) if named.WEB.match(address.strip())]
    addresses = [*page.played, *((address, False, False) for address in styled)]
    addresses = [one for one in addresses if not _still_inside(one[0])]
    for address, video, loops in addresses:
        bare = re.split(r"[?#]", address.strip())[0]
        film = video or bare.lower().endswith(VIDEO) or address.strip().lower().startswith(("data:image/gif", "data:video"))
        if not (film or bare.lower().endswith((".gif", ".apng")) or named.WEB.match(address.strip()) and bare.lower().endswith(".webp")):
            continue
        near = posixpath.normpath(posixpath.join("" if bare.startswith("/") else posixpath.dirname(one["file"]), unquote(bare).lstrip("/")))
        here = None if named.WEB.match(address.strip()) else next((name for name in named.there(folder) if name == near), None)
        if here is None:
            away.append(address.strip()[:120])
        elif loops:
            found[here] = True
        elif video:
            found.setdefault(here, False)
    return found, list(dict.fromkeys(away))
