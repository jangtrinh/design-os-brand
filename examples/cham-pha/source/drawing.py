"""A drawing for the maker, one to one in millimetres: lines, sizes and notes, and the check that no lettering touches a line or another note."""
import re

from shapely import affinity
from shapely.geometry import LineString, box
from shapely.ops import unary_union

from design_os_brand import typeface
from sheet import BRAND, INK, letters, path_of, save

CAP = 0.7                                       # the height of a capital against the size of the letters
AIR = 0.8                                       # free ground around every note
MARGIN = 5


class Page:
    def __init__(self, wide, high):
        self.wide, self.high = wide, high
        self.tall = 5.0 if wide > 300 else 4.0          # the least height of a capital, so a note is still read when the sheet is printed smaller
        self.out, self.lines, self.notes = [], [], []

    def line(self, shape, w=0.3, colour=INK, dash="", fill="none"):
        """shape: a shape or a list of points, in page mm"""
        shape = LineString(shape) if isinstance(shape, (list, tuple)) else shape
        areas = [g for g in getattr(shape, "geoms", [shape]) if g.geom_type == "Polygon"]
        if areas:
            d = path_of(unary_union(areas))
        else:
            d = "".join("M" + "L".join(f"{x:.2f} {y:.2f}" for x, y in g.coords) for g in getattr(shape, "geoms", [shape]))
        extra = f' stroke-dasharray="{dash}"' if dash else ""
        self.out.append(f'<path d="{d}" fill="{fill}" stroke="{colour}" stroke-width="{w}"{extra}/>')
        self.lines.append((shape.boundary if areas else shape).buffer(w / 2))

    def say(self, x, y, words, anchor="start", colour=INK, times=1.0):
        """words with their baseline at y"""
        words = re.sub(r"(\d)\.(\d)", r"\1,\2", words)
        size = self.tall * times / CAP
        line = typeface.outline(BRAND / "fonts/BricolageGrotesque-Regular.ttf", words, size)
        left = x - {"start": 0, "middle": line.width / 2, "end": line.width}[anchor]
        self.out.append(f'<path transform="translate({left:.2f} {y:.2f})" d="{line.d}" fill="{colour}"/>')
        self.notes.append((words, affinity.translate(box(*letters(words, size, "Regular").bounds), left, y)))

    def list(self, x, y, lines, colour=INK, anchor="start"):
        """notes under each other; returns the baseline for the next one"""
        for words in lines:
            self.say(x, y, words, anchor, colour)
            y += self.tall * 1.9
        return y

    def across(self, x0, x1, y, words):
        """a width between two ticks, its number over the line"""
        self.line([(x0, y), (x1, y)], 0.2)
        for x in (x0, x1):
            self.line([(x, y - 1.6), (x, y + 1.6)], 0.2)
        self.say((x0 + x1) / 2, y - 2, words, "middle")

    def upright(self, x, y0, y1, words, side=1, at=0.5):
        """a height between two ticks, its number beside the line"""
        self.line([(x, y0), (x, y1)], 0.2)
        for y in (y0, y1):
            self.line([(x - 1.6, y), (x + 1.6, y)], 0.2)
        self.say(x + 2.6 * side, y0 + (y1 - y0) * at + self.tall / 2, words, "start" if side > 0 else "end")

    def faults(self):
        """every note that touches a line, another note or the edge"""
        sheet = box(MARGIN - 0.5, MARGIN - 0.5, self.wide - MARGIN + 0.5, self.high - MARGIN + 0.5)
        found = [f"'{w}' leaves the sheet" for w, b in self.notes if not sheet.contains(b)]
        found += [f"'{w}' touches a line" for w, b in self.notes if any(b.distance(line) < AIR for line in self.lines)]
        found += [f"'{w}' touches '{v}'" for n, (w, b) in enumerate(self.notes) for v, c in self.notes[:n] if b.distance(c) < AIR]
        return found

    def write(self, path):
        for fault in self.faults():
            print("  drawing", path.name, fault)
        save(path, f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.wide:g} {self.high:g}" width="{self.wide:g}mm" height="{self.high:g}mm">'
                   f'<path d="M0 0H{self.wide:g}V{self.high:g}H0Z" fill="#ffffff"/>{"".join(self.out)}</svg>\n')


def readable(page):
    """for --prove: the drawing as it is, and the same drawing with a line through its first note"""
    good, box_ = not page.faults(), page.notes[0][1]
    page.line([(box_.bounds[0], box_.centroid.y), (box_.bounds[2], box_.centroid.y)])
    return good, not page.faults()
