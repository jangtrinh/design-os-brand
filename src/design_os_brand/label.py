"""Check a Vietnamese food or drink label: what must be there, how large, and in which language.

It covers goods made and sold in Vietnam. Imported goods need an extra label with other rules. Not legal advice.
"""
import re

from design_os_brand import limits, record as rec, typeface

CORE = {"product-name": "goods name", "responsible": "name and address of the responsible party", "origin": "origin"}
GOODS = {"net-quantity": "net quantity", "made-on": "manufacture date", "best-before": "expiry or best-before date",
         "ingredients": "ingredients", "warnings": "warnings", "storage": "use and storage instructions"}
FIELDS = {**CORE, **GOODS, "nutrition": "nutrition values"}
STEPS = ((50, "50"), (200, "200"), (1000, "1000"), (float("inf"), "more"))
AMOUNT = re.compile(r"(\d+(?:[.,]\d+)?)\s*(kg|g|ml|l)\b", re.I)
SEVERAL = re.compile(r"(\d+)\s*(?:[^\W\d]+\s*){0,2}[x×]\s*(\d+(?:[.,]\d+)?)\s*(kg|g|ml|l)\b", re.I)
DATE = re.compile(r"\d{1,4}\s*[./\- ]\s*\d{1,2}\s*[./\- ]\s*\d{1,4}")
GOOD_DATE = re.compile(r"(0[1-9]|[12]\d|3[01])\s*[./\- ]\s*(0[1-9]|1[0-2])\s*[./\- ]\s*(\d{4}|\d{2})")
VAGUE = re.compile(r"\b(khoảng|tối thiểu|xấp xỉ|about|minimum|approx\w*)\b", re.I)


def check(folder, data, surface, art):
    facts = surface.get("label")
    if not facts:
        return []
    fonts = {f["role"]: rec.inside(folder, f["file"]) for f in data["type"]}
    lines = [{**s.data, "panel": panel, "height": _height(fonts[s.data["font"]], s.data)}
             for panel, shapes in art.content.items() for s in shapes if s.data.get("label")]
    own = {}
    for line in lines:
        if line["lang"] == "vi":
            own.setdefault(line["label"], []).append(line)
    plain = [(panel, s.data["text"]) for panel, shapes in art.content.items() for s in shapes if s.data.get("text") and not s.data.get("label")]
    found = [*_present(facts, own, lines), *_sizes(own, lines), *_dates(own), *_others(facts, plain)]
    if "net-quantity" in own:
        found += [*_quantity(facts, own["net-quantity"], fonts), *_units(facts, own["net-quantity"])]
    return found


def closest(folder, data, surface, art):
    """How high the lowest letter of the net quantity is, and how high it must be. Nothing when the pack does not state it."""
    facts, fonts = surface.get("label"), {f["role"]: rec.inside(folder, f["file"]) for f in data["type"]}
    lines = [s.data for shapes in art.content.values() for s in shapes if s.data.get("label") == "net-quantity" and s.data["lang"] == "vi"]
    found = _tallest(facts, lines, fonts) if facts else None
    return {"net_mm": round(found[0], 2), "net_limit_mm": _least(facts)} if found else {}


def _least(facts):
    step = next(name for top, name in STEPS if facts["net_amount"] <= top)
    return limits.pick(f"net-quantity-height-{step}")["value"]


def _tallest(facts, lines, fonts):
    """The largest place that states the right amount: the height of its lowest letter, the words, and the line."""
    right = [(m, line) for line in lines for m in AMOUNT.finditer(line["text"]) if _base(m) == (facts["net_amount"], facts["net_unit"])]
    return max(((_lowest(m.group(0), line, fonts), m, line) for m, line in right), key=lambda row: row[0], default=None)


def _height(font, note):
    """Height of a capital letter in millimetres, so that two different fonts can be compared."""
    weight = float(note["weight"]) if note["weight"] else None
    return -typeface.outline(font, "H", float(note["size-mm"]), weight=weight).bounds[1]


def _present(facts, own, lines):
    wanted = {**CORE, **GOODS, **({"nutrition": FIELDS["nutrition"]} if facts["nutrition"] == "shown" else {})}
    for name in sorted({line["label"] for line in lines} - set(FIELDS)):
        yield {"kind": "label-unknown", "field": name, "advice": f"use one of {', '.join(FIELDS)}"}
    for name, words in wanted.items():
        if name not in own:
            yield {"kind": "label-missing", "field": name, "advice": f"the {words} must be shown in Vietnamese"}
    if facts["nutrition"] == "exempt" and not facts.get("nutrition_reason"):
        yield {"kind": "label-missing", "field": "nutrition", "advice": "say in nutrition_reason why this product is exempt"}


