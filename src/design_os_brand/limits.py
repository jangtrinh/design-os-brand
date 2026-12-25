"""Numbers the checks use. They come from the knowledge pack through data/limits.json, never from code."""
import json
from importlib import resources

MATERIALS = ("coated-board", "uncoated-board", "corrugated-board", "adhesive-label")


class LimitError(Exception):
    """A check has no sourced number to compare with."""


def table():
    text = resources.files("design_os_brand").joinpath("data/limits.json").read_text(encoding="utf-8")
    return {row["id"]: row for row in json.loads(text)["limits"]}


def pick(name, material="any", surface=None):
    """The strictest number that fits the material and the printing process. A printer's own number comes first and is named as such."""
    for own in (surface or {}).get("printer_limits", []):
        if own["limit"] == name:
            return {"id": name, "value": own["value"], "basis": "printer", "evidence": own["evidence"]}
    if material != "screen" and (surface is not None or material != "any") and not (surface or {}).get("process"):
        who = f"surface {surface.get('id', '?')}" if surface is not None else f"a {material} job with no surface"
        raise LimitError(f"{who} does not say how it is printed; offset and flexo have different limits, so add its process")
    process, known = (surface or {}).get("process", "any"), table()
    names = (f"{name}-{material}-{process}", f"{name}-{process}", f"{name}-{material}", name)
    rows = [known[n] for n in names if n in known]
    if not rows:
        raise LimitError(f"no sourced number for {name} on {material}; ask the printer and add it to printer_limits")
    row = (min if rows[0]["compare"] == "at-most" else max)(rows, key=lambda r: float(r["value"]))
    return {"id": row["id"], "value": float(row["value"]), "basis": row["basis"], "evidence": row["claims"]}
