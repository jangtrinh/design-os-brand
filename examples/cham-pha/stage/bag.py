"""A filled film bag lying on its back, torn open: one printed front film with clear places in its print, one body of salt under it,
the red corner torn clean off and lying apart, and salt running out of the opening it left."""
import json
import sys
from math import cos, exp, pi, radians, sin
from pathlib import Path

import numpy as np
from mathutils import Vector, noise

sys.path.insert(0, str(Path(__file__).parent))
import parts  # noqa: E402

soft = lambda t: (lambda k: k * k * (3 - 2 * k))(min(1.0, max(0.0, t)))


class Film:
    """the shape of the front film: welded flat at its seals, full in the middle, its lip lifted where the corner was torn off"""

    def __init__(self, g, thick, gape, head):
        self.g, self.thick, self.gape = g, thick, gape
        self.n, self.a, self.b = Vector(g["n"]), Vector(g["ends"][0]), Vector(g["ends"][1])
        self.along, self.long = (self.b - self.a).normalized(), (self.b - self.a).length
        rest = [Vector(p) for p in g["rest"]]
        self.sealed = [(p, q) for p, q in zip(rest, rest[1:] + rest[:1]) if not (self.out(p) > -0.3 and self.out(q) > -0.3)]
        self.solve(head)

    def out(self, p):
        """how far a place lies outside the tear line; negative inside the bag"""
        return (Vector(p) - self.a).dot(self.n)

    def lens(self, p):
        """how far the two films stand apart along the tear line: 0 in the welds, 1 in the middle"""
        s = (Vector(p) - self.a).dot(self.along) - self.g["seal"]
        t = s / (self.long - 2 * self.g["seal"])
        return max(0.0, 1 - (2 * t - 1) ** 2) if 0 < t < 1 else 0.0

    def solve(self, head):
        """film pressed out by salt: a soap-film surface over a grid of 1 mm, pressed less above the windows, where the name stands"""
        g = self.g
        xs, ys = [p[0] for p in g["rest"]], [p[1] for p in g["rest"]]
        self.x0, self.y0 = min(xs) - 3, min(ys) - 3
        nx, ny = int(max(xs) - self.x0) + 5, int(max(ys) - self.y0) + 5
        brow = max(p[1] for ring in [*g["windows"], *g["red"]] for p in ring)
        free, push, lip = np.zeros((nx, ny), bool), np.zeros((nx, ny)), np.zeros((nx, ny))
        for i in range(nx):
            for j in range(ny):
                p = (self.x0 + i, self.y0 + j)
                if self.out(p) > 0:
                    lip[i, j] = self.lens(p)
                elif parts.inside(p, g["inner"]):
                    free[i, j], push[i, j] = True, head + (1 - head) * soft((brow + 6 - p[1]) / 26)
        full, open_ = np.zeros((nx, ny)), lip.copy()
        for _ in range(4000):
            for field, load in ((full, push), (open_, 0)):
                near = np.zeros_like(field)
                near[1:-1, 1:-1] = (field[2:, 1:-1] + field[:-2, 1:-1] + field[1:-1, 2:] + field[1:-1, :-2]) / 4
                field[free] = (near + load)[free]
        full = (full / full.max()) ** 0.62
        self.high = self.thick * full + self.gape * open_

    def base(self, x, y):
        i, j = x - self.x0, y - self.y0
        a, b = int(i), int(j)
        u, v, h = i - a, j - b, self.high
        return (h[a, b] * (1 - u) + h[a + 1, b] * u) * (1 - v) + (h[a, b + 1] * (1 - u) + h[a + 1, b + 1] * u) * v

    def edge(self, x, y):
        """distance to the nearest welded edge and the place along it"""
        p, best, run, at = Vector((x, y)), 1e9, 0.0, 0.0
        for u, v in self.sealed:
            way = v - u
            t = max(0.0, min(1.0, (p - u).dot(way) / max(1e-9, way.length_squared)))
            far = (p - u - way * t).length
            if far < best:
                best, at = far, run + t * way.length
            run += way.length
        return best, at

    def __call__(self, x, y):
        """height of the film, with the puckers that run in from a weld and the soft lumps of what lies under it"""
        high = self.base(x, y)
        far, at = self.edge(x, y)
        past = far - self.g["seal"]
        pucker = noise.noise(Vector((at / 4.6, past / 40, 2.2))) + 0.5 * noise.noise(Vector((at / 2.3, past / 30, 5.1)))
        pucker *= 1.5 * soft(past / 5) * exp(-max(0.0, past) / 14)
        lumps = noise.noise(Vector((x / 9, y / 9, 0.3))) * 0.8 * soft(past / 12)
        wave = 0.25 * noise.noise(Vector((at / 13, 0.5, 7.0))) + 0.25 if past < 0 else 0.25
        return 0.3 + wave + max(0.0, high + (pucker + lumps) * min(1.0, high / 3))

    def lip(self, x, y, curl=5.0):
        """place of the front film in space; at the opening it draws back a little, as film does when it lifts"""
        back = curl * self.lens((x, y)) * exp(min(0.0, self.out((x, y))) / 12)
        return x - self.n.x * back, y - self.n.y * back, self(x, y)

    def tear(self, t):
        """the torn line: never quite straight"""
        far = t * self.long
        jag = (0.75 * noise.noise(Vector((far / 6.5, 0.2, 1.1))) + 0.45 * noise.noise(Vector((far / 1.7, 4.0, 2.7)))) * min(1.0, 6 * t, 6 * (1 - t))
        return self.a + self.along * far + self.n * jag


