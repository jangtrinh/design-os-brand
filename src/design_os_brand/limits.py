"""Numbers the checks use. They come from the knowledge pack through data/limits.json, never from code."""
import json
from importlib import resources


class LimitError(Exception):
    """A check has no sourced number to compare with."""


def table():
    text = resources.files("design_os_brand").joinpath("data/limits.json").read_text(encoding="utf-8")
    return {row["id"]: row for row in json.loads(text)["limits"]}


def pick(name, material="any", surface=None):
    """The number for one check. A printer's own number on the surface comes first and is named as such."""
    for own in (surface or {}).get("printer_limits", []):
        if own["limit"] == name:
            return {"id": name, "value": own["value"], "basis": "printer", "evidence": own["evidence"]}
    known = table()
    for ident in (f"{name}-{material}", name):
        if ident in known:
            row = known[ident]
            return {"id": ident, "value": float(row["value"]), "basis": row["basis"], "evidence": row["claims"]}
    raise LimitError(f"no sourced number for {name} on {material}; ask the printer and add it to printer_limits")
