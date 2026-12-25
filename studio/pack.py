#!/usr/bin/env python3
"""One folder to hand over: the book, the brand page, the marks, the print files, the measured drawings, the pictures, the screen set, inks and letters.
What the brand has beyond its packs goes in too: clothes and things, launch pictures with their posts, what moves, and the web page.

    python studio/pack.py BRAND OUT [PICTURES]

OUT is a new or empty folder. PICTURES is a folder with the large renders: the one that matches a kept picture goes in, whatever its name.
The first file says what is a draft, which gates wait for the owner and what nobody has tested. The print files come with a page for the
printer. A missing print file or font licence stops it, and then OUT stays as it was.
"""
import hashlib
import shutil
import subprocess
import tempfile
import unicodedata
from pathlib import Path

from PIL import Image, ImageChops, ImageStat

import book
from board import current, kept
import pack_more
import printer
from design_os_brand import gates
from page import needs, rec

NAMES = {
    "vi": {"start": "DOC-TRUOC.md", "book": "so-thuong-hieu.pdf", "page": "to-tong-quan.jpg", "mark": "logo", "printer": "GUI-XUONG.md", "print": "file-in", "drawings": "ban-ve", "pictures": "anh",
           "screens": "man-hinh", "look": "mau-va-chu", "what": "Trong thư mục này", "gates": "Chờ chủ thương hiệu duyệt", "open": "Còn phải thử",
           "draft": "bản nháp, không đem in", "final": "đã duyệt", "small": "bản nhỏ, chưa có ảnh lớn", "none": "Không còn gì.", "bare": "Chưa có ảnh sản phẩm.",
           "steps": {"foundation": "nền tảng", "taste": "gu", "mark": "logo", "system": "màu và chữ", "packaging": "bao bì", "release": "phát hành", "launch": "ra mắt"},
           "rows": {"book": "Sổ thương hiệu", "page": "Cả bộ trên một tờ", "mark": "Logo, nét và ảnh nền trong", "print": "File in, đường cắt, và trang ghi mực, giấy, cỡ, chỗ dán cho xưởng",
                    "drawings": "Bản vẽ có kích thước cho xưởng", "pictures": "Ảnh sản phẩm, dựng từ file in", "screens": "Ảnh đại diện, bìa, bài đăng", "look": "Màu, phông chữ và giấy phép phông"}},
    "en": {"start": "READ-FIRST.md", "book": "brand-book.pdf", "page": "overview.jpg", "mark": "mark", "printer": "FOR-THE-PRINTER.md", "print": "print-files", "drawings": "drawings", "pictures": "pictures",
           "screens": "screens", "look": "colours-and-letters", "what": "In this folder", "gates": "Waiting for the owner", "open": "Still to be tested",
           "draft": "draft, not for print", "final": "approved", "small": "small, no large render", "none": "Nothing.", "bare": "No product pictures yet.",
           "rows": {"book": "The brand book", "page": "The whole range on one page", "mark": "The mark, as lines and as a picture without ground", "print": "Print files with their cutting lines, and a page with inks, board, size and glue for the printer",
                    "drawings": "Measured drawings for the maker", "pictures": "Product pictures, made from the print files", "screens": "Avatar, cover, posts", "look": "Colours, letters and their licences"}},
}


def plain(name):
    """A file name that every system reads: no accents, no spaces."""
    flat = unicodedata.normalize("NFKD", name.replace("đ", "d").replace("Đ", "D")).encode("ascii", "ignore").decode().lower()
    return "-".join("".join(c if c.isalnum() else " " for c in flat).split())


def large(small, renders, room=(96, 72)):
    """The large render that shows the same as a kept picture, or None."""
    with Image.open(small) as shot:
        wanted, shape = shot.convert("RGB").resize(room), shot.width / shot.height
    best = (3.0, None)
    for file in renders:
        with Image.open(file) as shot:
            if abs(shot.width / shot.height - shape) < 0.02:
                off = max(ImageStat.Stat(ImageChops.difference(wanted, shot.convert("RGB").resize(room))).mean)
                best = min(best, (off, file), key=lambda one: one[0])
    return best[1]


def drawn(source, to, *more):
    subprocess.run(["rsvg-convert", "--unlimited", *more, "-o", str(to), str(source)], check=True)


