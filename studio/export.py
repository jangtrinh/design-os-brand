"""Hand folded packs and their real print artwork to the picture studio.

Run: python studio/export.py BRAND SCENE.json OUT
Each pack of the scene is folded from its own dieline, and its surface is the artwork file that goes to the printer.
A pack or a label that was never composed cannot be shown. Nothing here draws.
"""
import json
import subprocess
import sys
from pathlib import Path

from shapely.geometry import Point

from design_os_brand import compose, poses, record as rec

DOTS_PER_MM = 16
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
    text = source.read_text(encoding="utf-8")
    page = [float(v) for v in text.split('viewBox="')[1].split('"')[0].split()]
    file = out / f"{ident}.png"
    paper = next((compose.hex_of(c["srgb"]) for c in data["colours"] if c["role"] == "paper"), "#ffffff")
    subprocess.run(["rsvg-convert", "-w", str(round(page[2] * DOTS_PER_MM)), "-b", paper, str(source), "-o", str(file)], check=True)
    return {"file": str(file.resolve()), "page": page}


def main(brand, scene, out):
    brand, out = Path(brand).resolve(), Path(out)
    out.mkdir(parents=True, exist_ok=True)
    data, plan = rec.load(brand), json.loads(Path(scene).read_text(encoding="utf-8"))
    stage, used, items = poses.Stage(brand, data), set(), []
    for item in plan["items"]:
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
        items.append(item)
    colours = {c["role"]: compose.hex_of(c["srgb"]) for c in data["colours"]}
    ready = {**plan, "brand": str(brand), "colours": colours, "items": items, "art": {i: picture(brand, data, i, out) for i in sorted(used)}}
    (out / "ready.json").write_text(json.dumps(ready), encoding="utf-8")
    print(f"{len(items)} item(s), {len(used)} artwork file(s) ready in {out}")


if __name__ == "__main__":
    main(*sys.argv[1:4])
