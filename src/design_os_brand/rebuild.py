"""Make again everything that follows from the record, in the order in which each step needs the one before it.

A change is made in the record, a layout or a drawing. This does the rest and stops at the first thing that must be fixed.
"""
from design_os_brand import checks, compose, dieline, gates, printfile, proof, record as rec


def panels(folder, surface):
    """Each panel of a dieline: its name, its width and height, and the corner that a layout measures from."""
    cut = surface["dieline"]
    box = dieline.read(rec.inside(folder, cut["svg"]), cut["style"], cut["size_mm"])
    return {name: [round(v, 2) for v in (area.bounds[2] - area.bounds[0], area.bounds[3] - area.bounds[1], *area.bounds[:2])]
            for name, area in box.panels.items()}


def boxes(folder, surfaces):
    """Draw each dieline this tool can make. A form drawn by hand is only read. Returns (path or None, surface, panels)."""
    done = []
    for surface in surfaces:
        cut = surface["dieline"]
        path = None if cut["style"] == dieline.DRAWN else rec.inside(folder, cut["svg"])
        if path:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(dieline.generate(cut["style"], cut["size_mm"]), encoding="utf-8")
        done.append((path, surface["id"], panels(folder, surface)))
    return done


def _checked(folder, names, made):
    """Run these checks in order. Returns the first one that must be fixed, or nothing."""
    for name in names:
        result = checks.run_check(folder, name)
        made.append(f"check {name}: {'pass' if result['ok'] else 'fix'}")
        if not result["ok"]:
            return {"made": made, "stopped": name, "result": result, "waiting": []}
    return None


def run(folder):
    """The steps that were done, the check that stopped the work or None, and the gates that wait for an owner now."""
    data = checks.load(folder)
    surfaces = data.get("surfaces", [])
    cut, laid, drawn = ([s for s in surfaces if part in s] for part in ("dieline", "layout", "artwork"))
    made = [f"dielines: {sum(1 for path, *_ in boxes(folder, cut) if path)} drawn, {sum(1 for s in cut if s['dieline']['style'] == dieline.DRAWN)} drawn by hand and kept"]
    for surface in laid:
        compose.write(folder, surface["id"])
    made.append(f"artwork: {len(laid)}")
    ready = checks.ready(checks.load(folder))
    beyond = [name for name in ready if name in gates.CHECKS[gates.LAUNCH]]
    wrong = _checked(folder, [name for name in ready if name not in beyond], made)
    if wrong:
        return wrong
    approved = next(row for row in gates.status(folder) if row["gate"] == "packaging")["state"] == "approved"
    for surface in drawn:
        proof.make(folder, surface["id"])
        printfile.write(folder, surface["id"], draft=not approved)
    made.append(f"proof sheets: {len(drawn)}")
    made.append(f"print files: {len(drawn)}, {'final' if approved else 'drafts'}")
    wrong = _checked(folder, beyond, made)                      # a page or a post that is not ready holds back no box
    if wrong:
        return wrong
    waiting = [f"{row['gate']}: {row['why']}" for row in gates.status(folder) if row["state"] != "approved"]
    return {"made": made, "stopped": None, "result": None, "waiting": waiting}