class Pack:
    def __init__(self, brand, out, renders=()):
        self.brand, self.out, self.renders, self.data, self.plan = brand, out, renders, rec.load(brand), book.plan_of(brand)
        self.language = "vi" if self.data["identity"]["languages"][0] == "vi" else "en"
        self.names, self.notes, self.more = NAMES[self.language], [], {}

    def room(self, name):
        folder = self.out / self.names[name]
        folder.mkdir(exist_ok=True)
        return folder

    def copy(self, name, room, called=None):
        source = rec.inside(self.brand, name)
        shutil.copyfile(source, room / (called or source.name))

    def marks(self):
        room, mark = self.room("mark"), self.data["mark"]
        for name in dict.fromkeys([mark["master"], *(form["file"] for form in mark.get("forms", []))]):
            self.copy(name, room)
            drawn(rec.inside(self.brand, name), room / f"{Path(name).stem}.png", "-w", "2000")

    def prints(self):
        room, sent = self.room("print"), []
        for surface in self.data["surfaces"]:
            if surface["material"] == "screen" or surface["id"] in self.plan.get("leave", []):
                continue
            state, file = next(((state, f) for state, end in (("final", ""), ("draft", "-draft")) if (f := self.brand / f"print/{surface['id']}{end}.pdf").is_file()), (None, None))
            if not file:
                raise SystemExit(f"cannot pack: {surface['id']} has no print file; run `design-os-brand print --draft`")
            shutil.copyfile(file, room / file.name)
            sent.append((surface, file.name, state))
            self.notes.append(f"{self.names['print']}/{file.name}: {surface['object']}, {self.names[state]}")
        (room / self.names["printer"]).write_text(printer.page(self.brand, self.data, sent, self.language), encoding="utf-8")

    def drawings(self):
        for row in self.plan.get("drawings", []):
            drawn(rec.inside(self.brand, row["file"]), self.room("drawings") / f"{plain(row['name'])}.pdf", "-f", "pdf")

    def pictures(self):
        first = self.plan.get("front", {}).get("scene")
        front = [{"scene": first, "name": Path(first).stem}] if first else []
        for n, one in enumerate([*front, *self.plan.get("objects", [])], not front):
            room = self.room("pictures")
            small = kept(self.brand, one["scene"])
            found = large(small, self.renders)
            name = f"{n:02}-{plain(one['name'])}{(found or small).suffix}"
            shutil.copyfile(found or small, room / name)
            if self.renders and not found:
                self.notes.append(f"{self.names['pictures']}/{name}: {self.names['small']}")

    def look(self):
        room = self.room("look")
        self.copy("tokens/brand.tokens.json", room)
        for face in self.data["type"]:
            self.copy(face["file"], room)
            family = Path(face["file"]).stem.split("-")[0]
            papers = [file for file in rec.inside(self.brand, face["file"]).parent.glob(f"{family}*") if file.suffix in (".txt", ".md")]
            if not papers:
                raise SystemExit(f"cannot pack: {face['file']} has no licence text beside it")
            for paper in papers:
                shutil.copyfile(paper, room / paper.name)

    def first(self):
        words, rows = self.names, [f"# {self.data['identity']['name']}", "", f"## {self.names['what']}", ""]
        rows += [f"- `{words[key]}`: {said}" for key, said in words["rows"].items() if (self.out / words[key]).exists()]
        rows += [f"- `{name}`: {said}" for name, said in self.more.items()]
        rows += [f"- {words['bare']}"] if not (self.out / words["pictures"]).exists() else []
        rows += ["", *(f"- {note}" for note in self.notes)]
        waiting = [row["gate"] for row in gates.status(self.brand) if row["state"] != "approved"]
        rows += ["", f"## {words['gates']}", "", ", ".join(words.get("steps", {}).get(gate, gate) for gate in waiting) or words["none"], "", f"## {words['open']}", "", *(f"- {row}" for row in self.plan["open"])]
        (self.out / words["start"]).write_text("\n".join(rows) + "\n", encoding="utf-8")

    def build(self):
        if self.out.exists() and any(self.out.iterdir()):
            raise SystemExit(f"cannot pack: {self.out} is not empty; name a new folder")
        needs.stop(self.brand, self.data, self.plan, "book")
        self.out.mkdir(parents=True, exist_ok=True)
        final = self.out
        with tempfile.TemporaryDirectory(dir=final.parent) as room:                        # a stop halfway leaves nothing behind
            self.out = Path(room) / "pack"
            self.out.mkdir()
            count = self._fill()
            for one in self.out.iterdir():
                one.rename(final / one.name)
        self.out = final
        return count

    def _fill(self):
        self.marks(), self.prints(), self.drawings(), self.pictures(), self.look()
        for shot in self.plan.get("screens", []):
            self.copy(shot, self.room("screens"))
        self.more = pack_more.fill(self)
        if not current(self.brand):
            raise SystemExit("cannot pack: the brand page is older than the record; run studio/board.py")
        self.copy("board/board.jpg", self.out, self.names["page"])
        book.main(self.brand, self.out / self.names["book"])
        self.first()
        files = sorted(file for file in self.out.rglob("*") if file.is_file())
        (self.out / "SHA256SUMS").write_text("".join(f"{hashlib.sha256(file.read_bytes()).hexdigest()}  {file.relative_to(self.out).as_posix()}\n" for file in files), encoding="utf-8")
        return len(files) + 1


if __name__ == "__main__":
    given = needs.words(__doc__, 2, 3)
    brand, out = Path(given[0]).resolve(), Path(given[1])
    print(f"packed {Pack(brand, out, sorted(Path(given[2]).glob('*.png')) if len(given) == 3 else ()).build()} files in {out}")
