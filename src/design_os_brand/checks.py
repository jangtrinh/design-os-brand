"""The five checks by name, what each one needs and reads, and how a run is recorded."""
from design_os_brand import artwork, colour, gates, mark, record as rec, tokens, typeface

NEEDS = {"mark": ("mark", "surfaces"), "colour": ("colours", "pairs", "surfaces"), "type": ("type",),
         "artwork": ("mark", "colours", "type", "surfaces"), "tokens": ("mark", "colours", "pairs", "type")}
RUN = {"mark": mark.audit, "colour": colour.proof, "type": typeface.check, "artwork": artwork.check, "tokens": tokens.check}


def _files(data, name):
    """Every file a check reads, so its receipt goes stale when one of them changes."""
    fonts, marks = [f["file"] for f in data.get("type", [])], gates.files_of(data, "mark") if "mark" in data else []
    boxes = [p for s in data.get("surfaces", []) if "artwork" in s for p in gates.pack_files(s)]
    found = {"mark": marks, "colour": [], "type": fonts, "artwork": marks + fonts + boxes, "tokens": [tokens.FILE] + fonts}[name]
    return list(dict.fromkeys(found))


def findings(result):
    """All findings of one check, whatever level they are stored at."""
    return result.get("findings") or [{"surface": r["surface"], **f} for r in result.get("surfaces", []) for f in r.get("findings", [])]


def load(folder):
    """The record, or an error that lists every problem in it."""
    data = rec.load(folder)
    found = rec.problems(data)
    if found:
        raise rec.RecordError(f"{rec.FILE} has problems:\n  " + "\n  ".join(found))
    return data


def run_check(folder, name):
    data = load(folder)
    missing = [part for part in NEEDS[name] if not data.get(part)]
    if missing:
        plan = "; write down what will be printed: id, object, material, process, mark_width_mm. The dieline can wait" if "surfaces" in missing else ""
        raise rec.RecordError(f"the {name} check needs {', '.join(missing)} in {rec.FILE}{plan}")
    if name == "artwork" and not any("artwork" in s for s in data["surfaces"]):
        raise rec.RecordError("no surface has artwork yet; run `design-os-brand compose`")
    if name == "tokens":
        tokens.write(folder)
    result = RUN[name](folder)
    gates.write_receipt(folder, name, result["ok"], _files(data, name), result)
    if name == "mark":
        rec.inside(folder, "checks/mark.svg").write_text(mark.picture(folder, result), encoding="utf-8")
    return result


def ready(data):
    """The checks this record has enough for."""
    return [name for name in RUN if all(data.get(part) for part in NEEDS[name])
            and (name != "artwork" or any("artwork" in s for s in data["surfaces"]))]