def torn_ring(ring, film):
    """an outline with its straight tear replaced by the torn line"""
    out, count = [], int(film.long / 0.9)
    for p, q in zip(ring, ring[1:] + ring[:1]):
        out.append(tuple(p))
        if abs(film.out(p)) < 0.3 and abs(film.out(q)) < 0.3 and (Vector(q) - Vector(p)).length > film.long * 0.8:
            steps = [k / count for k in range(1, count)]
            forward = (Vector(q) - Vector(p)).dot(film.along) > 0
            out += [tuple(film.tear(t)) for t in (steps if forward else steps[::-1])]
    return out


def welded(made, seal):
    """ribs pressed into the welds, and ink thin enough that the sun comes through it to the salt right under the film"""
    nodes, links = made.node_tree.nodes, made.node_tree.links
    base, end = nodes["Principled BSDF"], nodes["Material Output"]
    edge, wave, gate, both, bump = (nodes.new(f"ShaderNode{k}") for k in ("Attribute", "Math", "Math", "Math", "Bump"))
    scale = nodes.new("ShaderNodeMath")
    edge.attribute_name = "edge"
    scale.operation, scale.inputs[1].default_value = "MULTIPLY", 2 * pi / 1.25
    wave.operation, gate.operation, gate.inputs[1].default_value, both.operation = "SINE", "LESS_THAN", seal - 0.7, "MULTIPLY"
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = 0.5, 0.12 * parts.MM
    links.new(edge.outputs["Fac"], scale.inputs[0])
    links.new(scale.outputs[0], wave.inputs[0])
    links.new(edge.outputs["Fac"], gate.inputs[0])
    links.new(wave.outputs[0], both.inputs[0])
    links.new(gate.outputs[0], both.inputs[1])
    links.new(both.outputs[0], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], base.inputs["Normal"])
    ray, part, clear, mix = (nodes.new(f"ShaderNode{k}") for k in ("LightPath", "Math", "BsdfTransparent", "MixShader"))
    part.operation, part.inputs[1].default_value = "MULTIPLY", 0.75
    links.new(ray.outputs["Is Shadow Ray"], part.inputs[0])
    links.new(part.outputs[0], mix.inputs[0])
    links.new(base.outputs[0], mix.inputs[1])
    links.new(clear.outputs[0], mix.inputs[2])
    links.new(mix.outputs[0], end.inputs["Surface"])
    return made


