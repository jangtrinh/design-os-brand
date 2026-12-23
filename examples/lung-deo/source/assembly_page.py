"""A sheet for the maker: lines, areas and lettering in millimetres, and what may not touch what."""
import math
import json
from pathlib import Path

from shapely.geometry import LineString, Polygon, box

from design_os_brand import typeface

HERE = Path(__file__).resolve().parents[1]
BRAND = json.loads((HERE / "brand.json").read_text(encoding="utf-8"))


def ink(role):
    return "#" + "".join(f"{round(v * 255):02x}" for v in next(c for c in BRAND["colours"] if c["role"] == role)["srgb"])


PINE, LEAF, BUD = ink("pine"), ink("leaf"), ink("bud")
CUT, FOLD = "#e6007e", "#0077c8"                 # the cut and fold colours of the print files in the book
FONTS = {f["role"]: HERE / f["file"] for f in BRAND["type"]}
CAP = 0.7                                        # the height of a capital against the size of the letters
AIR, MARGIN = 0.8, 5
INK = "#1b1b1b"
PRINT, WHITE = "#c4dfb2", "#f4f4ee"              # the printed face of the board and its bare white face, on every sheet
STRIP_BACK = "#cfdfe9"                           # the second printed face of a strip that is printed on both sides
TEA, SHIM = "#e6cf9a", "#c6c6c6"                 # what is not the box: tea, and card cut from waste
HEAD_GAP = 9                                     # the least room above a heading


def number(value, digits=2):
    """A length the way it is written here: comma for decimals, no trailing zeros."""
    return f"{value:.{digits}f}".rstrip("0").rstrip(".").replace(".", ",") if digits else f"{int(value + 0.5)}"


