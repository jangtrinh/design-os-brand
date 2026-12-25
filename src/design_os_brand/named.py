"""Which files of the brand folder a page or a list names.

Nobody can foresee every way to write a file into a line: in quotes, in brackets, with a time behind it, in a style, as one of several sizes. So the question
is turned round. For each file that is there: does the text name it? A page, a style, a drawing or a script that is named is read in the same way. Only what
looks like a file and is not there has to be guessed, by its ending. A name is compared letter for letter, capitals included, because a disk that
ignores them is only one of the disks a page will meet. The two ways of storing an accent count as one.
"""
import html
import ipaddress
import posixpath
import re
import unicodedata
from html.parser import HTMLParser
from urllib.parse import unquote, urlsplit

from design_os_brand import record as rec

ENDS = "jpg jpeg png webp gif avif heic heif tif tiff bmp ico svg pdf mp4 m4v mov webm mkv mp3 m4a wav ogg aac html htm css js mjs json doc docx xls xlsx ppt pptx odt ods odp rtf csv txt epub eps woff woff2 ttf otf glb gltf obj stl usdz zip".split()
WEB = re.compile(r"(?:[a-z][a-z0-9+.-]*:)?//|data:|mailto:|blob:|file:", re.I)
ADDRESS = re.compile(r"""(?<![\w.+-])(?:file:/|(?:https?|ftp|wss?)://|(?<![^\s"'(=,;])//(?=[\w\[]))[^\s"'<>()]*""", re.I)   # one that leads out of the folder
INLINE = re.compile(r"""data:[^\s"'<>()]*|(?<![\w-])(?:mailto|tel|sms):[^\s"'<>]*""", re.I)   # a picture written into the line itself leads to no file, and neither does an address to write to
NOT_IN_A_WORD = r"\s\"'`<>()\[\]{},;|="
WORD = re.compile(f"[^{NOT_IN_A_WORD}]+")
AFTER = r"(?![\w-]|\.\w)"                                        # a name ends here and is not the start of a longer one
LOOKS = re.compile(rf"[^{NOT_IN_A_WORD}]+?\.(?:{'|'.join(ENDS)}){AFTER}", re.I)
ADDRESSED = re.compile(r"image|video|audio|url|player|refresh", re.I)   # a `meta` whose content is an address, also one with a space in it
LOADS = ("src", "srcset", "poster", "href", "xlink:href", "data", "style", "action")
IN_STYLE = re.compile(r"url\(([^)]*)\)|@import\s+([^;]+)", re.I)


class _Loads(HTMLParser):
    """What a page or a drawing loads or leads to, without the words that people read."""

    def __init__(self):
        super().__init__()
        self.found, self.style = [], False

    def handle_starttag(self, tag, attrs):
        self.style = tag == "style"
        kind = " ".join(value or "" for name, value in attrs if name in ("name", "property", "itemprop", "http-equiv"))
        self.found += [value for name, value in attrs if value and (name in LOADS or name == "content" and (len(value.split()) == 1 or ADDRESSED.search(kind)))]

    def handle_endtag(self, tag):
        self.style = False

    def handle_data(self, data):
        if self.style:
            self.found += [" ".join(pair) for pair in IN_STYLE.findall(data)]


def loads(name, text):
    """The part of a file in which a missing file is a fault. In the words of a page, `book.pdf` may be only a word."""
    end = posixpath.splitext(name)[1].lower()
    if end in (".html", ".htm", ".svg"):
        page = _Loads()
        page.feed(text)
        return "\n".join(page.found)
    return "\n".join(" ".join(pair) for pair in IN_STYLE.findall(text)) if end == ".css" else ""


def _nfc(text):
    return unicodedata.normalize("NFC", text)


def on_disk(folder, name):
    """The file for a name, also when the disk stores its accents apart from their letters."""
    path = rec.inside(folder, name)
    return path if path.exists() else next((one for one in rec.inside(folder, ".").rglob("*") if _nfc(one.relative_to(rec.inside(folder, ".")).as_posix()) == name), path)


