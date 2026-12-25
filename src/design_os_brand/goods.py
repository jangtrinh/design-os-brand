"""Clothes and things to use: each print is measured at the size it is made, against the limits of its own process.

A thing in `goods` says what somebody uses it for, so that it is not only a place for the mark. Each of its `prints` names its file, its process and its
width. The limits come from the pack `brand-launch-and-goods`; the number of the maker who does the work replaces them, through `printer_limits`.
`at` holds two numbers in mm: from the middle of the face to the middle of the print, and from the top edge of the face down to the top of the print.
A print must also stay clear of seams, handles and curves. The studio has a maker for a shirt, a bag, a mug, a cup, a bottle and a cap. Any other `kind`
is measured in the same way, has no picture yet, and nobody checks where its print stands.
"""
from shapely.ops import unary_union

from design_os_brand import compose, limits, mark, measure, placing, record as rec, svg

LIMITS = {"line": "goods-smallest-line", "gap": "goods-smallest-gap", "letter": "goods-smallest-letter"}
NO_INK = ("engraving",)                                          # the tool takes something away, so the colour is that of the thing below


def _limit(print_, what):
    """The number for this process, or nothing when no source gives one."""
    try:
        return limits.pick(LIMITS[what], surface=print_)
    except limits.LimitError:
        return None


def _thin(area, scale, what, limit, left, top):
    for spot in measure.thin_spots(area, limit["value"] / scale):
        yield {"kind": what, "measured": round(spot.width * scale, 3), "limit": limit, "x_mm": round((spot.x - left) * scale, 1), "y_mm": round((spot.y - top) * scale, 1),
               "advice": f"at {round((spot.x - left) * scale)} mm from the left and {round((spot.y - top) * scale)} mm from the top; make it wider, print larger, or ask the maker for the real limit"}


def _print(folder, data, thing, one):
    """One print: its findings, its size, and what nobody could check."""
    drawing = svg.read(rec.inside(folder, one["file"]))
    if not drawing.shapes:
        return [{"kind": "empty", "advice": f"{one['file']} draws nothing"}], {}, []
    left, top, wide, high = drawing.view_box
    scale, found, open_ = one["width_mm"] / wide, [], []
    seen = mark.visible_by_colour(drawing.shapes)
    ink = unary_union(list(seen.values()))
    for what, areas in (("line", seen.values()), ("gap", [measure.background(ink)])):
        limit = _limit(one, what)
        if limit:
            found += [spot for area in areas for spot in _thin(area, scale, what, limit, left, top)]
        else:
            open_.append(f"no sourced smallest {what} for {one['process']}; ask the maker and write it into printer_limits")
    letter = _limit(one, "letter")
    if "smallest_letter_mm" in one and letter and one["smallest_letter_mm"] < letter["value"]:
        found.append({"kind": "letter", "measured": one["smallest_letter_mm"], "limit": letter, "advice": "set the words larger, use fewer words, or ask the maker for the real limit"})
    elif "smallest_letter_mm" not in one:
        open_.append("the height of the smallest capital is not written, so it was not compared; leave `smallest_letter_mm` out only when there are no words")
    roles = {colour["role"]: compose.hex_of(colour["srgb"]).lower() for colour in data["colours"]}
    allowed = {roles[role] for role in one["colours"] if role in roles}
    if one["process"] not in NO_INK:
        found += [{"kind": "other-ink", "text": fill, "advice": "the file prints a colour that `colours` does not list"} for fill in seen if fill.lower() not in allowed]
        found += [{"kind": "cannot-be-seen", "text": role, "advice": "the ink has the colour of the thing it is printed on"} for role in one["colours"] if role == thing["colour"]]
    size = [round(one["width_mm"], 1), round(high * scale, 1)]
    room = one.get("area_mm")
    if room and (size[0] > room["size"][0] or size[1] > room["size"][1]):
        found.append({"kind": "larger-than-the-print-area", "measured": size, "limit": room["size"], "advice": f"{room['from']} gives this area"})
    if thing["kind"] in placing.PLACED:
        try:
            why = placing.misplaced(thing, one, high * scale)
        except placing.PlaceError as error:
            why = str(error)
        found += [{"kind": "cannot-stand-there", "advice": why}] if why else []
    else:
        open_.append(f"where the print stands on a {thing['kind']}; " + ("its maker in the studio measures that" if thing["kind"] in placing.SIZES else "ask the maker for a drawing"))
    return found, {"size_mm": size, "inks": len(seen)}, open_


def check(folder):
    data = rec.load(folder)
    roles, found, rows = {colour["role"] for colour in data["colours"]}, [], {}
    for thing in data.get("goods", []):
        for one in thing["prints"]:
            place = f"{thing['id']}/{one['id']}"
            faults, told, open_ = _print(folder, data, thing, one)
            found += [{"place": place, **fault} for fault in faults]
            rows[place] = {"process": one["process"], **told, **({"not verified": open_} if open_ else {})}
        for role in dict.fromkeys([thing["colour"], *(role for one in thing["prints"] for role in one["colours"])]):
            if role not in roles:
                found.append({"kind": "no-such-colour", "place": thing["id"], "text": role, "advice": "the record has no colour with this role"})
    told = [f"not verified: {place}, {why}" for place, row in rows.items() for why in row.get("not verified", [])]
    return {"ok": not found, "prints": rows, "told": told, "findings": found}
