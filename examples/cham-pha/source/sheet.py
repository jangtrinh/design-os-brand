"""Shared by the piece scripts: a drawn dieline from faces, a page drawing under the words, the surface in the record, and the checks."""
import json
from pathlib import Path
from xml.etree import ElementTree

import shapely
from shapely import affinity
from shapely.geometry import LineString
from shapely.ops import polygonize, unary_union

from design_os_brand import artwork, compose, dieline as tools, record as rec, svg as drawing, typeface

BRAND = Path(__file__).resolve().parents[1]
RED, INK, WHITE = "#d8301f", "#2b2523", "#ffffff"
MARK_BOX = [float(v) for v in (BRAND / "mark/master.svg").read_text(encoding="utf-8").split('viewBox="')[1].split('"')[0].split()]
MARK_TALL = MARK_BOX[3] / MARK_BOX[2]
PAIRS = [{"front": "paper", "back": "chilli", "use": "text"}]


def ink_of(role):
    """The colour of the record as a drawing writes it."""
    data = json.loads((BRAND / "brand.json").read_text(encoding="utf-8"))
    return next(compose.hex_of(c["srgb"]) for c in data["colours"] if c["role"] == role)


def letters(words, size, font="Bold"):
    """The words as a shape, y down, the baseline at 0 and the first letter at 0."""
    line = typeface.outline(BRAND / f"fonts/BricolageGrotesque-{font}.ttf", words, size)
    page = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 9 9"><path d="{line.d}" fill="#000000"/></svg>'
    return unary_union([s.area for s in drawing.read_text(page).shapes])


def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(value if isinstance(value, str) else json.dumps(value, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def flip(x0, y0, mirrored=False):
    """design mm to sheet mm; the sheet has y down, the back of a piece is seen from behind"""
    return lambda g: affinity.affine_transform(g, [-1 if mirrored else 1, 0, 0, -1, x0, y0])


def rings_of(g):
    for p in getattr(g, "geoms", [g]):
        if p.geom_type == "Polygon" and not p.is_empty:
            yield p.exterior
            yield from p.interiors


def path_of(g):
    return "".join("M" + "L".join(f"{x:.3f} {y:.3f}" for x, y in r.coords[:-1]) + "Z" for r in rings_of(g))


def svg(width, height, shapes, extra=""):
    body = "".join(f'<path d="{path_of(g)}" fill="{fill}" fill-rule="evenodd"/>' for g, fill in shapes if not g.is_empty)
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width:g} {height:g}" width="{width:g}mm" height="{height:g}mm">{body}{extra}</svg>\n'


def dieline(path, panels, margin=8):
    """panels: {name: polygon in sheet mm, y down}. Faces that no panel owns are punched holes. Returns (size, page width, page height, panels)."""
    outline = unary_union([shapely.set_precision(LineString(r.coords), 0.01) for g in panels.values() for r in rings_of(g)])
    cuts = []
    for part in getattr(outline, "geoms", [outline]):
        c = [(round(x, 3), round(y, 3)) for x, y in part.coords]
        cuts += [f'<line x1="{a[0]}" y1="{a[1]}" x2="{b[0]}" y2="{b[1]}"/>' for a, b in zip(c, c[1:]) if a != b]
    layer = f'<g id="CUT">{"".join(cuts)}</g>'
    xml = ElementTree.fromstring(f'<svg xmlns="http://www.w3.org/2000/svg">{layer}</svg>')
    faces = list(polygonize(unary_union([tools._lines(xml, "CUT")])))
    own = {n: max(faces, key=lambda f: f.intersection(g).area) for n, g in panels.items()}
    names, taken, holes = [], {}, 0
    for face in faces:
        here = face.representative_point()
        owner = [n for n, f in own.items() if f is face]
        if not owner:
            holes += 1
        name = owner[0] if owner else f"hole-{holes}"
        taken[name] = face
        names.append(f'<circle id="{name}" cx="{here.x:.6f}" cy="{here.y:.6f}" r="0.5"/>')
    missing = set(panels) - set(taken)
    if missing:
        raise SystemExit(f"these panels did not close: {sorted(missing)}")
    short = [n for n, g in panels.items() if taken[n].area < g.area * 0.97]
    if short:
        raise SystemExit(f"these panels lost part of their area in the cut lines: {short}")
    left, top, right, low = unary_union(faces).bounds
    width, height = round(right + margin, 2), round(low + margin, 2)
    save(path, f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width:g} {height:g}" fill="none" stroke="#000000" stroke-width="0.2">'
               f'{layer}<g id="NAMES">{"".join(names)}</g></svg>\n')
    size = {"width": round(right - left, 2), "height": round(low - top, 2)}
    return size, width, height, {n: taken[n] for n in panels}


