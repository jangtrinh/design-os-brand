"""What the small pieces share on the table: a piece of the printed sheet, and a glass of tea. Used by sachet.py, coasters.py and refill.py here.

Sizes are millimetres. A place on a sheet is (x to the right, y down), measured from the top left corner of the page of the artwork.
"""
import re
from pathlib import Path

HIGH, TOP, FOOT, WALL, FLOOR, WATER = 90.0, 39.0, 33.0, 2.5, 5.0, 51.3       # a plain glass of 300 ml with 150 ml of tea


class Sheet:
    """The artwork of one surface, and where its dieline stands on the page."""

    def __init__(self, item, plan, studio, objects, **look):
        self.studio, self.objects, self.art, self.name = studio, objects, plan["art"][item["label"]], item["label"]
        self.file = Path(plan["brand"]) / item["dieline"]["svg"]
        size = item["dieline"]["size_mm"]
        self.left, self.top = (self.art["page"][2] - size["width"]) / 2, (self.art["page"][3] - size["height"]) / 2
        self.skin = studio.material(f"{self.name} print", image=self.art["file"], **{"rough": 0.5, "coat": 0.12, "grain": 0.1, **look})

    def piece(self, name, points, sheet, faces, smooth=True):
        """A surface that wears the print: one place on the page for each point."""
        page = self.art["page"]
        thing = self.objects._object(name, points, faces, self.skin, smooth)
        uv = thing.data.uv_layers.new(name="art")
        for loop in thing.data.loops:
            x, y = sheet[loop.vertex_index]
            uv.data[loop.index].uv = ((x - page[0]) / page[2], 1 - (y - page[1]) / page[3])
        return thing

    def grid(self, name, across, up, place, spot, back=False):
        """A curved piece: `place` gives the point in space for each pair, `spot` its place on the page."""
        pairs, wide = [(a, b) for b in up for a in across], len(across)
        faces = [(r * wide + c, r * wide + c + 1, (r + 1) * wide + c + 1, (r + 1) * wide + c) for r in range(len(up) - 1) for c in range(wide - 1)]
        return self.piece(name, [place(*p) for p in pairs], [spot(*p) for p in pairs], [f[::-1] for f in faces] if back else faces)

    def outline(self):
        """The longest closed cut of the dieline, as places on the page. Slits end inside, so they are left out."""
        text = self.file.read_text(encoding="utf-8")
        text = text[text.index('id="CUT"'):text.index('id="CREASE"')]
        beside = {}
        for x1, y1, x2, y2 in re.findall(r'<line x1="([^"]+)" y1="([^"]+)" x2="([^"]+)" y2="([^"]+)"', text):
            a, b = (round(float(x1), 2), round(float(y1), 2)), (round(float(x2), 2), round(float(y2), 2))
            if a != b:
                beside.setdefault(a, []).append(b)
                beside.setdefault(b, []).append(a)
        rings, seen = [], set()
        for start in beside:
            ring, here = [], start
            while here not in seen and len(beside[here]) == 2:
                seen.add(here)
                ring.append(here)
                here = next((p for p in beside[here] if p not in seen), start)
            if len(ring) > 2:
                rings.append(ring)
        return max(rings, key=len)


def spread(first, last, count):
    return [first + (last - first) * n / count for n in range(count + 1)]


def glass(studio, objects, full=True, colour="#dfe8a6"):
    """It stands with its middle at 0, 0. The tea reaches a hair into the wall, so no air shows between them."""
    slope = (TOP - FOOT) / HIGH
    inner = lambda z: FOOT - WALL + slope * z
    outer = objects.soft([(0.01, 0), (FOOT, 0), (TOP, HIGH), (TOP - WALL, HIGH), (inner(FLOOR), FLOOR), (0.01, FLOOR)], reach=1.4)
    objects.turned("glass", outer, objects.glass("clear glass"))
    if not full:
        return
    tea = objects.glass("tea", colour)
    tea.node_tree.nodes["Principled BSDF"].inputs["IOR"].default_value = 1.33
    objects.turned("tea", [(0.01, FLOOR - 0.05), (inner(FLOOR) + 0.08, FLOOR - 0.05), (inner(WATER) + 0.08, WATER), (0.01, WATER)], tea)
