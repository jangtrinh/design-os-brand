"""Which files of the brand folder a page or a list names.

Nobody can foresee every way to write a file into a line: in quotes, in brackets, with a time behind it, in a style, as one of several sizes. So the question
is turned round. For each file that is there: does the text name it? A page, a style, a drawing or a script that is named is read in the same way. Only what
looks like a file and is not there has to be guessed, by its ending.
"""
import html
import posixpath
import re
from html.parser import HTMLParser
from urllib.parse import unquote

from design_os_brand import record as rec

ENDS = "jpg jpeg png webp gif avif heic heif tif tiff bmp ico svg pdf mp4 m4v mov webm mkv mp3 m4a wav ogg aac html htm css js mjs json woff woff2 ttf otf glb gltf obj stl usdz zip".split()
WEB = re.compile(r"(?:[a-z][a-z0-9+.-]*:)?//|data:|mailto:|blob:", re.I)
NOT_IN_A_WORD = r"\s\"'`<>()\[\]{},;|="
WORD = re.compile(f"[^{NOT_IN_A_WORD}]+")
AFTER = r"(?![\w-]|\.\w)"                                        # a name ends here and is not the start of a longer one
LOOKS = re.compile(rf"[^{NOT_IN_A_WORD}]+?\.(?:{'|'.join(ENDS)}){AFTER}", re.I)
LOADS = ("src", "srcset", "poster", "href", "xlink:href", "data", "style", "action")
IN_STYLE = re.compile(r"url\(([^)]*)\)|@import\s+([^;]+)", re.I)


class _Loads(HTMLParser):
    """What a page or a drawing loads or leads to, without the words that people read."""

    def __init__(self):
        super().__init__()
        self.found, self.style = [], False

    def handle_starttag(self, tag, attrs):
        self.style = tag == "style"
        self.found += [value for name, value in attrs if value and (name in LOADS or name == "content" and ("/" in value or tag == "meta" and " " not in value.strip()))]

    def handle_endtag(self, tag):
        self.style = False

    def handle_data(self, data):
        if self.style:
            self.found += [" ".join(pair) for pair in IN_STYLE.findall(data)]


def _loads(name, text):
    """The part of a file in which a missing file is a fault. In the words of a page, `book.pdf` may be only a word."""
    end = posixpath.splitext(name)[1].lower()
    if end in (".html", ".htm", ".svg"):
        page = _Loads()
        page.feed(text)
        return "\n".join(page.found)
    return "\n".join(" ".join(pair) for pair in IN_STYLE.findall(text)) if end == ".css" else ""


def there(folder):
    """Every file a person could be sent to. The record and the receipts of the checks change with each approval, so they are never part of one."""
    root = rec.inside(folder, ".")
    found = [path.relative_to(root).as_posix() for path in sorted(root.rglob("*")) if path.is_file()]
    return [name for name in found if name != rec.FILE and not name.startswith("checks/") and not any(part.startswith((".", "__")) for part in name.split("/"))]


def _spots(text, bases, files, root):
    """(name, where it ends) for each file that the text names: from the folder of the page, from the brand folder as `/name`, or from the root of this computer."""
    low = text.lower()
    for name in files:
        for said in {*(posixpath.relpath(name, base or ".") for base in bases), f"/{name}", f"{root}/{name}"}:
            if said.lower() in low:
                yield from ((name, spot.end()) for spot in re.finditer(r"(?<![\w/.%-])" + re.escape(said) + AFTER, text, re.I))
    known = {name.lower(): name for name in files}
    for word in WORD.finditer(text):                             # written in a roundabout way, such as ./a.jpg or ../web/a.jpg
        bare = re.split(r"[?#]", word[0])[0]
        for at in {*(posixpath.normpath(posixpath.join(base, bare)) for base in bases), posixpath.normpath(bare.lstrip("/"))} if bare and not WEB.match(word[0]) else ():
            if at.lower() in known:
                yield known[at.lower()], word.start() + len(bare)


def read(folder, start, text, loads=None):
    """(every file that this text or a file it leads to names, what looks like a file and is not there). `start` is the page or the list in the brand folder;
    `loads` is the part of its text in which a missing file is a fault, and a page finds that part by itself."""
    root, files = rec.inside(folder, ".").as_posix(), there(folder)
    found, lost, left = {start}, {}, [(start, (posixpath.dirname(start),), text, _loads(start, text) if loads is None else loads)]
    while left:
        at, bases, said, loaded = left.pop()
        for name in dict.fromkeys(name for name, _ in _spots(unquote(html.unescape(said)), bases, files, root)):
            if name not in found:
                found.add(name)
                if name.lower().endswith((".html", ".htm", ".css", ".svg", ".js", ".mjs")):
                    inner = rec.inside(folder, name).read_text(encoding="utf-8", errors="replace")
                    left.append((name, tuple(dict.fromkeys((posixpath.dirname(name), *(bases if name.lower().endswith("js") else ())))), inner, _loads(name, inner)))   # a script loads from its page
        plain = unquote(html.unescape(loaded))
        ends = {end for _, end in _spots(plain, bases, files, root)}
        lost.update({posixpath.normpath(posixpath.join("" if word[0][0] == "/" else bases[0], word[0].lstrip("/"))): at for word in LOOKS.finditer(plain) if word.end() not in ends and not WEB.match(word[0])})
    return [name for name in files if name in found and name != start], lost