def scene(folder, name, shapes, panels, width, height):
    """the flat drawing under the words, placed one to one. shapes: [(polygon in sheet mm, fill)]"""
    shapes = [(g, f) for g, f in shapes if not g.is_empty]
    save(folder / name, svg(width, height, shapes))
    left, top, right, _ = unary_union([g for g, _ in shapes]).bounds
    first = next(iter(panels.values())).bounds
    return {"panels": list(panels), "file": f"{folder.name}/{name}", "x": round(left - first[0], 3), "y": round(top - first[1], 3), "width": round(right - left, 3)}


def white_plate(path, ink, clear, width, height, choke=0.2):
    """The white under all ink on clear film; white words are this white seen through the ink. It stops `choke` short of every clear place,
    so a small shift between two inks shows no white line there."""
    white = ink.difference(clear.buffer(choke, join_style=2))
    save(path, f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width:g} {height:g}" width="{width:g}mm" height="{height:g}mm">'
               f'<path d="{path_of(white)}" fill="#000000" fill-rule="evenodd"/></svg>\n')


class Items:
    """the words and marks of a layout, given in sheet mm"""

    def __init__(self, panels):
        self.panels, self.list = panels, []

    def words(self, panel, x, y, size, lines, ink="stone", font="display", **more):
        left, top = self.panels[panel].bounds[:2]
        lines = [lines] if isinstance(lines, str) else lines
        self.list.append({"panel": panel, "kind": "text", "x": round(x - left, 3), "y": round(y - top, 3), "size_mm": size, "font": font, "colour": ink, "lines": lines, **more})

    def mark(self, panel, x, y, wide, **more):
        """x, y are the middle of the mark"""
        left, top = self.panels[panel].bounds[:2]
        self.list.append({"panel": panel, "kind": "mark", "x": round(x - wide / 2 - left, 3), "y": round(y - wide * MARK_TALL / 2 - top, 3), "width": wide, **more})


def surface(ident, folder, said, size, mark_wide, material="coated-board", process="offset", label=None, form=None):
    first = json.loads((BRAND / "brand.json").read_text(encoding="utf-8"))["surfaces"][0]["press"]
    press = {**first, "condition": f"{process}, điều kiện in chưa chốt với nhà in"}
    out = {"press": press, "id": ident, "object": said, "material": material, "process": process, "mark_width_mm": mark_wide,
           "dieline": {"generator": "design-os-brand", "style": "drawn", "size_mm": size, "svg": f"{folder.name}/{ident}-dieline.svg"},
           "layout": f"{folder.name}/{ident}-layout.json", "artwork": f"{folder.name}/{ident}-artwork.svg"}
    return {**out, **({"mark_form": form} if form else {}), **({"label": label} if label else {})}


def record(entry, layout):
    """writes the layout, puts the surface at the end of the record (the first one stays first) and composes the artwork"""
    save(BRAND / entry["layout"], layout)
    data = json.loads((BRAND / "brand.json").read_text(encoding="utf-8"))
    known = [s["id"] for s in data["surfaces"]]
    data["surfaces"] = [entry if s["id"] == entry["id"] else s for s in data["surfaces"]] + ([] if entry["id"] in known else [entry])
    data["pairs"] += [p for p in PAIRS if p not in data["pairs"]]
    rec.save(BRAND, data)
    compose.write(BRAND, entry["id"])


def checked(*idents):
    data = rec.load(BRAND)
    bad = list(rec.problems(data) or [])
    for ident in idents:
        report = artwork.check(BRAND, ident)
        bad += report["findings"]
    print("artwork", " ".join(idents), "ok" if not bad else "")
    for finding in bad:
        print("  ", finding)
    return not bad


def proven(cases):
    """each case: (claim, holds on the real part, holds on the planted fault). The first must be true and the second false."""
    ok = True
    for claim, real, faulty in cases:
        good = bool(real) and not faulty
        ok &= good
        print("ok  " if good else "FAIL", claim, "| planted fault", "caught" if not faulty else "NOT caught")
    return ok
