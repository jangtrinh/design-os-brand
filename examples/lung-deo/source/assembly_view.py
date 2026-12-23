"""Line drawings of the real parts: folded from the dieline, seen with the camera of the poses, far parts first."""
from dataclasses import dataclass, replace

from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union

from design_os_brand import fold, poses
from assembly_page import CUT, FOLD, PINE, PRINT, WHITE


@dataclass
class Part:
    piece: str                                   # the blank or disc it belongs to
    spot: fold.Placed
    creases: object
    look: tuple = None                           # (fill, line) for what is not board, such as the tea
    tones: tuple = (PRINT, WHITE)                # the fill of its two faces

    @property
    def key(self):
        return f"{self.piece}:{self.spot.name}"


def folded(box, pack, piece=None, only=None, hide=()):
    """The panels of one entry of a poses file, as parts to draw."""
    piece = piece or pack.get("id", pack["surface"])
    return [Part(piece, spot, box.creases) for name, spot in fold.fold(box, pack).items()
            if (only is None or name in only) and name not in hide]


def moved(parts, by=(0, 0, 0), turn=None):
    """The same parts somewhere else. `turn` maps a direction, to lay a box on its back."""
    turn = turn or (lambda v: v)
    return [replace(p, spot=replace(p.spot, zero=tuple(a + b for a, b in zip(turn(p.spot.zero), by)),
                                    across=turn(p.spot.across), down=turn(p.spot.down))) for p in parts]


def on_back(v):
    """Lay the box down with its front to the ceiling and its top towards the maker's far side."""
    return (v[0], v[2], -v[1])


def overlap(flap, wall):
    """The place where a flap and its wall cover each other, on the sheet of the flap and on the sheet of the wall."""
    shadow = Polygon([wall.flat(flap.at(*q))[:2] for q in flap.area.exterior.coords]).buffer(0)
    on_wall = shadow.intersection(wall.area)
    back = Polygon([flap.flat(wall.at(*q))[:2] for q in wall.area.exterior.coords]).buffer(0)
    return back.intersection(flap.area), on_wall


def is_disc(area):
    """A round glue place is told by its diameter."""
    x0, y0, x1, y1 = area.bounds
    return abs(area.area / ((x1 - x0) * (y1 - y0)) - 0.785) < 0.02


def size_of(area):
    """Width and length in mm of a glue place, the short side first."""
    x0, y0, x1, y1 = area.bounds
    return tuple(sorted((round(x1 - x0, 1), round(y1 - y0, 1))))


def _segments(part):
    for ring in [part.spot.area.exterior, *part.spot.area.interiors]:
        points = list(ring.coords)
        for a, b in zip(points, points[1:]):
            middle = Point((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
            yield a, b, part.creases.distance(middle) < 0.06


def _chains(segments):
    """Segments that follow each other, as long lines, so that a fold line keeps its dashes."""
    out = []
    for a, b, crease in segments:
        if out and out[-1][1] == crease and out[-1][0][-1] == a:
            out[-1][0].append(b)
        else:
            out.append(([a, b], crease))
    return out


def view(page, room, parts, turn, tilt, glue=(), arrows=(), layers=None, scale=None):
    """Draw parts into a room of the page (x0, y0, x1, y1).

    glue: {part key: area on that part's sheet}. arrows: lines of points in space. Returns what was drawn:
    {"pieces": set, "keys": set, "seen": {key: share of its glue that is not covered}, "k": scale}.
    """
    camera = poses.Camera(turn, tilt)
    faces, table = [], {}
    for part in parts:
        spot = part.spot
        place = lambda p, s=spot: camera.seen(s.at(*p))
        outline = Polygon([place(q) for q in spot.area.exterior.coords], [[place(q) for q in r.coords] for r in spot.area.interiors])
        front = sum(a * b for a, b in zip(spot.printed, camera.near)) > 0
        faces.append(poses.Face(part.key, "", outline, spot.printed, spot.zero, (layers or {}).get(part.key, 0), front))
        table[part.key] = (part, outline, front)
    ordered = [f.title for f in poses._order(camera, faces, set())]
    seen3 = [camera.seen(p) for line in arrows for p in line]
    xs = [x for _, o, _ in table.values() for x in o.bounds[::2]] + [p[0] for p in seen3]
    ys = [y for _, o, _ in table.values() for y in o.bounds[1::2]] + [p[1] for p in seen3]
    x0, y0, x1, y1 = room
    k = scale or min((x1 - x0) / (max(xs) - min(xs)), (y1 - y0) / (max(ys) - min(ys)))
    dx = (x0 + x1) / 2 - k * (max(xs) + min(xs)) / 2
    dy = (y0 + y1) / 2 - k * (max(ys) + min(ys)) / 2
    at = lambda p: (dx + k * p[0], dy + k * p[1])
    onpage, seen = {}, {}
    for key in ordered:
        part, outline, front = table[key]
        spot = part.spot
        rings = [[at(q) for q in r.coords] for r in [outline.exterior, *outline.interiors]]
        d = "".join("M" + "L".join(f"{x:.2f} {y:.2f}" for x, y in r) + "Z" for r in rings)
        page.raw(f'<path d="{d}" fill="{part.look[0] if part.look else part.tones[0 if front else 1]}" fill-rule="evenodd"/>')
        shape = Polygon(rings[0], rings[1:]).buffer(0)
        onpage[key] = shape
        page.occupy(shape)
        for line, crease in _chains(list(_segments(part))):
            ink = part.look[1] if part.look else FOLD if crease else CUT
            page.line([at(camera.seen(spot.at(*q))) for q in line], 0.3, ink, "1.6 1" if crease and not part.look else "")
        if key in dict(glue):
            area = dict(glue)[key]
            for piece in getattr(area, "geoms", [area]):
                wet = Polygon([at(camera.seen(spot.at(*q))) for q in piece.exterior.coords]).buffer(0)
                page.hatch(wet, 1.4)
                page.line(list(wet.exterior.coords) if wet.geom_type == "Polygon" else list(wet.convex_hull.exterior.coords), 0.55, PINE)
                seen[key] = (wet, len(ordered) and ordered.index(key))
    for key, (wet, n) in list(seen.items()):
        over = unary_union([onpage[later] for later in ordered[n + 1:]])
        seen[key] = 1 - wet.intersection(over).area / wet.area if wet.area > 1e-6 else 0
    for line in arrows:
        page.arrow([at(camera.seen(p)) for p in line])
    return {"pieces": {table[key][0].piece for key in ordered}, "keys": set(ordered), "seen": seen, "k": k, "at": lambda p: at(camera.seen(p))}
