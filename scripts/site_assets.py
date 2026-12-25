"""The pictures and the box of the website, made from the examples.

  docs/assets/box.json      the tea box: outline of each panel and the fold it hangs on, from the box's own dieline
  docs/assets/img/*.webp    the printed sheet, one corner of it before the cut, and the pictures of both brands

Run it after an example changes: python3 scripts/site_assets.py. It needs librsvg. The clips and the two group pictures
(film/*-open*.mp4, img/*-open*.webp, img/*-all*.webp) are Blender pictures of the same print files, made for the film. The two pictures of
web pages (img/*-page.webp) are the first screen of examples/*/page/index.html in a browser, 1440 by 1080 pixels.
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from PIL import Image, ImageDraw  # noqa: E402
from shapely.geometry import LineString  # noqa: E402
from shapely.ops import unary_union  # noqa: E402

from design_os_brand import fold, poses, record as rec  # noqa: E402

OUT, TEA = ROOT / "docs/assets", ROOT / "examples/lung-deo"
SHEET_PX, CORNER_PX, CORNER = 8, 44, (118, 8.4, 46, 28)
WIDE, WEBP = 1600, {"quality": 84, "method": 6}
PICTURES = {"lung-deo": ("stage/halfway", "stage/levels", "stage/refill", "stage/sachet", "stage/coasters", "goods/shirt", "goods/mug", "launch/story"),
            "cham-pha": ("stage/cham", "stage/mam", "stage/bags", "stage/picks", "goods/shirt", "goods/bag")}


def crease_tree(box, entry):
    """Each panel, the panel it hangs on, one point and the direction of the fold between them, and the angle when shut."""
    creases, root = fold._creases(box), entry["root"]
    seen, waiting, tree = {root}, [root], [{"name": root}]
    while waiting:
        here = waiting.pop(0)
        for other, first, last in creases[here]:
            if other in seen:
                continue
            seen.add(other)
            waiting.append(other)
            long = LineString([first, last]).length
            x, y = ((q - p) / long for p, q in zip(first, last))
            middle = box.panels[other].representative_point()
            side = -1 if (middle.x - first[0]) * y - (middle.y - first[1]) * x > 0 else 1
            tree.append({"name": other, "on": here, "at": first, "axis": [side * x, side * y], "angle": entry["folds"].get(other, 0)})
    for panel in tree:
        panel["ring"] = [[round(v, 3) for v in p] for p in list(box.panels[panel["name"]].exterior.coords)[:-1]]
    return tree


def raster(svg, scale):
    with tempfile.TemporaryDirectory() as folder:
        file = Path(folder) / "sheet.png"
        page = [float(v) for v in svg.read_text(encoding="utf-8").split('viewBox="')[1].split('"')[0].split()]
        subprocess.run(["rsvg-convert", "--unlimited", "-w", str(round(page[2] * scale)), str(svg), "-o", str(file)], check=True)
        return page, Image.open(file).convert("RGBA")


def cut(image, shape, scale, smooth=4):
    """What is left of the printed sheet once it is cut."""
    mask = Image.new("L", (image.width * smooth, image.height * smooth))
    for part in getattr(shape, "geoms", [shape]):
        ImageDraw.Draw(mask).polygon([(x * scale * smooth, y * scale * smooth) for x, y in part.exterior.coords], fill=255)
    paper = Image.new("RGBA", image.size, "#ffffff")
    paper.alpha_composite(image)
    paper.putalpha(mask.resize(image.size, Image.LANCZOS))
    return paper


def main():
    data = rec.load(TEA)
    entry = json.loads((TEA / "box/shut.json").read_text(encoding="utf-8"))["poses"][0]["packs"][0]
    box = poses.Stage(TEA, data).box(entry["surface"])
    (OUT / "img").mkdir(parents=True, exist_ok=True)
    art = TEA / "box/artwork.svg"
    page, flat = raster(art, SHEET_PX)
    whole = unary_union(list(box.panels.values())).buffer(0.02).buffer(-0.02)
    cut(flat, whole, SHEET_PX).save(OUT / "img/sheet.webp", **WEBP)
    (OUT / "box.json").write_text(json.dumps({"page": page[2:], "panels": crease_tree(box, entry)}, separators=(",", ":")), encoding="utf-8")
    _, fine = raster(art, CORNER_PX)
    x, y, w, h = CORNER
    fine.crop([round(v * CORNER_PX) for v in (x, y, x + w, y + h)]).save(OUT / "img/corner.webp", **WEBP)
    for brand, names in PICTURES.items():
        for name in names:
            picture = Image.open(ROOT / f"examples/{brand}/{name}.jpg").convert("RGB")
            picture.thumbnail((WIDE, WIDE), Image.LANCZOS)
            picture.save(OUT / f"img/{brand}-{Path(name).name}.webp", **WEBP)
    print(f"{len(box.panels)} panels, {sum(len(v) for v in PICTURES.values())} pictures")


if __name__ == "__main__":
    main()
