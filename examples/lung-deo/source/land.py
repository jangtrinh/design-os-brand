"""The land of the small pieces: white sky, hills with tea rows, and one white road that lies on top.

Shared by sachet.py, coasters.py and refill.py. Drawings are made upright, x to the right and z up, in millimetres;
`turned_over` lays them on the sheet, where y runs down.
"""
import json
import re
from math import atan2, degrees

import numpy as np
from shapely import affinity, line_merge
from shapely.geometry import LineString, Polygon
from shapely.ops import unary_union

from design_os_brand import artwork, compose, limits, record as rec
from halfway import BUD, HERE, LEAF, MARGIN, PAPER, PINE, parts, scene_text

OFF = 4.0                        # pictures run this far past a cut edge; the bleed takes what it needs
STAND_IN = "Tạm theo bìa tráng, offset 4 màu; chưa xác nhận cho giấy ghép màng"


def turned_over(shape):
    return affinity.scale(shape, 1, -1, origin=(0, 0))


# ---- lines -----------------------------------------------------------------------------------------------------

def smooth(points, steps=24):
    """A curve through the points that does not swing out where they stand close together (centripetal Catmull-Rom)."""
    spots = [np.array(p, float) for p in points]
    spots, out = [2 * spots[0] - spots[1], *spots, 2 * spots[-1] - spots[-2]], []
    for a, b, c, d in zip(spots, spots[1:], spots[2:], spots[3:]):
        knots = np.cumsum([0, *(np.linalg.norm(q - p) ** 0.5 for p, q in ((a, b), (b, c), (c, d)))])
        for t in np.linspace(knots[1], knots[2], steps, endpoint=False):
            mix = lambda p, q, i, j: ((knots[j] - t) * p + (t - knots[i]) * q) / (knots[j] - knots[i])
            one, two, three = mix(a, b, 0, 1), mix(b, c, 1, 2), mix(c, d, 2, 3)
            out.append(tuple(mix(mix(one, two, 0, 2), mix(two, three, 1, 3), 1, 2)))
    return [*out, tuple(spots[-2])]


def bend(a, b, c, d, steps=40):
    """One cubic curve from a to d."""
    return [tuple((1 - t) ** 3 * p + 3 * (1 - t) ** 2 * t * q + 3 * (1 - t) * t * t * r + t ** 3 * s for p, q, r, s in zip(a, b, c, d))
            for t in np.linspace(0, 1, steps + 1)]


def taper(points, first, last):
    """A road: a line whose width runs evenly from the first number to the last."""
    n = len(points) - 1
    return unary_union([LineString(points[i:i + 2]).buffer((first + (last - first) * (i + 0.5) / n) / 2, quad_segs=10) for i in range(n)])


# ---- hills -----------------------------------------------------------------------------------------------------

def under(area, top):
    """The part of an area below a line."""
    left, low, right, _ = area.bounds
    across = np.linspace(left - 1, right + 1, 240)
    return area.intersection(Polygon([(left - 1, low - 9), *((x, top(x)) for x in across), (right + 1, low - 9)]).buffer(0))


def hills(area, layers, road, gap=3.7, thick=0.95, clear=1.2, calm=None, floor=0.0):
    """From the far hill to the near one: (top line, ground, ink of the rows or None). Rows fill the space down to the next hill, and stop beside the road."""
    left, _, right, _ = area.bounds
    across, out = np.linspace(left - 1, right + 1, 240), []
    keep = road.buffer(clear) if calm is None else road.buffer(clear).union(calm)
    for i, (top, ground, ink) in enumerate(layers):
        near = layers[i + 1][0] if i + 1 < len(layers) else (lambda x: floor - 3)
        out.append((under(area, top), ground))
        if not ink:
            continue
        count = max(1, round(np.mean([top(x) - near(x) for x in across]) / gap))
        lines = unary_union([LineString([(x, top(x) * (1 - k / count) + near(x) * k / count) for x in across]).buffer(thick / 2, cap_style="flat")
                             for k in range(1, count)]).intersection(area)
        if i + 1 < len(layers):
            lines = lines.difference(under(area, lambda x: near(x) + 0.6))
        out.append((unary_union([p for p in parts(lines.difference(keep)) if p.area > 3]), ink))
    return [(shape, ink) for shape, ink in out if not shape.is_empty]


# ---- reading a finished artwork --------------------------------------------------------------------------------

