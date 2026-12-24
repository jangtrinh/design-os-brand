"""The screen set: avatar, cover, and three posts, one for each move of the hand: lift the lid, tear the corner, dip. One unit is 10 pixels, y runs up.
Every colour is one of the record or a mix of them; only the fruit has its own.

    python source/screens.py [FOLDER]        writes screen/ in the brand folder, or the folder named

Every shape is the outline of a real piece: the glass and its lid from above, and the front of the pouch with its corner torn off.
"""
import math
import subprocess
import sys
from pathlib import Path
from random import Random

from shapely import affinity, minimum_bounding_circle, minimum_bounding_radius
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union
from shapely.prepared import prep

import chip
import glass
import lid
import tui
from design_os_brand import compose, svg as reader, typeface
from draw import flake
from sheet import BRAND, letters, ink_of, path_of

BOLD, TEXT = BRAND / "fonts/BricolageGrotesque-Bold.ttf", BRAND / "fonts/BricolageGrotesque-Regular.ttf"


def mix(**parts):
    """a colour made from colours of the record, by share"""
    rgb = [sum(int(ink_of(role)[k:k + 2], 16) * share for role, share in parts.items()) for k in (1, 3, 5)]
    return "#" + "".join(f"{round(v):02x}" for v in rgb)


GROUND, INK, RED, WHITE, CRACK = (ink_of(role) for role in ("cream", "stone", "chilli", "paper", "crack"))
SHADE, GLAZE, DEEP_GLAZE = mix(cream=0.86, stone=0.14), mix(cream=0.5, paper=0.5), mix(cream=0.72, crack=0.28)
CLEAR, GLINT = mix(crack=0.45, paper=0.55), mix(crack=0.12, paper=0.88)
SALT, DEEP, CRYSTAL, PALE, PIP = "#dc7f48", "#b9552a", "#eb9d68", "#f6cba6", "#edc873"          # salt stained by the chilli, as in the pictures: no white grain
PULP, FLESH, UNDER, SKIN, SEED = "#eadfae", "#f4f4df", "#cfdf9c", "#6f9a3a", "#b9975a"
WIDE, HIGH = 108.0, 135.0


class Picture:
    def __init__(self, wide, high, ground):
        self.wide, self.high, self.ground, self.out = wide, high, ground, []

    def draw(self, shape, ink, solid=1.0):
        seen = affinity.scale(shape.intersection(box(0, 0, self.wide, self.high)), 1, -1, origin=(0, 0))
        if not seen.is_empty:
            thin = f' fill-opacity="{solid:g}"' if solid < 1 else ""
            self.out.append(f'<path d="{path_of(affinity.translate(seen, 0, self.high))}" fill="{ink}" fill-rule="evenodd"{thin}/>')

    def salt(self, region, size, seed=3):
        """Pounded salt stained by its chilli: crystals from pale to deep orange, red skin, a few seeds."""
        self.draw(region, SALT)
        rng, inside, (x0, y0, x1, y1) = Random(seed), prep(region), region.bounds
        done, piles = {}, {DEEP: [], CRYSTAL: [], PALE: [], RED: [], PIP: []}
        for big, share, ink in ((0.72, 0.035, RED), (0.5, 0.07, RED), (0.46, 0.4, DEEP), (0.34, 0.03, PIP), (0.3, 0.12, RED), (0.3, 0.3, DEEP)):
            for _ in range(int((x1 - x0) * (y1 - y0) / size ** 2 * share * 8)):
                x, y = x0 + rng.random() * (x1 - x0), y0 + rng.random() * (y1 - y0)
                one, (i, j) = flake(rng, x, y, size * big), (int(x // size), int(y // size))
                if not inside.contains(one) or any(one.distance(q) < size * 0.09 for a in (-1, 0, 1) for b in (-1, 0, 1) for q in done.get((i + a, j + b), ())):
                    continue
                done.setdefault((i, j), []).append(one)
                piles[ink].append(one)
                if ink == DEEP:          # the lit face of a crystal
                    piles[PALE if rng.random() < 0.35 else CRYSTAL].append(affinity.translate(affinity.scale(one, 0.7, 0.7), -0.05 * size, 0.08 * size))
        for ink, grains in piles.items():
            if grains:
                self.out.append(f'<path d="{"".join(path_of(affinity.translate(affinity.scale(g, 1, -1, origin=(0, 0)), 0, self.high)) for g in grains)}" fill="{ink}"/>')

    def loose(self, region, heap, size):
        """single pale grains round the foot of a heap"""
        rng, inside, (x0, y0, x1, y1) = Random(8), prep(region.difference(heap)), region.bounds
        for _ in range(420):
            one = flake(rng, rng.uniform(x0, x1), rng.uniform(y0, y1), size * rng.uniform(0.2, 0.42))
            if inside.contains(one):
                self.draw(one, rng.choice((SALT, CRYSTAL, DEEP)))

    def say(self, words, x, y, size, font=BOLD, ink=INK):
        self.out.append(f'<path transform="translate({x:g} {y:g})" d="{typeface.outline(font, words, size).d}" fill="{ink}"/>')

    def save(self, file):
        file.write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.wide:g} {self.high:g}" width="{self.wide * 10:g}" height="{self.high * 10:g}">'
                        f'<path d="M0 0H{self.wide:g}V{self.high:g}H0Z" fill="{self.ground}"/>{"".join(self.out)}</svg>\n', encoding="utf-8")
        subprocess.run(["rsvg-convert", str(file), "-o", str(file.with_suffix(".png"))], check=True)


