"""Write the brand's values as design tokens in the 2025.10 format, and check that the file still says the same."""
import json
import math

from design_os_brand import record as rec, typeface
from design_os_brand.compose import hex_of

FILE = "tokens/brand.tokens.json"
OURS = "io.github.jangtrinh.design-os-brand"


class TokenError(Exception):
    """The record cannot give a complete token file."""


def build(folder):
    data = rec.load(folder)
    fonts = typeface.check(folder)
    if not fonts["ok"]:
        raise TokenError("a font fails its check, so no line height can be promised; run `check type`")
    # the type stands on each token, because some readers do not take it from the group above
    colours = {}
    for row in data["colours"]:
        colours[row["role"]] = {"$type": "color", "$description": row["name"], "$value": {
            "colorSpace": "srgb", "components": row["srgb"], "alpha": 1, "hex": hex_of(row["srgb"])}}
        printed = {k: row[k] for k in ("cmyk", "spot") if k in row}
        if printed:
            colours[row["role"]]["$extensions"] = {OURS: printed}
    pairs = {}
    for pair in data["pairs"]:
        group = pairs.setdefault(f"{pair['front']}-on-{pair['back']}", {"$description": f"For {pair['use'].replace('-', ' ')}"})
        group.update({side: {"$type": "color", "$value": f"{{colour.{pair[side]}}}"} for side in ("front", "back")})
    needed = {face["role"]: face["line_height_needed"] for face in fonts["faces"]}
    family = {row["role"]: {"$type": "fontFamily", "$value": row["family"]} for row in data["type"]}
    height = {role: {"$type": "number", "$value": math.ceil(value * 20 - 1e-9) / 20,
                     "$description": "The least that keeps the tallest and lowest letters of two lines apart"}
              for role, value in needed.items()}
    return {"$description": data["identity"]["name"], "colour": colours, "pair": pairs,
            "font": {"family": family, "line-height": height},
            "mark": {"min-width": {"$type": "dimension", "$value": {"value": data["mark"]["min_width_px"], "unit": "px"}}}}


def text(folder):
    return json.dumps(build(folder), ensure_ascii=False, indent=2) + "\n"


def write(folder):
    path = rec.inside(folder, FILE)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text(folder), encoding="utf-8")
    return path


def check(folder):
    path = rec.inside(folder, FILE)
    same = path.is_file() and path.read_text(encoding="utf-8", errors="replace") == text(folder)
    found = [] if same else [{"kind": "tokens", "file": FILE, "advice": "missing or out of date; run `design-os-brand tokens`"}]
    return {"ok": same, "file": FILE, "findings": found}
