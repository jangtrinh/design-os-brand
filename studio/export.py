"""Hand folded packs, clothes and things, with their real print artwork, to the picture studio.

Run: python studio/export.py BRAND SCENE.json OUT
Each pack of the scene is folded from its own dieline, and its surface is the artwork file that goes to the printer.
A shirt or a mug carries the print files that `goods` names: {"goods": "road-shirt", "face": "back", "at": [0, 0, 0], "turn": 8}.
A pack or a label that was never composed cannot be shown. Nothing here draws.
"""
import json
import subprocess
import sys
from pathlib import Path

from shapely.geometry import Point

from design_os_brand import compose, poses, record as rec, shots, svg

DOTS_PER_MM = 16
WIDEST = 4096                                                  # dots across one print on cloth or on a mug
MAKERS = {"shirt": "shirt", "bag": "bag", "cap": "cap", "mug": "cup", "cup": "cup", "bottle": "cup"}
SHOWN = {"pack", "label", "goods", "maker"}                     # what puts something on the table; an item without one of them is a slip of the pen
NEAR = 0.02


def _ring(coords, others):
    """One closed outline, with a point added wherever another panel has a corner on it, so both sides of a fold match."""
    points, full = list(coords)[:-1], []
    for start, end in zip(points, points[1:] + points[:1]):
        full.append(start)
        long = ((end[0] - start[0]) ** 2 + (end[1] - start[1]) ** 2) ** 0.5
        if long < NEAR:
            continue
        along = ((end[0] - start[0]) / long, (end[1] - start[1]) / long)
        inside = []
        for p in others:
            t = (p[0] - start[0]) * along[0] + (p[1] - start[1]) * along[1]
            off = abs((p[0] - start[0]) * along[1] - (p[1] - start[1]) * along[0])
            if NEAR < t < long - NEAR and off < NEAR:
                inside.append((round(t, 3), p))
        full += [p for _, p in sorted(set(inside))]
    return full


def panels(box, placed, hide=()):
    """Corners on the sheet and in space for each panel, and which corners lie on a fold."""
    creases = box.creases
    corners = {n: [p for ring in (a.exterior, *a.interiors) for p in list(ring.coords)[:-1]] for n, a in box.panels.items()}
    found = []
    for name, spot in placed.items():
        if name in hide:
            continue
        others = [p for n, points in corners.items() if n != name for p in points]
        rings = [_ring(r.coords, others) for r in (spot.area.exterior, *spot.area.interiors)]
        found.append({"name": name, "normal": spot.printed,
                      "rings": [[{"sheet": p, "space": spot.at(*p), "fold": creases.distance(Point(p)) < NEAR} for p in ring] for ring in rings]})
    return found


def picture(folder, data, ident, out):
    """The artwork file as pixels, and the size of its page in mm. Where nothing is printed the board shows, so it is laid on paper white."""
    surface = compose.find_surface(data, ident)
    if not surface.get("artwork"):
        raise SystemExit(f"{ident}: it has no artwork file yet, so there is nothing to photograph; compose it first")
    source = rec.inside(folder, surface["artwork"])
    page = page_of(source)
    file = out / f"{ident}.png"
    paper = next((compose.hex_of(c["srgb"]) for c in data["colours"] if c["role"] == "paper"), "#ffffff")
    subprocess.run(["rsvg-convert", "-w", str(round(page[2] * DOTS_PER_MM)), "-b", paper, str(source), "-o", str(file)], check=True)
    return {"file": str(file.resolve()), "page": page}


def page_of(source):
    try:
        return list(svg.page(source))
    except svg.SvgError as error:
        raise SystemExit(str(error)) from None


def thing(folder, data, ident, out):
    """One row of `goods`, ready for its maker: the cloth as a colour, and each print as pixels on a clear ground."""
    row = next((one for one in data.get("goods", []) if one["id"] == ident), None)
    if row is None:
        raise SystemExit(f"{ident}: `goods` has no such thing; it has {', '.join(one['id'] for one in data.get('goods', [])) or 'nothing yet'}")
    if row["kind"] not in MAKERS:
        raise SystemExit(f"{ident}: the studio has no maker for a {row['kind']}; it has {', '.join(MAKERS)}")
    prints, cloth = [], next((compose.hex_of(c["srgb"]) for c in data["colours"] if c["role"] == row["colour"]), None)
    if cloth is None:
        raise SystemExit(f"{ident}: no colour has the role {row['colour']}; there are {', '.join(c['role'] for c in data['colours'])}")
    for one in row["prints"]:
        source, file = rec.inside(folder, one["file"]), out / f"{ident}-{one['id']}.png"
        page = page_of(source)
        subprocess.run(["rsvg-convert", "-w", str(min(WIDEST, round(one["width_mm"] * DOTS_PER_MM))), str(source), "-o", str(file)], check=True)
        prints.append({key: one[key] for key in ("id", "face", "process", "width_mm", "at")} | {"png": str(file.resolve()), "svg": str(source.resolve()), "page": page})
    return {"id": ident, "kind": row["kind"], "cloth": cloth, "size": row.get("size", {}), "prints": prints}


def main(brand, scene, out):
    brand, out = Path(brand).resolve(), Path(out)
    out.mkdir(parents=True, exist_ok=True)
    data, plan = rec.load(brand), json.loads(Path(scene).read_text(encoding="utf-8"))
    stage, used, items = poses.Stage(brand, data), set(), []
    for number, item in enumerate(plan["items"]):
        if not SHOWN & set(item):
            raise SystemExit(f"item {number} of the scene shows nothing: it has {', '.join(item)}, and it needs {', '.join(sorted(SHOWN))}")
        if "pack" in item:
            file = json.loads((brand / item["pack"]).read_text(encoding="utf-8"))["poses"]
            pose = next((p for p in file if p.get("name") == item["pose"]), None) if "pose" in item else file[0]
            if pose is None:
                raise SystemExit(f"{item['pack']}: no position is called {item['pose']!r}; it has {', '.join(p.get('name', '?') for p in file)}")
            found = stage.findings(pose)
            if found:
                raise SystemExit(f"{item['pack']}: the pack does not close: {found[0]}")
            folded = []
            for entry, placed in stage.fold(pose):
                used.add(entry["surface"])
                folded.append({"surface": entry["surface"], "inside": stage.colour(entry["inside"]) if "inside" in entry else poses.BOARD,
                               "panels": panels(stage.box(entry["surface"]), placed, entry.get("hide", ()))})
            shapes = [{**s, "fill": stage.colour(s["fill"])} for s in pose.get("shapes", ())]
            item = {**item, "folded": folded, "shapes": shapes}
        elif "label" in item:
            used.add(item["label"])
            item = {**item, "dieline": compose.find_surface(data, item["label"])["dieline"]}
        elif "goods" in item:
            ready = thing(brand, data, item["goods"], out)
            item = {**item, "goods": ready, "maker": str(Path(__file__).resolve().parent / "goods" / f"{MAKERS[ready['kind']]}.py")}
        items.append(item)
    colours = {c["role"]: compose.hex_of(c["srgb"]) for c in data["colours"]}
    ready = {**plan, "brand": str(brand), "colours": colours, "items": items, "art": {i: picture(brand, data, i, out) for i in sorted(used)}}
    ready["made_from"] = shots.digest(brand, Path(scene).resolve())
    (out / "ready.json").write_text(json.dumps(ready), encoding="utf-8")
    print(f"{len(items)} item(s), {len(used)} artwork file(s) ready in {out}")


if __name__ == "__main__":
    main(*sys.argv[1:4])
