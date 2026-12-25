"""The last look before a hand-over: every file made by the tool is what the sources make now, and every check passes.

Checks, in stages: record; files; approvals, mark, colour, type; artwork-current, tokens; artwork; kit, goods, launch, motion; proof-current, print-current.
Each stage is made from the one before it. When a stage fails, the later ones are not judged, and `judge` names them.
Offline. It changes nothing in the brand folder.
"""
import tempfile
from pathlib import Path

from design_os_brand import (artwork, blanks, checks, compose, dieline, fold, gates, kit, launch, limits, mark, poses, printfile, proof, record as rec, svg, tokens,
                             typeface)

NOBODY = "not verified"                                         # how a check begins a line about something that it could not judge
NEEDED = ("mark", "colours", "pairs", "type", "surfaces")
UNREADABLE = (compose.LayoutError, dieline.DielineError, fold.FoldError, kit.KitError, launch.LaunchError, limits.LimitError, mark.MarkError, poses.PoseError, printfile.PrintError,
              rec.RecordError, svg.SvgError, tokens.TokenError, typeface.FontError)


def _record(folder):
    try:
        data = rec.load(folder)
    except rec.RecordError as error:
        yield f"record: {error}"
        return
    found = rec.problems(data)
    yield from (f"record: {line}" for line in found)
    if not found:
        yield from (f"record: /{part}: nothing here yet, so the hand-over is not complete" for part in NEEDED if not data.get(part))


def _files_of(data):
    """Every file the record names, with the place that names it."""
    yield from ((f"/taste/heroes/{h['id']}", h["file"]) for h in data.get("taste", {}).get("heroes", []))
    yield "/mark/master", data["mark"]["master"]
    yield from ((f"/mark/forms/{form['id']}", form["file"]) for form in data["mark"].get("forms", []))
    yield from ((f"/type/{face['role']}", face["file"]) for face in data["type"])
    if "mark" in data.get("today", {}):
        yield "/today/mark", data["today"]["mark"]
    yield from ((f"/{part}/{one['id']}", one["file"]) for part in ("drawings", "pictures") for one in data.get(part, []))
    yield from ((f"/places/seen_in/{one['id']}", one["file"]) for one in data.get("places", {}).get("seen_in", []))
    if "launch" in data:
        yield "/launch", data["launch"]
    yield from (("/motion", name) for name in gates.moving_files(data))
    yield from ((f"/goods/{thing['id']}/{one['id']}/file", one["file"]) for thing in data.get("goods", []) for one in thing["prints"])
    for surface in data["surfaces"]:
        yield from ((f"/surfaces/{surface['id']}/{key}", surface[key]) for key in ("layout", "artwork", "poses") if key in surface)
        if "dieline" in surface:
            yield f"/surfaces/{surface['id']}/dieline", surface["dieline"]["svg"]


def _files(folder):
    for place, name in _files_of(rec.load(folder)):
        try:
            path = rec.inside(folder, name)
        except rec.RecordError as error:
            yield f"files: {place}: {error}"
            continue
        if not path.is_file():
            yield f"files: {place}: {name} does not exist"


def _approvals(folder):
    try:
        yield from (f"approvals: {row['gate']}: {row['why']}; show it to the owner again" for row in gates.status(folder)
                    if row["state"] == "changed")
    except gates.GateError as error:
        yield f"approvals: {error}"


def _check(name):
    def lines(folder):
        try:
            result = checks.RUN[name](folder)
        except UNREADABLE as error:
            yield f"{name}: {error}"
            return
        found = checks.findings(result)
        for one in found:
            where = " ".join(str(one[k]) for k in ("surface", "place", "where", "panel", "role", "pair", "part", "text") if k in one)
            yield f"{name}: {where}{': ' if where else ''}{one['kind']}, {one.get('advice', 'see the full result')}"
        yield from (f"{name}: {line}" for line in result.get("told", []) if line.startswith(NOBODY))
        if not found:
            yield from (f"{name}: {r['surface']}: {r['why']}" for r in result.get("surfaces", []) if r.get("why"))
    return lines


def _kit(folder):
    """Only a brand that goes past the pack has a kit to judge."""
    if gates.LAUNCH in gates.used(rec.load(folder)):
        yield from _check("kit")(folder)


def _own(name):
    """The check of a part that not every brand has."""
    def run(folder):
        if rec.load(folder).get(name):
            yield from _check(name)(folder)
    return run


def _mark(folder):
    """The mark check reads the forms that a surface uses. The others must be drawings too."""
    data, bad = rec.load(folder), False
    for form in data["mark"].get("forms", []):
        try:
            wrong = "" if svg.read(rec.inside(folder, form["file"])).shapes else f"{form['file']} draws nothing"
        except svg.SvgError as error:
            wrong = str(error)
        if wrong:
            bad = True
            yield f"mark: /mark/forms/{form['id']}: {wrong}"
    if not bad:
        yield from _check("mark")(folder)