def placed(k, turn, at, own=(0, 0)):
    """millimetres of a piece to places on the page: its place `own` lands at `at`"""
    return lambda g: affinity.translate(affinity.rotate(affinity.scale(affinity.translate(g, -own[0], -own[1]), k, k, origin=(0, 0)), turn, origin=(0, 0)), *at)


def heap(reach, seed=1.0):
    """the ground of a loose heap of salt: round, with an uneven foot"""
    rng = Random(int(seed * 100))
    waves = [(n, 0.10 / n ** 0.8, rng.uniform(0, math.tau)) for n in range(2, 40)]
    spots = [(a, reach * (1 + sum(high * math.sin(n * a + at) for n, high, at in waves) * 0.55)) for a in (math.tau * k / 240 for k in range(240))]
    return Polygon([(r * math.cos(a), r * math.sin(a)) for a, r in spots]).buffer(0)


def dish(page, k, turn, at, salted=True):
    """the lid from above, standing as the dish: red rim, cream glaze, the round floor of its well, and a helping of salt"""
    put, lip = placed(k, turn, at), lid.ring(lid.LIP)
    page.draw(affinity.translate(put(lip), 5 * k, -7 * k), SHADE)
    page.draw(put(lip), RED)
    page.draw(put(lid.ring([r - lid.WALL for r in lid.LIP])), GLAZE)
    page.draw(put(Point(0, 0).buffer(lid.ROUND * 0.86, quad_segs=48)), DEEP_GLAZE, 0.55)
    if salted:
        page.salt(put(heap(25)), 2.3 * k, seed=31)
        page.loose(put(heap(29)), put(heap(25)), 2.3 * k)


def cup(page, k, turn, at):
    """the glass from above, full of salt"""
    put = placed(k, turn, at, (glass.CENTRE.x, glass.CENTRE.y))
    rim = glass.outside(glass.H)
    page.draw(affinity.translate(put(rim), 5 * k, -7 * k), SHADE)
    page.draw(put(rim), CLEAR)
    page.draw(put(rim.buffer(-1.6)), GLINT)
    page.draw(put(glass.MOUTH.buffer(1.0)), CLEAR)
    page.salt(put(glass.MOUTH), 2.3 * k, seed=20)


def pouch(page, k, turn, at, shade):
    """the front of the pouch with its red corner torn off and lying apart"""
    s, bag = tui.shapes("pouch"), tui.BAGS["pouch"]
    put, (nx, ny) = placed(k, turn, at), s["n"]
    page.draw(affinity.translate(put(s["rest"]), 4 * k, -6 * k), shade)
    page.draw(put(s["rest"]), WHITE)
    mouth = LineString(s["ends"]).buffer(3.4).intersection(s["inner"]).intersection(s["rest"])
    page.salt(put(chip.rounded(max(getattr(mouth, "geoms", [mouth]), key=lambda g: g.area), 0.8)), 2.3 * k, seed=9)
    page.draw(put(s["lines"].intersection(s["rest"])), CRACK)
    for n, window in enumerate(s["windows"]):
        page.salt(put(window), 2.3 * k, seed=12 + n)
    for piece in s["red"].values():
        page.draw(put(piece), RED)
        q = piece.centroid
        page.draw(put(typed("24%", 9.4, q.x, q.y - 3.2)), WHITE)
    wide, mx, my = bag["mark"]
    drawn = reader.read(BRAND / "mark/master.svg")
    (x0, y0, w, h), m = drawn.view_box, wide / drawn.view_box[2]
    for one in drawn.shapes:
        page.draw(put(affinity.affine_transform(one.area, [m, 0, 0, -m, mx - (x0 + w / 2) * m, my + (y0 + h / 2) * m])), one.fill)
    off = affinity.translate(affinity.rotate(s["corner"], -13, origin=s["corner"].centroid), nx * 13 + ny * 3, ny * 13 - nx * 3)
    page.draw(affinity.translate(put(off), 3 * k, -4.5 * k), shade)
    page.draw(put(off), RED)
    page.draw(put(off.difference(affinity.translate(off, nx * 2.2, ny * 2.2)).buffer(-0.1)), WHITE)          # the pale line of a tear


