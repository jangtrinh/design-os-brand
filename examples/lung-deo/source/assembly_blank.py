"""The flat blank as the die cuts it, seen from the print side, each part named once."""
from types import SimpleNamespace

from shapely import affinity
from shapely.ops import unary_union

from assembly_page import CUT, FOLD, PRINT
from assembly_view import _chains, _segments


def flat(sheet, box, room, names, tone=PRINT, panels=None):
    """Draw the panels of a dieline into a room of the page. names: (word, panel, (dx, dy) of the word from its part in mm).

    A panel written "hole:x" names the first hole of panel x. Returns the scale and the way from the dieline to the page.
    """
    page = sheet.page
    chosen = {n: p for n, p in box.panels.items() if panels is None or n in panels}
    left, top, right, bottom = unary_union(list(chosen.values())).bounds
    x0, y0, x1, y1 = room
    k = min((x1 - x0) / (right - left), (y1 - y0) / (bottom - top))
    dx, dy = x0 + ((x1 - x0) - k * (right - left)) / 2 - k * left, y0 + ((y1 - y0) - k * (bottom - top)) / 2 - k * top
    at = lambda p: (dx + k * p[0], dy + k * p[1])
    for panel in chosen.values():
        rings = [[at(q) for q in r.coords] for r in [panel.exterior, *panel.interiors]]
        d = "".join("M" + "L".join(f"{x:.2f} {y:.2f}" for x, y in r) + "Z" for r in rings)
        page.raw(f'<path d="{d}" fill="{tone}" fill-rule="evenodd"/>')
    for panel in chosen.values():
        for line, crease in _chains(list(_segments(SimpleNamespace(spot=SimpleNamespace(area=panel), creases=box.creases)))):
            page.line([at(q) for q in line], 0.3, FOLD if crease else CUT, "1.6 1" if crease else "")
    for word, panel, (ox, oy) in names:
        if panel.startswith("hole:"):
            spot = box.panels[panel[5:]].interiors[0].centroid
        else:
            spot = box.panels[panel].representative_point()
        px, py = at((spot.x, spot.y))
        lx, baseline = page.free(px + ox, py + oy + 1.8, word, inside=room, on=True)
        ly = baseline - 1.8
        since = len(page.notes)
        wide = page.say(lx, ly + 1.8, word, "middle", on=True)
        page.block(since)
        if abs(lx - px) > 6 or abs(ly - py) > 6:
            page.leader((px, py))
        sheet.named.add(word)
    return k, at
