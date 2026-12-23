"""What the sheets share: two pages for a box, numbered steps with their glue, headed blocks of text and the first dummy."""
from assembly_page import Page, INK, PINE, LEAF, number
from assembly_view import is_disc, overlap, size_of, view

WIDE, HIGH = 400, 312
LINE = 9.6                                        # from one line of text to the next
HEAD_LINE = 10.4                                  # the heavier heads need a little more


class Sheet:
    def __init__(self, name, size_words, final):
        """`final` maps part keys to the panels of the finished box: glue sizes are measured on them."""
        self.name, self.final = name, final
        self.pages = [Page(WIDE, HIGH), Page(WIDE, HIGH)]
        self.page = self.pages[0]
        self.steps, self.plays, self.given = {}, [], {}   # given: glue places that are no flap
        self.vocab, self.named = (), set()                 # the part names a step may use, and those on the flat blank
        for k, page in enumerate(self.pages):
            since = len(page.notes)
            page.say(8, 17, f"Ráp hộp {name}", cap=8, font="display", colour=PINE)
            page.block(since)
            since = len(page.notes)
            page.say(WIDE - 8, 16, f"{size_words} · tờ {k + 1}/2", "end")
            page.block(since)

    def turn(self, page):
        self.page = self.pages[page]

    def wrap(self, words, wide, font="text"):
        lines = [""]
        for w in words.split():
            trial = f"{lines[-1]} {w}".strip()
            if self.page.measure(trial, font=font).width > wide and lines[-1]:
                lines.append(w)
            else:
                lines[-1] = trial
        return lines

    def text(self, x, y, words, wide, step=LINE, colour=INK):
        """A block of running text from the baseline y down. Returns the baseline after it."""
        since = len(self.page.notes)
        for line in [row for part in ([words] if isinstance(words, str) else words) for row in self.wrap(part, wide)]:
            self.page.say(x, y, line, colour=colour)
            y += step
        self.page.block(since)
        return y

    def head(self, x, y, words):
        since = len(self.page.notes)
        self.page.say(x, y, words, cap=5.5, font="display", colour=PINE)
        self.page.block(since, heading=True)

    def glue_area(self, joint):
        """Where the flap of a joint takes glue, on its own sheet, and the size of that place."""
        if joint in self.given:
            return self.given[joint], size_of(self.given[joint])
        area, _ = overlap(self.final[joint[0]], self.final[joint[1]])
        return area, size_of(area)

    def glue_words(self, joints):
        """The glue places of a step by shape, to the whole millimetre: [(how many, round or not, short, long)], the largest first."""
        found = {}
        for joint in joints:
            area, size = self.glue_area(joint)
            key = (is_disc(area), *(int(v + 0.5) for v in size))
            found[key] = found.get(key, 0) + 1
        return [(count, *key) for key, count in sorted(found.items(), key=lambda row: -row[0][1] * row[0][2])]

    def glue_text(self, shapes):
        """One line of the sheet. Flaps of one width are listed by their lengths."""
        discs = [f"{f'{n} chỗ ' if n > 1 else ''}Ø {a}" for n, disc, a, b in shapes if disc]
        flat = [(n, a, b) for n, disc, a, b in shapes if not disc]
        widths = {a for _, a, _ in flat}
        if len(flat) > 2 and len(widths) == 1 and not discs and len({n for n, _, _ in flat}) == 1:
            count, lengths = flat[0][0], " / ".join(str(b) for _, _, b in flat)
            each = f"; mỗi cỡ {count} chỗ" if count > 1 else ""
            return f"Keo rộng {widths.pop()} mm, dài {lengths} mm{each}"
        return f"Keo {' + '.join(discs + [f'{f'{n} chỗ ' if n > 1 else ''}{a} × {b}' for n, a, b in flat])} mm"

    def step(self, n, words, room, joints=(), note=None, glue_line=None):
        """Write the head and the foot of a step in its cell (x0, y0, x1, y1). Returns the room left for its drawing."""
        x0, y0, x1, y1 = room
        page = self.page
        since = len(page.notes)
        page.say(x0, y0 + 9, str(n), cap=8, font="display", colour=LEAF)
        lines = self.wrap(words, x1 - x0 - 11, "display")
        for k, line in enumerate(lines):
            page.say(x0 + 10, y0 + 8 + k * HEAD_LINE, line, font="display", colour=PINE)
        page.block(since, heading=True)
        top = y0 + 8 + len(lines) * HEAD_LINE - 3
        said = self.glue_words(joints) if joints else []
        rows = [row for part in ([self.glue_text(said)] if said else []) + ([note] if note else []) for row in self.wrap(part, x1 - x0 - 2)]
        since = len(page.notes)
        for k, line in enumerate(reversed(rows)):
            page.say(x0 + 1, y1 - 2 - k * LINE, line)
        page.block(since)
        self.steps[n] = {"words": words, "note": note or "", "joints": [tuple(j) for j in joints], "said": said, "page": self.pages.index(page),
                         "cell": room, "pieces": set(), "keys": set(), "seen": {}}
        return x0 + 2, top + 1, x1 - 2, y1 - 2 - len(rows) * LINE - 2

    def draw(self, n, room, parts, turn, tilt, arrows=(), hatch=None, **more):
        """A line drawing of step n. The glue of its joints is hatched on the flaps, unless `hatch` gives other places."""
        areas = hatch if hatch is not None else {j[0]: self.glue_area(j)[0] for j in self.steps[n]["joints"]}
        got = view(self.page, room, parts, turn, tilt, glue=areas, arrows=arrows, **more)
        self.record(n, got["pieces"], got["keys"], got["seen"])
        return got

    def record(self, n, pieces, keys, seen):
        row = self.steps[n]
        row["pieces"] |= set(pieces)
        row["keys"] |= set(keys)
        row["seen"] |= seen

    def play(self, claim, value, digits=1):
        """A play number as the sheet writes it. It is kept, so that the check can measure it again."""
        said = number(value, digits)
        self.plays.append((claim, said, digits))
        return said

    def key(self, x, y, rows):
        """Two swatches that tell the faces apart."""
        for colour, words in rows:
            self.page.rect(x, y - 5, x + 9, y + 1, colour, PINE, 0.3)
            since = len(self.page.notes)
            x += 12 + self.page.say(x + 12, y, words) + 9
            self.page.block(since)

    def tests(self, x, y, wide, rows):
        """Each row: what to do and what passes. A line follows for the result."""
        page = self.page
        self.head(x, y, "Mẫu trắng đầu tiên, bìa thật")
        y += 11
        for words in rows:
            page.line([(x, y - 2.5), (x + 3, y - 2.5)], 0.5, LEAF)
            since = len(page.notes)
            page.say(x + wide - 31, y, "đạt?")
            page.line([(x + wide - 14, y + 1), (x + wide, y + 1)], 0.3, INK)
            for line in self.wrap(words, wide - 40):
                page.say(x + 6, y, line)
                y += LINE
            page.block(since)
            y += 1
        self.test_count = len(rows)

    def series(self, x, y, wide, words):
        self.head(x, y, "Chạy số lượng (chưa thử)")
        return self.text(x, y + 11, words, wide)
