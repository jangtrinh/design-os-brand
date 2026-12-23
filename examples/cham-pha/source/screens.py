"""The screen set: avatar, cover, and three posts, one for each move of the hand: break, peel, dip. One unit is 10 pixels, y runs up.

    python source/screens.py [FOLDER]        writes screen/ in the brand folder, or the folder named

Every shape is the outline of a real piece: the eight pieces of the slab, and one of them through all three posts: broken off, peeled, dipped into.
"""
import math
import subprocess
import sys
from pathlib import Path
from random import Random

from shapely import affinity, minimum_bounding_circle, minimum_bounding_radius
from shapely.geometry import Point, Polygon, box
from shapely.ops import unary_union
from shapely.prepared import prep

import slab
from design_os_brand import compose, svg as reader, typeface
from draw import flake
from sheet import BRAND, INK, RED, WHITE, path_of

BOLD, TEXT = BRAND / "fonts/BricolageGrotesque-Bold.ttf", BRAND / "fonts/BricolageGrotesque-Regular.ttf"
GROUND, SHADE, RED_SHADE = "#f4ece2", "#dfd2c2", "#b62618"
SALT, CRYSTAL, SEED = "#fdf8f2", "#cfc2b8", "#dfa93a"
HEART, FLESH, UNDER, SKIN = "#f7efcf", "#f2f3dc", "#d9e4a8", "#8fb24a"
WIDE, HIGH = 108.0, 135.0
PIECE = 1                    # the piece that the three posts follow


class Picture:
    def __init__(self, wide, high, ground):
        self.wide, self.high, self.ground, self.out = wide, high, ground, []

    def draw(self, shape, ink, solid=1.0):
        seen = affinity.scale(shape.intersection(box(0, 0, self.wide, self.high)), 1, -1, origin=(0, 0))
        if not seen.is_empty:
            thin = f' fill-opacity="{solid:g}"' if solid < 1 else ""
            self.out.append(f'<path d="{path_of(affinity.translate(seen, 0, self.high))}" fill="{ink}" fill-rule="evenodd"{thin}/>')

    def salt(self, region, size, seed=3):
        """Dry pounded salt: grey-edged crystals, separate red flakes, a few seeds."""
        self.draw(region, SALT)
        rng, inside, (x0, y0, x1, y1) = Random(seed), prep(region), region.bounds
        done, piles = {}, {CRYSTAL: [], WHITE: [], RED: [], SEED: []}
        for big, share, ink in ((0.72, 0.035, RED), (0.5, 0.07, RED), (0.46, 0.4, CRYSTAL), (0.34, 0.03, SEED), (0.3, 0.12, RED), (0.3, 0.3, CRYSTAL)):
            for _ in range(int((x1 - x0) * (y1 - y0) / size ** 2 * share * 8)):
                x, y = x0 + rng.random() * (x1 - x0), y0 + rng.random() * (y1 - y0)
                one, (i, j) = flake(rng, x, y, size * big), (int(x // size), int(y // size))
                if not inside.contains(one) or any(one.distance(q) < size * 0.09 for a in (-1, 0, 1) for b in (-1, 0, 1) for q in done.get((i + a, j + b), ())):
                    continue
                done.setdefault((i, j), []).append(one)
                piles[ink].append(one)
                if ink == CRYSTAL:
                    piles[WHITE].append(affinity.translate(affinity.scale(one, 0.7, 0.7), -0.05 * size, 0.08 * size))
        for ink, grains in piles.items():
            if grains:
                self.out.append(f'<path d="{"".join(path_of(affinity.translate(affinity.scale(g, 1, -1, origin=(0, 0)), 0, self.high)) for g in grains)}" fill="{ink}"/>')

    def say(self, words, x, y, size, font=BOLD, ink=INK):
        self.out.append(f'<path transform="translate({x:g} {y:g})" d="{typeface.outline(font, words, size).d}" fill="{ink}"/>')

    def save(self, file):
        file.write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.wide:g} {self.high:g}" width="{self.wide * 10:g}" height="{self.high * 10:g}">'
                        f'<path d="M0 0H{self.wide:g}V{self.high:g}H0Z" fill="{self.ground}"/>{"".join(self.out)}</svg>\n', encoding="utf-8")
        subprocess.run(["rsvg-convert", str(file), "-o", str(file.with_suffix(".png"))], check=True)