def _sizes(own, lines):
    names = own.get("product-name", [])
    if names:
        tallest = max(line["height"] for line in names)
        for field, rows in own.items():
            if field != "product-name" and max(r["height"] for r in rows) >= tallest:
                yield {"kind": "label-name-size", "field": field, "panel": names[0]["panel"],
                       "advice": "the goods name must be the largest of all required contents"}
    for line in lines:
        same = [r["height"] for r in own.get(line["label"], [])]
        if line["lang"] != "vi" and same and line["height"] > max(same) + 0.005:
            yield {"kind": "label-language-size", "field": line["label"], "panel": line["panel"],
                   "advice": "text in another language must not be larger than the Vietnamese text"}
    small = limits.pick("small-pack-letter-height")["value"]
    for line in lines:
        if line["height"] < small - 0.005:
            yield {"kind": "label-letter-height", "field": line["label"], "panel": line["panel"],
                   "measured_mm": round(line["height"], 2), "limit_mm": small,
                   "advice": "a pack that needs smaller letters counts as small; enlarge them, or move the other contents to a leaflet or e-label"}


def _dates(own):
    for field in ("made-on", "best-before"):
        for line in own.get(field, []):
            for written in DATE.findall(line["text"]):
                if not GOOD_DATE.fullmatch(written.strip()):
                    yield {"kind": "label-date", "field": field, "text": written, "advice": "write day, month, year"}


def _quantity(facts, lines, fonts):
    text = " ".join(line["text"] for line in lines)
    if VAGUE.search(text):
        yield {"kind": "label-quantity-words", "text": text, "advice": "a net quantity may not say about or minimum"}
    found, least = _tallest(facts, lines, fonts), _least(facts)
    if not found:
        yield {"kind": "label-quantity", "text": text,
               "advice": f"the label must state {facts['net_amount']:g} {facts['net_unit']}, as in the record"}
        return
    height, match, line = found
    if height < least - 0.005:
        yield {"kind": "label-quantity-height", "panel": line["panel"], "text": match.group(0), "measured_mm": round(height, 2),
               "limit_mm": least, "advice": "every letter and digit of the net quantity must reach this height"}


def _lowest(words, line, fonts):
    weight = float(line["weight"]) if line["weight"] else None
    boxes = [typeface.outline(fonts[line["font"]], letter, float(line["size-mm"]), weight=weight).bounds for letter in words if letter.isalnum()]
    return min(b[3] - b[1] for b in boxes)


def _others(facts, lines):
    """Another amount in the same unit, on a face that is not the label, is an old net quantity until the record says what it is."""
    known = {(facts["net_amount"], facts["net_unit"]), (facts.get("units", {}).get("each"), facts["net_unit"])}
    known |= {_base(m) for words in facts.get("other_amounts", []) for m in AMOUNT.finditer(words)}
    for panel, text in lines:
        for match in AMOUNT.finditer(text):
            if _base(match) not in known and _base(match)[1] == facts["net_unit"]:
                yield {"kind": "label-other-amount", "panel": panel, "text": match.group(0), "advice": f"the net quantity is {facts['net_amount']:g} "
                       f"{facts['net_unit']}; correct this one, or name it in label.other_amounts when it means something else, such as one serving"}


def _units(facts, lines):
    """A pack that holds several units states the amount of each and the total: Decree 37/2026, annex on quantity, item 3."""
    inside = facts.get("units")
    if not inside:
        return
    count, each, unit = inside["count"], inside["each"], facts["net_unit"]
    if abs(count * each - facts["net_amount"]) > 1e-6:
        yield {"kind": "label-units-sum", "measured": round(count * each, 3), "limit": facts["net_amount"],
               "advice": f"{count} x {each:g} {unit} is not the net amount in the record"}
    if not any(int(m.group(1)) == count and _amount(m.group(2), m.group(3)) == (each, unit) for line in lines for m in SEVERAL.finditer(line["text"])):
        yield {"kind": "label-units", "text": " ".join(line["text"] for line in lines),
               "advice": f"write the units too, for example {count} × {each:g} {unit}, in the net quantity"}


def _base(match):
    return _amount(*match.groups())


def _amount(number, unit):
    amount, unit = float(number.replace(",", ".")), unit.lower()
    return (amount * 1000, {"kg": "g", "l": "ml"}[unit]) if unit in ("kg", "l") else (amount, unit)