def seen_along(grounds, line):
    """The colours of the background along a straight line: [(from, to, colour)] in millimetres from its start."""
    out = [(0.0, line.length, PAPER)]
    for shape in grounds:
        hit = shape.area.intersection(line)
        for piece in getattr(hit, "geoms", [hit]):
            if piece.is_empty or piece.length < 1e-6:
                continue
            a, b = sorted(line.project(type(line.centroid)(q)) for q in (piece.coords[0], piece.coords[-1]))
            out = [r for p, q, ink in out for r in ((p, min(q, a), ink), (max(p, b), q, ink)) if r[1] - r[0] > 1e-9] + [(a, b, shape.fill)]
    joined = []
    for p, q, ink in sorted(out):
        if q - p < 0.004:
            continue
        joined = [*joined[:-1], (joined[-1][0], q, ink)] if joined and joined[-1][2] == ink else [*joined, (p, q, ink)]
    return joined


def widest(row, ink=PAPER):
    """The longest stretch of one colour."""
    return max(((p, q) for p, q, colour in row if colour == ink), key=lambda r: r[1] - r[0], default=(0.0, 0.0))


def corner_angles(ring):
    """How far the line turns at each point, with the point."""
    return [(abs((degrees(atan2(c[1] - b[1], c[0] - b[0]) - atan2(b[1] - a[1], b[0] - a[0])) + 180) % 360 - 180), b)
            for a, b, c in zip(ring[-1:] + ring[:-1], ring, ring[1:] + ring[:1])]


# ---- writing a piece -------------------------------------------------------------------------------------------

def dieline(panels, slits, torn):
    """The dieline file, its shift on the page and the size of the blank. An edge of two panels is a fold, or a row of small cuts when it lies
    at a height in `torn`; every other edge is a cut. A slit is a cut that ends inside a panel."""
    names, shared = list(panels), []
    for i, one in enumerate(names):
        for two in names[i + 1:]:
            line = panels[one].intersection(panels[two])
            if line.length > 1:
                shared.append(line if line.geom_type == "LineString" else line_merge(line))
    whole, fold = unary_union(list(panels.values())), unary_union(shared)
    left, top, right, bottom = whole.bounds
    move, page = (MARGIN - left, MARGIN - top), (right - left + 2 * MARGIN, bottom - top + 2 * MARGIN)
    cuts = unary_union([p.exterior for p in panels.values()]).difference(fold.buffer(1e-4))
    flat = lambda line: line.bounds[3] - line.bounds[1] < 1e-6 and any(abs(line.bounds[1] - y) < 1e-6 for y in torn)

    def rows(lines):
        pairs = [pair for line in lines for part in getattr(line, "geoms", [line]) for pair in zip(part.coords, part.coords[1:])]
        return "".join(f'<line x1="{a[0] + move[0]:.3f}" y1="{a[1] + move[1]:.3f}" x2="{b[0] + move[0]:.3f}" y2="{b[1] + move[1]:.3f}"/>' for a, b in pairs)
    spots = [(n, p.representative_point()) for n, p in panels.items()]
    text = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {page[0]:.2f} {page[1]:.2f}" fill="none" stroke="#000000" stroke-width="0.2">'
            f'<g id="CUT">{rows([cuts, *map(LineString, slits)])}</g><g id="CREASE" stroke-dasharray="3 1.5">{rows(s for s in shared if not flat(s))}</g>'
            f'<g id="PERF" stroke-dasharray="1 1">{rows(s for s in shared if flat(s))}</g><g id="GLUE"></g><g id="NAMES" stroke="none">'
            + "".join(f'<circle id="{n}" cx="{q.x + move[0]:.2f}" cy="{q.y + move[1]:.2f}" r="0.5"/>' for n, q in spots) + "</g></svg>\n")
    return text, move, {"width": round(right - left, 2), "height": round(bottom - top, 2)}


def words(items, panel, x, y, size_mm, font, ink, lines, **more):
    items.append({"panel": panel, "kind": "text", "x": round(x, 2), "y": round(y, 2), "size_mm": size_mm, "font": font, "colour": ink, "lines": lines, **more})


def legal(items, panel, x, y, rows, size_mm=2.4, step=1.45, gap=1.2):
    """The lines a label needs, one under the other. Returns where the next line would stand."""
    for label, lines in rows:
        words(items, panel, x, y, size_mm, "label", "black", lines, leading=step, **({"label": label} if label else {}))
        y += size_mm * step * len(lines) + gap
    return y