def content(folder, name):
    return on_disk(folder, name).read_text(encoding="utf-8", errors="replace")


def matches(folder, base, value, files):
    """The files that the values of a page name, from the folder `base` of that page."""
    plain = ADDRESS.sub(" ", INLINE.sub(" ", _nfc(unquote(html.unescape(value)))))
    return list(dict.fromkeys(name for name, _ in _spots(plain, (base,), files, rec.inside(folder, ".").as_posix())))


def only_here(address):
    """Whether an address works only on this computer or its own network."""
    if address.lower().startswith("file:"):
        return True
    try:
        host = (urlsplit(address).hostname or "").rstrip(".")
    except ValueError:
        return False
    try:
        at = ipaddress.ip_address(host)
    except ValueError:
        return bool(host) and ("." not in host or host.endswith((".localhost", ".local")))
    return at.is_private or at.is_loopback or at.is_link_local or at.is_unspecified


def there(folder):
    """Every file a person could be sent to. The record and the receipts of the checks change with each approval, so they are never part of one."""
    root = rec.inside(folder, ".")
    found = [_nfc(path.relative_to(root).as_posix()) for path in sorted(root.rglob("*")) if path.is_file()]
    return [name for name in found if name != rec.FILE and not name.startswith("checks/") and not any(part.startswith((".", "__")) for part in name.split("/"))]


def _spots(text, bases, files, root):
    """(name, where it ends) for each file that the text names: from the folder of the page, from the brand folder as `/name`, or from the root of this computer."""
    for name in files:
        for said in {*(posixpath.relpath(name, base or ".") for base in bases), f"/{name}", f"{root}/{name}"}:
            if said in text:
                yield from ((name, spot.end()) for spot in re.finditer(r"(?<![\w/.%-])" + re.escape(said) + AFTER, text))
    known = set(files)
    for word in WORD.finditer(text):                             # written in a roundabout way, such as ./a.jpg or ../web/a.jpg
        bare = re.split(r"[?#]", word[0])[0]
        for at in {*(posixpath.normpath(posixpath.join(base, bare)) for base in bases), posixpath.normpath(bare.lstrip("/"))} if bare and not WEB.match(word[0]) else ():
            if at in known:
                yield at, word.start() + len(bare)


def read(folder, start, text, faults=None):
    """(every file that this text or a file it leads to names, what looks like a file and is not there, every address that leads out of the folder). The last
    two name the file that says so. `start` is the page or the list in the brand folder; `faults` is the part of its text in which a missing file is a fault,
    and a page finds that part by itself."""
    root, files = rec.inside(folder, ".").as_posix(), there(folder)
    found, lost, away, left = {start}, {}, {}, [(start, (posixpath.dirname(start),), text, loads(start, text) if faults is None else faults)]
    while left:
        at, bases, said, loaded = left.pop()
        for name in dict.fromkeys(name for name, _ in _spots(_nfc(unquote(html.unescape(said))), bases, files, root)):
            if name not in found:
                found.add(name)
                if name.lower().endswith((".html", ".htm", ".css", ".svg", ".js", ".mjs")):
                    inner = content(folder, name)
                    left.append((name, tuple(dict.fromkeys((posixpath.dirname(name), *(bases if name.lower().endswith("js") else ())))), inner, loads(name, inner)))   # a script loads from its page
        plain = INLINE.sub(" ", _nfc(unquote(INLINE.sub(" ", html.unescape(loaded)))))
        away.update({address[0].rstrip(".,;"): at for address in ADDRESS.finditer(plain)})
        plain = ADDRESS.sub(" ", plain)
        ends = {end for _, end in _spots(plain, bases, files, root)}
        lost.update({posixpath.normpath(posixpath.join("" if word[0][0] == "/" else bases[0], word[0].lstrip("/"))): at for word in LOOKS.finditer(plain) if word.end() not in ends and not WEB.match(word[0])})
    return [name for name in files if name in found and name != start], lost, away