def typed(text, size, x, y):
    g = letters(text, size)
    return affinity.translate(affinity.scale(g, 1, -1, origin=(0, 0)), x - (g.bounds[0] + g.bounds[2]) / 2, y)


def fruit(page, k, turn, tip, dipped=17, long=62, half=27):
    """A slice of guava with its thin end at `tip`: skin, pale flesh, the soft middle with its seeds, and the end that holds the salt."""
    put = lambda shape: affinity.translate(affinity.rotate(affinity.scale(shape, k, k, origin=(0, 0)), turn, origin=(0, 0)), *tip)

    def wedge(far, near=0.0):
        arc = [(r * math.cos(math.radians(a)), r * math.sin(math.radians(a))) for r, turns in ((far, range(-half, half + 1, 3)), (near, range(half, -half - 1, -3))) for a in turns]
        return Polygon(arc).buffer(0)
    whole = chip.rounded(wedge(long, 3), 1.6)
    page.draw(affinity.translate(put(whole), 4 * k, -5.6 * k), INK, 0.16)
    page.draw(put(whole), SKIN)
    for far, ink in ((long - 2.2, UNDER), (long - 4, FLESH)):
        page.draw(put(whole.intersection(wedge(far))), ink)
    page.draw(put(whole.intersection(chip.rounded(wedge(long * 0.60, long * 0.24), 3))), PULP)
    rng, laid = Random(4), []
    while len(laid) < 44:
        r, a = long * rng.uniform(0.28, 0.565), math.radians(half * rng.uniform(-0.88, 0.88))
        p = Point(r * math.cos(a), r * math.sin(a))
        if all(p.distance(q) > 1.9 for q in laid):
            laid.append(p)
            size = rng.uniform(0.5, 0.95)
            page.draw(put(affinity.rotate(affinity.scale(p.buffer(size), 1.35, 0.9), rng.uniform(0, 180))), SEED)
    page.salt(put(chip.rounded(wedge(dipped, 3.4).intersection(whole.buffer(-0.7)), 0.4)), 2.3 * k, seed=5)


def avatar(reach=37.0):
    """The name on two lines, as large as a round crop allows."""
    page, drawn = Picture(80, 80, GROUND), reader.read(BRAND / "mark/two-lines.svg").shapes
    whole = unary_union([s.area for s in drawn])
    middle, k = minimum_bounding_circle(whole).centroid, reach / minimum_bounding_radius(whole)
    page.out += [f'<path transform="translate({40 - k * middle.x:.3f} {40 - k * middle.y:.3f}) scale({k:.5f})" d="{compose.path_of(s.area)}" fill="{s.fill}"/>' for s in drawn]
    return page


def cover():
    page, drawn = Picture(164, 62.4, GROUND), reader.read(BRAND / "mark/master.svg")
    cup(page, 0.86, -8, (110, 60))
    dish(page, 1.02, 14, (142, 16))
    k = 62 / drawn.view_box[2]
    page.out += [f'<path transform="translate({9 - drawn.view_box[0] * k:.3f} {17 - drawn.view_box[1] * k:.3f}) scale({k:.5f})" d="{compose.path_of(s.area)}" fill="{s.fill}"/>'
                 for s in drawn.shapes]
    return page


def posts():
    one, two, three = Picture(WIDE, HIGH, GROUND), Picture(WIDE, HIGH, CRACK), Picture(WIDE, HIGH, GROUND)
    cup(one, 0.74, -8, (30, 34))
    dish(one, 0.74, 14, (76, 60), salted=False)
    pouch(two, 0.60, -6, (47, 42), mix(crack=0.84, stone=0.16))
    dish(three, 1.0, 14, (48, 32))
    fruit(three, 0.92, 58, (47, 27))
    for page, big, small, ink in ((one, "Nhấc", "nắp ra làm đĩa", INK), (two, "Xé", "góc đỏ", INK), (three, "Chấm", "một miếng", INK)):
        page.say(big, 9, 31, 27, BOLD, ink)
        page.say(small, 9.6, 42, 6.4, TEXT, ink)
    return one, two, three


def main(folder):
    folder.mkdir(exist_ok=True)
    for name, page in {"avatar": avatar(), "cover": cover(), **{f"post-{n}": p for n, p in enumerate(posts(), 1)}}.items():
        page.save(folder / f"{name}.svg")
        print("wrote", name)


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else BRAND / "screen")