def make(item, plan):
    g = json.loads((Path(plan["brand"]) / item["geometry"]).read_text(encoding="utf-8"))
    art, name, seal = plan["art"][item["label"]], item["label"], g["seal"]
    film = Film(g, item["thick"], item["gape"], item.get("head", 0.35))
    rest, corner = torn_ring(g["rest"], film), torn_ring(g["corner"], film)
    cx, cy = (sum(p[k] for p in g["rest"]) / len(g["rest"]) for k in (0, 1))
    world = lambda x, y, z: (x - cx, y - cy, z)          # the studio then places the item by its "at" and "turn"
    uv = parts.sheet_uv(art, *g["front"])

    face = welded(parts.printed(studio, f"{name} film", art, rough=0.22, coat=0.6, back="#f1efea", grain=0), seal)  # noqa: F821
    plain = studio.material(f"{name} inside", colour="#f4f2ee", rough=0.4)  # noqa: F821
    pale = studio.material(f"{name} stretched film", colour="#fbf6f0", rough=0.6)  # noqa: F821
    window = parts.clear(f"{name} window", sheen=2.2, rough=0.12, wrinkle=0.25, wrinkle_mm=11)

    # one film: print and clear places are the same sheet, so the surface runs on without a step
    flat, faces = parts.triangles(rest, step=1.3, lines=g["windows"])
    middle = lambda f: [sum(flat[i][k] for i in f) / len(f) for k in (0, 1)]
    index = [int(any(parts.inside(middle(f), w) for w in g["windows"])) for f in faces]
    front = parts.thing("bag front", [world(*film.lip(x, y)) for x, y in flat], faces, [face, window], index=index, uvs=[uv(x, y) for x, y in flat], smooth=True)
    layer = front.data.attributes.new("edge", "FLOAT", "POINT")
    layer.data.foreach_set("value", [film.edge(x, y)[0] for x, y in flat])
    flat, faces = parts.triangles(rest)
    parts.thing("bag back", [world(x, y, 0.12) for x, y in flat], faces, [plain])

    def ribbon(place, side, mat, seed):
        """the pale stretched line along a tear"""
        count, points = 90, []
        for k in range(count + 1):
            p = film.tear(k / count)
            q = p + film.n * side * (0.55 + 0.5 * abs(noise.noise(Vector((k / 5, seed, 0.7)))))
            points += [place(p.x, p.y), place(q.x, q.y)]
        parts.thing("torn edge", points, [(2 * k, 2 * k + 1, 2 * k + 3, 2 * k + 2) for k in range(count)], [mat], smooth=True)
    raised = lambda p: (p[0], p[1], p[2] + 0.07)
    ribbon(lambda x, y: raised(world(*film.lip(x, y))), -1, pale, 1.0)
    ribbon(lambda x, y: raised(world(x, y, 0.12)), -1, pale, 2.0)

    # one body of salt right under the film; it runs on beneath the white print and shows wherever the film is clear
    salt = parts.Salt(studio, g["share"], seed=item.get("seed", 3))  # noqa: F821
    rng = salt.rng
    under = lambda x, y, deep: max(0.15, film(x, y) - deep)
    flat, faces = parts.triangles(g["inner"], step=1.6)
    parts.thing("salt bed", [world(x, y, under(x, y, 1.5)) for x, y in flat], faces, [salt.bed], smooth=True)
    for w in g["windows"]:
        xs, ys = [p[0] for p in w], [p[1] for p in w]
        for _ in range(int((max(xs) - min(xs) + 5) * (max(ys) - min(ys) + 5) * 1.7)):
            p = (rng.uniform(min(xs) - 2.5, max(xs) + 2.5), rng.uniform(min(ys) - 2.5, max(ys) + 2.5))
            if (parts.inside(p, w) or parts.edge_gap(p, w) < 1.6 and film(*p) > 3.5) and parts.inside(p, g["inner"]):
                full = min(1.0, film(*p) / 4)          # near a weld the film comes down on the salt: small grains only, lying flat
                clear = parts.inside(p, w) and (film(*p) > 4 or parts.edge_gap(p, w) > 1.8)          # elsewhere a red flake or a seed could come through the white print
                salt.grain(world(*p, under(*p, 0.75 + abs(rng.gauss(0, 0.45)))), tilt=0.22 * full, scale=rng.uniform(0.5, 0.85) * (0.45 + 0.55 * full),
                           kinds=None if clear else salt.pale[:2])

    if item.get("spill"):
        pour(film, salt, world, g, **item["spill"])
    off(film, corner, item["torn"], g, world, studio.material(f"{name} red film", image=art["file"], rough=0.26, coat=0.3), uv, ribbon, raised, pale)  # noqa: F821