def pieces(page, k, turn, at, apart, reds=(0, 6), pulled=None, shade=SHADE):
    """The slab broken along its lines. Each piece moves out from the middle by `apart`; one may be pulled further, and turned: {number: (x, y, turn)}."""
    middle = unary_union(slab.CELLS).centroid
    for i, cell in enumerate(slab.CELLS):
        more = (pulled or {}).get(i, (0, 0, 0))
        push = ((cell.centroid.x - middle.x) * apart + more[0], (cell.centroid.y - middle.y) * apart + more[1])

        def put(shape):
            shape = affinity.translate(affinity.rotate(shape, more[2], origin=cell.centroid), push[0] - middle.x, push[1] - middle.y)
            return affinity.translate(affinity.rotate(affinity.scale(shape, k, k, origin=(0, 0)), turn, origin=(0, 0)), *at)
        whole = put(slab.blunt(cell))
        page.draw(affinity.translate(whole, 5 * k, -7 * k), shade)
        page.draw(whole, WHITE)
        if i in reds:
            page.draw(put(slab.blunt(cell).buffer(-slab.BARE)), RED)
        else:
            page.salt(put(slab.FIT[i]["well"]), 4.4 * k, seed=20 + i)


def placed(i, k, turn, at):
    """where a shape of piece `i` lands when the piece lies with its middle at `at`"""
    c = slab.CELLS[i].centroid
    return lambda shape: affinity.translate(affinity.rotate(affinity.scale(affinity.translate(shape, -c.x, -c.y), k, k, origin=(0, 0)), turn, origin=(0, 0)), *at)


def peeled(page, i, k, turn, at, share):
    """One piece with its film folded back from the tab. The film left on it dulls the salt; the bare part does not."""
    cell, f = slab.CELLS[i], slab.FIT[i]
    (nx, ny) = f["dirn"]
    along = [(x - f["tip"][0]) * nx + (y - f["tip"][1]) * ny for x, y in cell.exterior.coords]
    s = max(along) * share
    p = (f["tip"][0] + nx * s, f["tip"][1] + ny * s)
    bare = Polygon([(p[0] - ny * 400, p[1] + nx * 400), (p[0] + ny * 400, p[1] - nx * 400),
                    (p[0] + ny * 400 - nx * 400, p[1] - nx * 400 - ny * 400), (p[0] - ny * 400 - nx * 400, p[1] + nx * 400 - ny * 400)])
    film, tray = slab.blunt(cell), slab.tray_outline(i)
    d = 2 * (p[0] * nx + p[1] * ny)
    flap = affinity.affine_transform(film.intersection(bare), [1 - 2 * nx * nx, -2 * nx * ny, -2 * nx * ny, 1 - 2 * ny * ny, d * nx, d * ny])

    put = placed(i, k, turn, at)
    whole = put(unary_union([tray, film.difference(bare)]))
    page.draw(affinity.translate(whole, 5 * k, -7 * k), RED_SHADE)
    page.draw(whole, WHITE)
    page.salt(put(f["well"]), 4.4 * k, seed=31)
    page.draw(put(f["well"].difference(bare)), WHITE, 0.45)
    page.draw(affinity.translate(put(flap), 1.6 * k, -3 * k).intersection(whole), INK, 0.16)
    page.draw(put(flap), "#f6f2ec", 0.92)


def bare(page, i, k, turn, at):
    """The same piece with its film gone: the white tray and its salt."""
    put = placed(i, k, turn, at)
    whole = put(slab.tray_outline(i))
    page.draw(affinity.translate(whole, 5 * k, -7 * k), SHADE)
    page.draw(whole, WHITE)
    page.salt(put(slab.FIT[i]["well"]), 4.4 * k, seed=31)


