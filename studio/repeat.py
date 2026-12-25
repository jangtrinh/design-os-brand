"""A pattern laid over a room: one tile of a drawing whose kind is `pattern`, again and again, as it would lie on cloth or paper."""
import base64
import math
import subprocess

from page import rec

TILE = 0.25                                                     # the width of one tile without `tile`, as a share of the shorter side


def is_pattern(data, name):
    return any(one["kind"] == "pattern" and one["file"] == name for one in data.get("drawings", []))


def refuse(data, row, name):
    """`tile` says how large one tile is. On anything that is no pattern it would do nothing, and nobody would notice."""
    if "tile" in row and not is_pattern(data, name):
        raise rec.RecordError(f"{name}: `tile` is only for a drawing that the record lists with the kind `pattern`")


def lay(page, name, x, y, wide, tall, share=TILE):
    """Tiles on whole pixels, painted into one picture. As separate tiles they show a hairline between them wherever the page is seen at another size."""
    _, _, w, h = page.box(rec.inside(page.brand, name))
    across = max(8, round(share * min(page.wide, page.high)))
    down, room = max(8, round(across * h / w)), (math.ceil(wide), math.ceil(tall))
    page.drawing(name, 0, 0, across, down)
    one = page.out.pop().replace("<svg ", '<svg preserveAspectRatio="none" ', 1)
    places = "".join(f'<use href="#tile" x="{left}" y="{top}"/>' for top in range(0, room[1], down) for left in range(0, room[0], across))
    body = f'<svg xmlns="http://www.w3.org/2000/svg" width="{room[0]}" height="{room[1]}" viewBox="0 0 {room[0]} {room[1]}"><defs><g id="tile">{one}</g></defs>{places}</svg>'
    done = subprocess.run(["rsvg-convert", "--unlimited"], input=body.encode(), capture_output=True, check=True, timeout=60)
    page.out.append(f'<svg x="{x:.2f}" y="{y:.2f}" width="{wide:.2f}" height="{tall:.2f}" viewBox="0 0 {wide:.2f} {tall:.2f}">'
                    f'<image width="{room[0]}" height="{room[1]}" href="data:image/png;base64,{base64.b64encode(done.stdout).decode()}"/></svg>')