def _made(folder):
    """The surfaces whose artwork this tool makes from a layout."""
    return [s for s in rec.load(folder)["surfaces"] if "layout" in s and "artwork" in s]


def _drawn(folder):
    """Every surface with artwork, whoever drew it: its proof sheet and its print file can grow old in the same way."""
    return [s for s in rec.load(folder)["surfaces"] if s["material"] != "screen" and not artwork.lacks(folder, s)]


def _artwork(folder):
    for surface in _made(folder):
        try:
            fresh = compose.build(folder, surface["id"])
        except UNREADABLE as error:
            yield f"artwork-current: {surface['id']}: the layout cannot be built, {error}"
        except (KeyError, TypeError, AttributeError, ValueError) as error:
            yield f"artwork-current: {surface['id']}: {surface['layout']} is not a readable layout, {type(error).__name__} {error}"
        else:
            if rec.inside(folder, surface["artwork"]).read_text(encoding="utf-8", errors="replace") != fresh:
                yield f"artwork-current: {surface['id']}: the layout makes another artwork; run `design-os-brand compose`"


def _proof(folder):
    for surface in _drawn(folder):
        path = rec.inside(folder, f"proof/{surface['id']}.svg")
        if path.is_file() and path.read_text(encoding="utf-8", errors="replace") != proof.build(folder, surface["id"]):
            yield f"proof-current: {surface['id']}: the proof sheet is old; run `design-os-brand proof`"


def _print(folder):
    with tempfile.TemporaryDirectory() as room:
        for surface in _drawn(folder):
            for draft in (True, False):
                path = rec.inside(folder, f"print/{surface['id']}{'-draft' if draft else ''}.pdf")
                if not path.is_file():
                    continue
                try:
                    fresh = Path(printfile.write(folder, surface["id"], draft, Path(room) / path.name))
                except printfile.PrintError as error:
                    yield f"print-current: {path.name}: must not leave, {error}"
                    continue
                if fresh.read_bytes() != path.read_bytes():
                    yield f"print-current: {path.name}: the print file is old; run `design-os-brand print{' --draft' if draft else ''}`"


STAGES = ({"record": _record}, {"files": _files},
          {"approvals": _approvals, "mark": _mark, "colour": _check("colour"), "type": _check("type")},
          {"artwork-current": _artwork, "tokens": _check("tokens")}, {"artwork": _check("artwork")},
          {"kit": _kit, **{name: _own(name) for name in gates.OWN}},
          {"proof-current": _proof, "print-current": _print})
NAMES = tuple(name for stage in STAGES for name in stage)


def open_lines(folder):
    """What nobody has given yet: each unknown in the record, and the named blanks on each surface."""
    data = rec.load(folder)
    found = [f"unknown: {fact}" for fact in data.get("unknown", [])]
    left = blanks.in_record({name: part for name, part in data.items() if name not in ("unknown", "approvals")})
    found += [f"{rec.FILE}: {', '.join(left)}"] if left else []
    found += [f"taste: hero {hero['id']} is {hero['file']}, not a picture" for hero in data.get("taste", {}).get("heroes", [])
              if not hero["file"].lower().endswith(gates.PICTURES)]
    if "launch" in data:
        try:
            found += [f"post {post['id']} waits for: {'; '.join(launch.waiting(post))}" for post in launch.table(folder, data).get("posts", []) if launch.waiting(post)]
        except launch.LaunchError as error:                         # `status` must still say how far the brand is
            found.append(f"{data['launch']}: {str(error).splitlines()[0]}")
    for surface in data.get("surfaces", []):
        if not artwork.lacks(folder, surface):
            left = blanks.of(artwork.load(folder, surface))
            found += [f"{surface['id']}: {', '.join(left)}"] if left else []
    return found


def judge(folder):
    """What must be fixed, one `<check>: <what to fix>` per line; checks not judged yet; gates still waiting for an owner; open facts."""
    unjudged = []
    for n, stage in enumerate(STAGES):
        lines = [line for run in stage.values() for line in run(folder)]
        found = [line for line in lines if f": {NOBODY}" not in line]
        unjudged += [line for line in lines if f": {NOBODY}" in line]
        if found:
            return {"problems": found, "not_judged": [name for later in STAGES[n + 1:] for name in later], "waiting": [], "open": []}
    return {"problems": [], "not_judged": [], "waiting": [r["gate"] for r in gates.status(folder) if r["state"] != "approved"],
            "open": [*open_lines(folder), *unjudged]}


def words(result):
    """The command, the skill and the server all say the same."""
    if result["problems"]:
        left = result["not_judged"]
        return "\n".join(result["problems"] + ([f"not judged yet: {', '.join(left)}"] if left else []))
    left = "\nstill open:\n  " + "\n  ".join(result["open"]) if result["open"] else ""
    return "ok\nwaiting for the owner: " + (", ".join(result["waiting"]) or "nothing") + left