class Piece:
    """One printed surface: panels on the sheet, its picture, its words. It writes its files and its entry in the record."""

    def __init__(self, folder, ident, prefix, panels, slits=(), torn=()):
        self.folder, self.ident, self.prefix, self.panels = folder, ident, prefix, panels
        self.dieline, self.move, self.size = dieline(panels, slits, torn)

    def file(self, name):
        return f"{self.folder}/{self.prefix}{name}"

    def write(self, object_, mark_width, shapes, items, floods=(), label=None, positions=None, condition=None, form=None):
        data = json.loads((HERE / "brand.json").read_text(encoding="utf-8"))
        tea = next(s for s in data["surfaces"] if s["id"] == "tea-box")
        shown = [n for n in self.panels if not n.startswith("glue")]
        left, top = self.panels[shown[0]].bounds[:2]
        scene = {"panels": shown, "file": self.file("picture.svg"), "x": round(-left - self.move[0], 3), "y": round(-top - self.move[1], 3),
                 "width": round(self.size["width"] + 2 * MARGIN, 2)}
        (HERE / self.folder).mkdir(exist_ok=True)
        save = lambda name, value: (HERE / self.file(name)).write_text(
            value if isinstance(value, str) else json.dumps(value, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        save("dieline.svg", self.dieline)
        save("picture.svg", scene_text(shapes, self.move, self.size))
        save("layout.json", {"floods": [{"panels": shown, "colour": "paper"}, *floods], "scenes": [scene], "items": items})
        entry = {"id": self.ident, "object": object_, "material": tea["material"], "process": tea["process"], "mark_width_mm": mark_width,
                 "press": {**tea["press"], **({"condition": condition} if condition else {})},
                 "dieline": {"generator": "design-os-brand", "style": "drawn", "size_mm": self.size, "svg": self.file("dieline.svg")},
                 **({"label": {**tea["label"], **label}} if label else {}), "layout": self.file("layout.json"), "artwork": self.file("artwork.svg")}
        if positions:
            save("poses.json", {"poses": positions})
            entry["poses"] = self.file("poses.json")
        if form:
            entry["mark_form"] = form
            entry["press"]["condition"] = entry["press"]["condition"].replace("offset 4 màu", "offset 4 màu và 1 mực pha")
            one_ink(data, form)
        known = [s["id"] for s in data["surfaces"]]
        data["surfaces"] = [entry if s["id"] == self.ident else s for s in data["surfaces"]] + ([] if self.ident in known else [entry])
        rec.save(HERE, data)
        compose.write(HERE, self.ident)


def one_ink(data, form):
    """The same drawing as the master, with every shape in the one green ink that the printer mixes beforehand."""
    ink = next("#" + "".join(f"{round(v * 255):02x}" for v in c["srgb"]) for c in data["colours"] if c["role"] == "pine-ink")
    file = next(f["file"] for f in data["mark"]["forms"] if f["id"] == form)
    (HERE / file).write_text(re.sub(r'fill="#[0-9a-f]{6}"', f'fill="{ink}"', (HERE / data["mark"]["master"]).read_text(encoding="utf-8")), encoding="utf-8")


def read(ident):
    """The finished artwork of a surface, as the tool reads it."""
    data = rec.load(HERE)
    return artwork.load(HERE, compose.find_surface(data, ident))


def limit(name, ident):
    surface = compose.find_surface(rec.load(HERE), ident)
    return limits.pick(name, surface["material"], surface)["value"]


def told(ident):
    """What the tool finds on this surface."""
    data = rec.load(HERE)
    found = [*rec.problems(data), *artwork.check(HERE, only=ident)["findings"]]
    print(ident, "ok" if not found else "FAIL")
    for finding in found:
        print("  ", finding)
    return found


def judged(rows):
    """Print rows of (claim, holds, words) and return those that fail."""
    for claim, holds, said in rows:
        print(f"  {'ok  ' if holds else 'FAIL'} {claim}: {said}")
    return [r for r in rows if not r[1]]


def proved(sound, faults):
    """`sound` are the rows of the artwork as it is: all must hold, or a caught fault proves nothing. Each fault is (what is broken, the claim it
    must stop, the rows it gives). Returns how many claims failed, faults were missed, or claims have no fault."""
    failed = judged(sound)
    left = {name for name, *_ in sound} - {claim for _, claim, _ in faults}
    missed = 0
    for title, claim, rows in faults:
        caught = any(name == claim and not holds for name, holds, _ in rows)
        missed += not caught
        print(f"  {'caught' if caught else 'MISSED'}: {title}")
    for name in left:
        print(f"  NO FAULT PLANTED for: {name}")
    return len(failed) + missed + len(left)


__all__ = ["BUD", "HERE", "LEAF", "MARGIN", "OFF", "PAPER", "PINE", "STAND_IN", "Piece", "bend", "corner_angles", "hills", "judged", "legal", "limit",
           "parts", "proved", "read", "seen_along", "smooth", "taper", "told", "turned_over", "under", "widest", "words"]