def fruit(page, k, turn, tip, dipped=17, long=62, half=27):
    """A slice of guava with its thin end at `tip`: skin, pale flesh, the soft middle with its seeds, and the end that holds the salt."""
    put = lambda shape: affinity.translate(affinity.rotate(affinity.scale(shape, k, k, origin=(0, 0)), turn, origin=(0, 0)), *tip)

    def wedge(far, near=0.0):
        arc = [(r * math.cos(math.radians(a)), r * math.sin(math.radians(a))) for r, turns in ((far, range(-half, half + 1, 3)), (near, range(half, -half - 1, -3))) for a in turns]
        return Polygon(arc).buffer(0)
    whole = slab.rounded(wedge(long, 3), 1.6)
    page.draw(affinity.translate(put(whole), 4 * k, -5.6 * k), INK, 0.16)
    page.draw(put(whole), SKIN)
    for far, ink in ((long - 2.6, UNDER), (long - 5, FLESH), (long * 0.6, HEART)):
        page.draw(put(whole.intersection(wedge(far))), ink)
    rng = Random(4)
    for far, share in ((23, 0.1), (24, -0.62), (28, 0.6), (31.5, -0.2), (33, -0.72), (34, 0.24)):
        a = math.radians(half * share)
        page.draw(put(affinity.translate(affinity.rotate(affinity.scale(Point(0, 0).buffer(1), 1.7, 1.15), math.degrees(a) + rng.uniform(-25, 25)), far * math.cos(a), far * math.sin(a))), "#d9b867")
    page.salt(put(slab.rounded(wedge(dipped, 3.4).intersection(whole.buffer(-0.7)), 0.4)), 2.7 * k, seed=5)


def avatar(reach=37.0):
    """The name on two lines, all from the outlines of the mark, as large as a round crop allows."""
    page, drawn = Picture(80, 80, GROUND), reader.read(BRAND / "mark/master.svg").shapes
    space = (drawn[3].area.bounds[2] + drawn[4].area.bounds[0]) / 2          # the gap between the two words
    lines = [[s for s in drawn if (s.area.centroid.x > space) == low] for low in (False, True)]
    left = [min(s.area.bounds[0] for s in line) for line in lines]
    down = 1.32 * (drawn[1].area.bounds[3] - drawn[1].area.bounds[1])          # line to line, against the height of the h
    moved = [(affinity.translate(s.area, -left[n], n * down), s.fill) for n, line in enumerate(lines) for s in line]
    whole = unary_union([shape for shape, _ in moved])
    middle, k = minimum_bounding_circle(whole).centroid, reach / minimum_bounding_radius(whole)
    for shape, fill in moved:
        page.out.append(f'<path transform="translate({40 - k * middle.x:.3f} {40 - k * middle.y:.3f}) scale({k:.5f})" d="{compose.path_of(shape)}" fill="{fill}"/>')
    return page


def cover():
    page, drawn = Picture(164, 62.4, GROUND), reader.read(BRAND / "mark/master.svg")
    pieces(page, 0.6, -8, (143, 26), 0.1)
    k = 62 / drawn.view_box[2]
    page.out += [f'<path transform="translate({9 - drawn.view_box[0] * k:.3f} {17 - drawn.view_box[1] * k:.3f}) scale({k:.5f})" d="{compose.path_of(s.area)}" fill="{s.fill}"/>'
                 for s in drawn.shapes]
    return page


def posts():
    one, two, three = Picture(WIDE, HIGH, GROUND), Picture(WIDE, HIGH, RED), Picture(WIDE, HIGH, GROUND)
    pieces(one, 0.55, -8, (38, 38), 0.03, pulled={PIECE: (34, 6, -20)})
    peeled(two, PIECE, 1.04, 58, (50, 42), 0.5)
    bare(three, PIECE, 1.04, 58, (50, 42))
    fruit(three, 0.86, 62, (50, 36))
    for page, big, small, ink in ((one, "Bẻ", "một mảnh 15 g", INK), (two, "Bóc", "miếng màng", WHITE), (three, "Chấm", "một miếng", INK)):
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
