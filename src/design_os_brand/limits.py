"""Numbers the checks use. They come from the knowledge pack through data/limits.json, never from code."""
import json
from importlib import resources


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
    if surface is not None and material != "screen" and not surface.get("process"):
        raise LimitError(f"surface {surface.get('id', '?')} does not say how it is printed; offset and flexo have different limits, so add its process")
    process, known = (surface or {}).get("process", "any"), table()
    names = (f"{name}-{material}-{process}", f"{name}-{process}", f"{name}-{material}", name)
    rows = [known[n] for n in names if n in known]
    if not rows:
        raise LimitError(f"no sourced number for {name} on {material}; ask the printer and add it to printer_limits")
    row = (min if rows[0]["compare"] == "at-most" else max)(rows, key=lambda r: float(r["value"]))
    return {"id": row["id"], "value": float(row["value"]), "basis": row["basis"], "evidence": row["claims"]}
