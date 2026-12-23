"""Nối đường on the table: one coaster for each item, 90 x 90 x 1.5 mm, print on both sides of a grey board. `show` names it; `glass` stands a glass on it: `empty` or `tea`."""
import sys
from pathlib import Path

sys.path[:0] = [str(Path(studio.__file__).parent), str(Path(__file__).parent)]  # noqa: F821  the studio puts itself here before it runs this file
import objects  # noqa: E402
import ware  # noqa: E402

SIDE, GUTTER, THICK, CUT = 90.0, 10.0, 1.5, 0.25
COLUMN_ROW = {"bend": (0, 0), "hairpin": (1, 0), "fork": (0, 1), "stop": (1, 1)}         # its place on the sheet, from the top left


def make(item, plan):
    """The middle of the coaster is at 0, 0 and it lies on the table."""
    sheet = ware.Sheet(item, plan, studio, objects, rough=0.45, coat=0.15)  # noqa: F821
    column, row = COLUMN_ROW[item["show"]]
    left, top, half = sheet.left + column * (SIDE + GUTTER), sheet.top + row * (SIDE + GUTTER), SIDE / 2
    turned = 2 * (sheet.left + 1.5 * (SIDE + GUTTER)) + SIDE + GUTTER - left - GUTTER             # the back lies mirrored on the right half of the sheet
    marks = [-half, -half + CUT, half - CUT, half]
    down = lambda x, y: CUT * 0.6 if max(abs(x), abs(y)) > half - 0.01 else 0.0               # the cut presses the edge down a little
    sheet.grid("top", marks, marks, lambda x, y: (x, y, THICK - down(x, y)), lambda x, y: (left + half + x, top + half - y))
    sheet.grid("under", marks, marks, lambda x, y: (x, y, down(x, y)), lambda x, y: (turned + half - x, top + half - y), back=True)
    board = studio.material("grey board", colour="#cfcabd", rough=0.85, grain=0.3)  # noqa: F821
    ring = [(-half, -half), (half, -half), (half, half), (-half, half)]
    objects._object("edge", [(x, y, z) for z in (CUT * 0.6, THICK - CUT * 0.6) for x, y in ring], [(n, (n + 1) % 4, 4 + (n + 1) % 4, 4 + n) for n in range(4)], board, smooth=False)
    if item.get("glass"):
        import bpy
        before = set(bpy.data.objects)
        ware.glass(studio, objects, full=item["glass"] == "tea")  # noqa: F821
        for thing in set(bpy.data.objects) - before:
            thing.location.z += (THICK + 0.05) * objects.MM
