"""Bẻ mảnh on the table: the card resting on its hinge, seven dishes joined, one just broken off with its film half back."""
import json
import sys
from math import asin, cos, radians, sin
from pathlib import Path

from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).parent))
import parts  # noqa: E402

CARD_THICK, SHEET, PHI, ROLL = 0.5, 0.6, radians(128), 11.0


def inset(ring, by):
    """move every corner of a convex outline inward"""
    c = sum((Vector(p) for p in ring), Vector((0, 0))) / len(ring)
    out = []
    for i, p in enumerate(ring):
        a, b, p = Vector(ring[i - 1]), Vector(ring[(i + 1) % len(ring)]), Vector(p)

        def normal(u, v):
            d = (v - u).normalized()
            m = Vector((-d.y, d.x))
            return m if m.dot(c - u) > 0 else -m
        n1, n2 = normal(a, p), normal(p, b)
        out.append((p + (n1 + n2) * (by / max(0.5, 1 + n1.dot(n2))))[:])
    return out


def make(item, plan):
    g = json.loads((Path(plan["brand"]) / item["geometry"]).read_text(encoding="utf-8"))
    share = round(g["share"] * 100)
    card_art, film_art = plan["art"][f"slab{share}-card"], plan["art"][f"slab{share}-film"]
    fx, fy = g["film"]["offset"]
    top = max(c["depth"] for c in g["cells"]) + 0.5
    film = parts.printed(studio, "film print", film_art, rough=0.22, coat=0.4, back="#e4e6e4")  # noqa: F821
    window = parts.clear("film window", sheen=1.6, rough=0.05)
    lifted = parts.clear("lifted film", tint=(0.95, 0.97, 0.98), sheen=4.0, rough=0.06, wrinkle=0.35, wrinkle_mm=14, haze=0.2)
    pet = parts.clear("tray plastic", tint=(0.93, 0.95, 0.955), sheen=2.4, rough=0.08, wrinkle=0.15, wrinkle_mm=20, haze=0.16)
    flange = studio.material("tray flange", colour="#eef0ee", rough=0.3, Transmission_Weight=0.35, IOR=1.45)  # noqa: F821
    salt = parts.Salt(studio, g["share"])  # noqa: F821
    loose = item.get("loose")

    for i, cell in enumerate(g["cells"]):
        if item.get("only") is not None and i != item["only"]:
            continue
        z = top
        move = lambda x, y, h: (x, y, h)
        is_loose = bool(loose) and i == loose["index"]
        if is_loose:
            ring = cell["tray"]
            o = Vector((sum(p[0] for p in ring) / len(ring), sum(p[1] for p in ring) / len(ring)))
            z = cell["depth"] + 0.45
            turn = Matrix.Rotation(radians(loose["turn"]), 2)

            def move(x, y, h, o=o, turn=turn):
                p = turn @ (Vector((x, y)) - o) + o + Vector(loose["by"])
                return (p.x, p.y, h)
        d = cell["depth"]
        well, floor, tray = cell["well"], cell["floor"], cell["tray"]
        # the formed tray: flange with its turned edge, cup wall, floor
        flat, faces = parts.triangles(inset(tray, 1.5), [well])
        parts.thicken(parts.thing("flange", [move(x, y, z - 0.35) for x, y in flat], faces, [flange]), SHEET)
        parts.thicken(parts.walls("turned edge", [[move(x, y, z - h) for x, y in inset(tray, k)] for k, h in ((1.5, 0.35), (0.45, 1.25), (0.0, 2.85))],
                                  flange, True), SHEET)
        low = z - 0.35 - d
        lower = [Vector(f) for f in floor]

        def at(k, h):
            out = []
            for p in well:
                q = min(lower, key=lambda v: (v - Vector(p)).length)
                v = Vector(p).lerp(q, k)
                out.append(move(v.x, v.y, h))
            return out
        parts.walls("cup", [at(0, z - 0.35), at(0.12, z - 1.1), at(0.82, low + 2.2), at(1.0, low + 0.9), at(1.25, low + 0.2)], pet, True)
        ff, fl = parts.triangles(inset(floor, 0.8))
        parts.thing("cup floor", [move(x, y, low + 0.15) for x, y in ff], fl, [pet])
        salt.fill(inset(well, d * 0.035), low + 0.4, low + d * 0.86, move)
        # the film, printed outside the window
        step = 1.1 if is_loose else 0
        layers = [("film", *parts.triangles(cell["film"], [] if cell["red"] else [well], step), film)]
        if not cell["red"]:
            layers.append(("window", *parts.triangles(well, step=step), window))
        uv = parts.sheet_uv(film_art, fx, fy)
        for name, points, faces, mat in layers:
            places = []
            for x, y in points:
                px, py, lift = x, y, 0.0
                if is_loose:
                    q, n = Vector(cell["tip"]), Vector(cell["dirn"])
                    s = max(0.0, loose["s0"] - (Vector((x, y)) - q).dot(n))
                    a = min(s / ROLL, PHI)
                    go, lift = ROLL * sin(a), ROLL * (1 - cos(a))
                    rest = max(0.0, s - ROLL * PHI)
                    go, lift = go + rest * cos(PHI), lift + rest * sin(PHI)
                    px, py = x + n.x * (s - go), y + n.y * (s - go)
                places.append(move(px, py, z + 0.14 + lift))
            sheet = parts.thing(f"{name} {i}", places, faces, [mat], uvs=[uv(x, y) for x, y in points], smooth=True)
            if name == "window" and is_loose:        # the peeled part bends the light, so it shows; the rest stays clear
                q, n = Vector(cell["tip"]), Vector(cell["dirn"])
                sheet.data.materials.append(lifted)
                for poly in sheet.data.polygons:
                    middle = sum((Vector(points[i]) for i in poly.vertices), Vector((0, 0))) / len(poly.vertices)
                    poly.material_index = 1 if loose["s0"] - (middle - q).dot(n) > 2 else 0
            if name == "film" and not is_loose:     # a second skin would show the print on the back of the lifted film
                parts.thicken(sheet, 0.09, 1.0)
        if is_loose:
            c = Vector(move(o.x, o.y, 0))
            for p in (cell["tip"], well[0], well[len(well) // 2]):
                q = c + (Vector(move(*p, 0)) - c) * 1.14
                salt.spill((q.x, q.y), 8, 20, kinds=salt.pale[:2])          # a coloured speck alone on the table reads as a drop

    if item.get("only") is not None:
        return
    # the hang card lies on the table and rises to its hinge, where it is bonded to the tray strip
    face = parts.printed(studio, "card print", card_art, rough=0.55, coat=0.05, grain=0.3)  # noqa: F821
    board = studio.material("card board", colour="#f1efe9", rough=0.8, grain=0.3)  # noqa: F821
    x0, y0 = g["card"]["front"]
    flat, faces = parts.triangles(g["card"]["outline"], [g["card"]["hole"]], step=6)
    uv = parts.sheet_uv(card_art, x0, y0)
    a, b = (Vector((*p, 0)) for p in g["card"]["outline_hinge"])
    along = (b - a).normalized()
    out = Vector((-along.y, along.x, 0))
    if out.y < 0:
        out = -out
    far = max((Vector((*p, 0)) - a).dot(out) for p in g["card"]["outline"])
    fall = asin(min(1.0, (top - 0.8) / far))

    def droop(x, y, h):
        t = (Vector((x, y, 0)) - a).dot(out)
        if t <= 0:
            return (x, y, top + h)
        p = Vector((x, y, 0)) - out * t * (1 - cos(fall))
        return (p.x, p.y, top - t * sin(fall) + h)
    card = parts.thing("card", [droop(x, y, 0.45) for x, y in flat], faces, [face, board], uvs=[uv(x, y) for x, y in flat])
    m = card.modifiers.new("thick", "SOLIDIFY")
    m.thickness, m.offset = CARD_THICK * parts.MM, -1.0
    m.material_offset, m.material_offset_rim = 1, 1
