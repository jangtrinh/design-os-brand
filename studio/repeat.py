"""A pattern laid over a room: one tile of a drawing whose kind is `pattern`, again and again, as it would lie on cloth or paper."""
import math

from page import rec

TILE = 0.25                                                     # the width of one tile without `tile`, as a share of the shorter side


def is_pattern(data, name):
    return any(one["kind"] == "pattern" and one["file"] == name for one in data.get("drawings", []))


def refuse(data, row, name):
    """`tile` says how large one tile is. On anything that is no pattern it would do nothing, and nobody would notice."""
    if "tile" in row and not is_pattern(data, name):
        raise rec.RecordError(f"{name}: `tile` is only for a drawing that the record lists with the kind `pattern`")


def lay(page, name, x, y, wide, tall, share=TILE):
    """Tiles of whole pixels, so that no hairline shows between them. The file goes in once and is used again for each tile."""
    _, _, w, h = page.box(rec.inside(page.brand, name))
    across = max(8, round(share * min(page.wide, page.high)))
    down = max(8, round(across * h / w))
    page.drawing(name, 0, 0, across, down)
    one, mark = page.out.pop().replace("<svg ", '<svg preserveAspectRatio="none" ', 1), f"tile-{len(page.out)}"
    places = "".join(f'<use href="#{mark}" x="{left}" y="{top}"/>' for top in range(0, math.ceil(tall), down) for left in range(0, math.ceil(wide), across))
    page.out.append(f'<svg x="{x:.2f}" y="{y:.2f}" width="{wide:.2f}" height="{tall:.2f}" viewBox="0 0 {wide:.2f} {tall:.2f}"><defs><g id="{mark}">{one}</g></defs>{places}</svg>')