class Page:
    def __init__(self, wide, high):
        self.wide, self.high = wide, high
        self.cap = 5.0 if wide > 300 else 4.0
        self.out, self.strokes, self.areas, self.notes = [], [], [], []
        self.blocks, self.labels = [], set()       # blocks: (box, is a heading); labels: notes that may lie on a tinted panel

    # ---- marks
    def raw(self, svg_text):
        self.out.append(svg_text)

    def occupy(self, shape):
        self.areas.append(shape)

    def line(self, points, w=0.35, colour=PINE, dash="", keep=True):
        extra = f' stroke-dasharray="{dash}"' if dash else ""
        d = "M" + "L".join(f"{x:.2f} {y:.2f}" for x, y in points)
        self.out.append(f'<path d="{d}" fill="none" stroke="{colour}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round"{extra}/>')
        if keep:
            self.strokes.append(LineString(points).buffer(w / 2))

    def fill(self, points, colour="#ffffff", edge=PINE, w=0.35):
        d = "M" + "L".join(f"{x:.2f} {y:.2f}" for x, y in points) + "Z"
        self.out.append(f'<path d="{d}" fill="{colour}" stroke="{edge}" stroke-width="{w}" stroke-linejoin="round"/>')
        self.areas.append(Polygon(points))

    def rect(self, x0, y0, x1, y1, colour="#ffffff", edge=PINE, w=0.35):
        self.fill([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], colour, edge, w)

    def hatch(self, shape, step=1.4, w=0.4, colour=PINE):
        """Slanted lines over an area of the page: this is where the glue goes."""
        x0, y0, x1, y1 = shape.bounds
        k = x0 + y0
        while k < x1 + y1:
            cut = LineString([(k - y0 + 1, y0 - 1), (k - y1 - 1, y1 + 1)]).intersection(shape)
            for part in getattr(cut, "geoms", [cut]):
                if part.geom_type == "LineString" and part.length > 0.2:
                    self.line(list(part.coords), w, colour, keep=False)
            k += step
        self.strokes.append(shape.buffer(0.1))

    def arrow(self, points, w=0.8, head=3.6, colour=INK):
        (x0, y0), (x1, y1) = points[-2], points[-1]
        long = ((x1 - x0) ** 2 + (y1 - y0) ** 2) ** 0.5 or 1
        ux, uy = (x1 - x0) / long, (y1 - y0) / long
        base = (x1 - ux * head, y1 - uy * head)
        self.line([*points[:-1], base], w, colour)
        self.fill([(x1, y1), (base[0] - uy * head * 0.5, base[1] + ux * head * 0.5), (base[0] + uy * head * 0.5, base[1] - ux * head * 0.5)],
                  colour, colour, 0.2)

    def dim(self, p, q, tick=1.6, w=0.25):
        """A size between two ticks."""
        self.line([p, q], w)
        long = ((q[0] - p[0]) ** 2 + (q[1] - p[1]) ** 2) ** 0.5 or 1
        nx, ny = -(q[1] - p[1]) / long * tick, (q[0] - p[0]) / long * tick
        for x, y in (p, q):
            self.line([(x - nx, y - ny), (x + nx, y + ny)], w)

    # ---- lettering
    def measure(self, words, cap=None, font="text"):
        return typeface.outline(FONTS[font], words, (cap or self.cap) / CAP)

    def say(self, x, y, words, anchor="start", cap=None, font="text", colour=INK, on=False):
        """Words with their baseline at y."""
        line = self.measure(words, cap, font)
        left = x - {"start": 0, "middle": line.width / 2, "end": line.width}[anchor]
        self.out.append(f'<path transform="translate({left:.2f} {y:.2f})" d="{line.d}" fill="{colour}"/>')
        b = line.bounds                          # around the outlines, with the baseline at 0 and y downwards
        self.notes.append((words, box(left + b[0], y + b[1], left + b[2], y + b[3])))
        if on:
            self.labels.add(len(self.notes) - 1)
        return line.width

    def free(self, x, y, words, inside=None, on=False):
        """The clear place nearest to (x, y) for a centred word: (x, baseline). `inside` keeps it within (x0, y0, x1, y1)."""
        line = self.measure(words)
        left, top, right, bottom = line.bounds
        room = box(*(inside or (MARGIN, MARGIN, self.wide - MARGIN, self.high - MARGIN)))
        for far in range(0, 64, 2):
            for turn in range(0, 360, 20) if far else (0,):
                u, v = x + far * math.cos(math.radians(turn)), y + far * math.sin(math.radians(turn))
                spot = box(u - line.width / 2 + left, v + top, u - line.width / 2 + right, v + bottom)
                near = spot.buffer(AIR + 0.2)
                if (room.contains(spot) and not any(near.intersects(s) for s in self.strokes)
                        and (on or not any(near.intersection(a).area > 0.05 for a in self.areas))
                        and all(spot.distance(c) >= AIR for _, c in self.notes)):
                    return u, v
        return x, y                               # no clear place: the check will say so

    def leader(self, spot, colour=INK):
        """A thin line from a part to the word said last, stopping clear of its accents."""
        word = self.notes[-1][1]
        rest = LineString([spot, word.centroid.coords[0]]).difference(word.buffer(1.4))
        if not rest.is_empty:
            self.line(list(max(getattr(rest, "geoms", [rest]), key=lambda g: g.length).coords), 0.25, colour)

    def block(self, since, heading=False):
        """The lettering said since note number `since` belongs together."""
        shapes = [b for _, b in self.notes[since:]]
        if shapes:
            self.blocks.append((box(min(b.bounds[0] for b in shapes), min(b.bounds[1] for b in shapes),
                                    max(b.bounds[2] for b in shapes), max(b.bounds[3] for b in shapes)), heading))

    def gap_faults(self):
        out = []
        for low, heading in self.blocks:
            if not heading:
                continue
            x0, top, x1, _ = low.bounds
            for high, _ in self.blocks:
                a0, _, a1, bottom = high.bounds
                if high is not low and a0 < x1 and x0 < a1 and bottom <= top + 1 and top - bottom < HEAD_GAP:
                    out.append(f"only {top - bottom:.1f} mm between a text block and the heading at {x0:.0f}, {top:.0f}")
        return out

    # ---- what may not happen
    def faults(self):
        sheet = box(MARGIN, MARGIN, self.wide - MARGIN, self.high - MARGIN)
        found = [f"'{w}' leaves the sheet" for w, b in self.notes if not sheet.contains(b)]
        for n, (w, b) in enumerate(self.notes):
            near = b.buffer(AIR)
            if any(near.intersects(s) for s in self.strokes) or (n not in self.labels and any(near.intersection(a).area > 0.05 for a in self.areas)):
                found.append(f"'{w}' touches a line")
        found += [f"'{w}' touches '{v}'" for n, (w, b) in enumerate(self.notes) for v, c in self.notes[:n] if b.distance(c) < AIR]
        return found + self.gap_faults()

    def svg(self):
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.wide:g} {self.high:g}" width="{self.wide:g}mm" height="{self.high:g}mm">'
                f'<path d="M0 0H{self.wide:g}V{self.high:g}H0Z" fill="#ffffff"/>{"".join(self.out)}</svg>\n')
