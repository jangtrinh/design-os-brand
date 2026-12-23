"""What a finished sheet must satisfy, and one planted fault for each, so that every check is seen to stop."""
import copy
import re
from collections import Counter

from shapely import affinity

from assembly_page import number
from assembly_view import is_disc, overlap, size_of


def piece(key):
    name = key.split(":")[0]
    return "sachet" if name.startswith("sachet-") else name


def glue_faults(sheet, facts):
    """Every glue place of the box in exactly one step, its size on the sheet, and at least one place of each step in sight."""
    out, used = [], [j for row in sheet.steps.values() for j in row["joints"]]
    for joint in facts["sources"]:
        if used.count(joint) != 1:
            out.append(f"glue {joint[0]} on {joint[1]} is in {used.count(joint)} steps")
    out += [f"glue {j[0]} on {j[1]} is no joint of this box" for j in used if j not in facts["sources"]]
    said = Counter(words for page in sheet.pages for words, _ in page.notes)          # two steps may glue alike: each letters its own line
    for n, row in sheet.steps.items():
        due = [j for j in facts["sources"] if j in row["joints"]]
        if not due:
            continue
        found = {}
        for joint in due:                                          # measured again, on the sheet of the wall this time
            if joint in sheet.given:
                area = sheet.given[joint]
            else:
                area = overlap(sheet.final[joint[0]], sheet.final[joint[1]])[1]
            key = (is_disc(area), *(int(v + 0.5) for v in size_of(area)))
            found[key] = found.get(key, 0) + 1
        shapes = [(count, *key) for key, count in sorted(found.items(), key=lambda row_: -row_[0][1] * row_[0][2])]
        x0, _, x1, _ = row["cell"]
        sheet.turn(row["page"])
        lines = sheet.wrap(sheet.glue_text(shapes), x1 - x0 - 2)
        for line in lines:
            if not said[line]:
                out.append(f"step {n}: the glue line '{line}' is not on the sheet")
            said[line] -= 1
        if not any(share >= 0.25 for share in row["seen"].values()):
            out.append(f"step {n}: no glue place can be seen in its drawing")
    return out


def play_faults(sheet, fresh):
    said = " | ".join(words for page in sheet.pages for words, _ in page.notes)
    out = []
    for claim, shown, digits in sheet.plays:
        real = number(fresh[claim], digits)
        if shown != real:
            out.append(f"play '{claim}': the sheet says {shown}, the box measures {real}")
        if not re.search(rf"(?<![\d,]){re.escape(shown)}(?!,?\d)", said):
            out.append(f"play '{claim}': {shown} is not lettered on the sheet")
    return out


def word_faults(sheet):
    """A step is told in at most eight words."""
    return [f"step {n}: '{row['words']}' has {len(row['words'].split())} words" for n, row in sheet.steps.items() if len(row["words"].split()) > 8]


def name_faults(sheet):
    """Every part that a step speaks of is named on the flat blank."""
    out = []
    for n, row in sheet.steps.items():
        words = f"{row['words']} {row['note']}".lower()
        out += [f"step {n}: '{name}' is not named on the flat blank" for name in sheet.vocab
                if re.search(rf"(?<!\w){name}(?!\w)", words) and name not in sheet.named]
    return out


def part_faults(sheet, facts):
    out = []
    for n, row in sheet.steps.items():
        needs = facts["needs"][n] | {piece(key) for joint in row["joints"] for key in joint}
        shown = row["pieces"]
        out += [f"step {n}: {p} is needed and not drawn" for p in sorted(needs - shown)]
        out += [f"step {n}: {p} is drawn before step {facts['introduced'][p]} brings it" for p in sorted(shown) if facts["introduced"][p] > n]
    return out


def faults(sheet, facts, fresh):
    return (glue_faults(sheet, facts) + play_faults(sheet, fresh) + part_faults(sheet, facts) + word_faults(sheet) + name_faults(sheet)
            + [f"page {k + 1}: {f}" for k, page in enumerate(sheet.pages) for f in page.faults()])


# ---- planted faults ------------------------------------------------------------------------------------------------

def _drop_glue(sheet, facts):
    n = next(n for n, row in sheet.steps.items() if row["joints"])
    sheet.steps[n]["joints"].pop()


def _wrong_size(sheet, facts):
    page, k, words, shape = next((p, k, *note) for p in sheet.pages for k, note in enumerate(p.notes) if note[0].startswith("Keo "))
    page.notes[k] = (re.sub(r"\d+(?=\D*$)", lambda m: str(int(m[0]) + 1), words), shape)


def _wrong_play(sheet, facts):
    claim, shown, digits = sheet.plays[0]
    sheet.plays[0] = (claim, number(float(shown.replace(",", ".")) + 0.4, digits or 0), digits)


def _struck_words(sheet, facts):
    words, shape = sheet.page.notes[0]
    y = (shape.bounds[1] + shape.bounds[3]) / 2
    sheet.page.line([(shape.bounds[0], y), (shape.bounds[2], y)])


def _crowded_heading(sheet, facts):
    page = sheet.pages[0]
    low = next(b for b, heading in page.blocks if heading)
    page.blocks.append((affinity.translate(low, 0, -(low.bounds[3] - low.bounds[1]) - 2), False))


def _unnamed_part(sheet, facts):
    name = next(n for n in sheet.vocab if any(n in row["words"].lower() for row in sheet.steps.values()) and n in sheet.named)
    sheet.named.discard(name)


def _late_part(sheet, facts):
    """Draw a part into a step that comes before it."""
    n, (there, early) = facts["late"]
    sheet.turn(sheet.steps[n]["page"])
    x0, y0, x1, y1 = sheet.steps[n]["cell"]
    sheet.draw(n, (x0 + 20, y0 + 30, x0 + 60, y0 + 70), there + early, -30, 30, hatch={})


def _lost_part(sheet, facts):
    n = max(sheet.steps)
    sheet.steps[n]["pieces"].pop()


def _long_caption(sheet, facts):
    sheet.steps[1]["words"] += " cho thật chắc và thật phẳng"


PLANTS = [("a glue place is left out of its step", _drop_glue, "glue "),
          ("a glue size is lettered 1 mm too long", _wrong_size, "the glue line"),
          ("a play number is 0,4 off", _wrong_play, "the box measures"),
          ("a line runs through a word", _struck_words, "touches a line"),
          ("a part is drawn before its step", _late_part, "before step"),
          ("a part is missing from a drawing", _lost_part, "needed and not drawn"),
          ("a step caption runs long", _long_caption, "words"),
          ("a heading is crowded by the text above it", _crowded_heading, "text block and the heading"),
          ("a part name is missing on the flat blank", _unnamed_part, "not named on the flat")]


def prove(sheet, facts, fresh):
    """Plant each fault on a copy of the sheet. Returns [(fault, caught by)] and raises when one passes."""
    found = []
    for title, plant, sign in PLANTS:
        spoilt = copy.copy(sheet)
        spoilt.steps, spoilt.plays = copy.deepcopy(sheet.steps), list(sheet.plays)
        spoilt.named, spoilt.pages = set(sheet.named), []
        for page in sheet.pages:
            twin = copy.copy(page)
            for name in ("out", "strokes", "areas", "notes", "blocks"):
                setattr(twin, name, list(getattr(page, name)))
            twin.labels = set(page.labels)
            spoilt.pages.append(twin)
        spoilt.page = spoilt.pages[0]
        plant(spoilt, facts)
        caught = [f for f in faults(spoilt, facts, fresh) if sign in f]
        if not caught:
            raise SystemExit(f"not caught: {title}")
        found.append((title, caught[0]))
    return found