def pour(film, salt, world, g, way, reach, high, wide, grains, plain=0.0):
    """salt that has run out between the two films: it comes from inside the opening, lies in a heap before it and thins out on the table.
    Where the heap is lower than `plain` there are no red flakes: one alone reads as a drop"""
    rng, a, lip = salt.rng, radians(way), 13
    heading = film.n * cos(a) + film.along * sin(a)
    across, start = Vector((-heading.y, heading.x)), film.a.lerp(film.b, 0.52) - heading * lip

    def heap(far, side, p):
        hill = high * exp(-(max(0.0, abs(far - lip - reach * 0.2) - 2) / (reach * 0.3)) ** 2 - (side / wide) ** 2)
        return min(hill, max(0.0, film(p.x, p.y) - 1.4)) if film.out(p) < 0 else hill          # under the upper film while still in the bag

    def held(p):
        """on the table, or in the bag between its welds"""
        return film.out(p) > 1.5 or film.lens(p) > 0.12 and parts.inside(p - film.n * max(0.0, film.out(p) + 1), g["inner"])
    spots, count = [], 44
    for i in range(count + 1):
        for k in range(count + 1):
            far, side = (lip + reach) * i / count, wide * 2.4 * (2 * k / count - 1)
            p = start + heading * far + across * side
            spots.append(world(p.x, p.y, heap(far, side, p) - 1.3 if held(p) else -2))          # its edge dives under the table and shows no rim
    n = count + 1
    faces = [(i * n + k, (i + 1) * n + k, (i + 1) * n + k + 1, i * n + k + 1) for i in range(count) for k in range(count)]
    parts.thing("salt heap", spots, [f for f in faces if any(spots[i][2] > 0 for i in f)], [salt.bed], smooth=True)
    loose = [(weight * (0.6 if n in (2, 3, 4) else 1), flat, meshes) for n, (weight, flat, meshes) in enumerate(salt.kinds)]   # flakes lie on top of a heap and look like more than they are
    left = grains
    while left:
        far = rng.uniform(0, lip + 6) if rng.random() < 0.3 else lip - 2 + rng.gammavariate(2.0, reach * 0.19)
        side = rng.gauss(0, 1) * wide * (0.72 + 0.35 * max(0.0, far - lip) / reach)
        p = start + heading * far + across * side
        if not held(p):
            continue
        hill = heap(far, side, p)
        away = (max(0.0, far - lip - 2) / (reach * 0.85)) ** 2 + (side / (wide * 1.7)) ** 2
        thin = rng.random() < soft((away - 0.15) / 0.7) or hill < plain
        salt.grain(world(p.x, p.y, 0.45 + max(0.0, hill - abs(rng.gauss(0, 0.4)))), tilt=0.15 + 0.2 * (hill > 1),
                   scale=rng.uniform(0.5, 0.9) * (0.75 if thin else 1), kinds=salt.pale if thin else loose)
        left -= 1


def off(film, ring, torn, g, world, red, uv, ribbon, raised, pale):
    """the torn corner on the table: two red films still welded at the edge, a little apart where they tore, curled from the pull"""
    out, along, turn = torn["out"], torn["along"], radians(torn["turn"])
    mid = film.a.lerp(film.b, 0.5)

    def place(x, y, top=True):
        p = Vector((x, y)) - mid
        q = Vector((p.x * cos(turn) - p.y * sin(turn), p.x * sin(turn) + p.y * cos(turn))) + mid + film.n * out + film.along * along
        far, side = p.dot(film.n), p.dot(film.along)
        curl = 0.2 + 0.0042 * side * side + 0.10 * max(0.0, far - 4)
        return world(q.x, q.y, curl + (0.3 + 2.4 * film.lens((x, y)) * exp(-max(0.0, far) / 7) if top else 0))
    flat, faces = parts.triangles(ring, step=1.8)
    for top in (False, True):
        sheet = parts.thing("torn corner", [place(x, y, top) for x, y in flat], faces, [red], uvs=[uv(x, y) for x, y in flat], smooth=True)
        parts.thicken(sheet, 0.12)
        ribbon(lambda x, y: raised(place(x, y, top)), 1, pale, 3.0 + top)
