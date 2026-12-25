"""Clothes and things to use: each print is measured at the size it is made, against the limits of its own process.

A thing in `goods` says what somebody uses it for, so that it is not only a place for the mark. Each of its `prints` names its file, its process and its
width. The limits come from the pack `brand-launch-and-goods`; the number of the maker who does the work replaces them, through `printer_limits`.
`at` holds two numbers in mm: from the middle of the face to the middle of the print, and from the top edge of the face down to the top of the print.
A print must also stay clear of seams, handles, curves and other prints, and must differ from the colour below it. The studio has a maker for a shirt, a bag, a mug, a cup, a bottle and a cap. Any other `kind`
is measured in the same way, has no picture yet, and nobody checks where its print stands.
"""
from itertools import combinations
from math import pi

from shapely.affinity import affine_transform, translate
from shapely.geometry import box
from shapely.ops import unary_union

from design_os_brand import colour, compose, limits, mark, measure, placing, record as rec, svg

LIMITS = {"line": "goods-smallest-line", "gap": "goods-smallest-gap", "letter": "goods-smallest-letter"}
NO_INK = ("engraving",)                                          # the tool takes something away, so the colour is that of the thing below
THREAD = ("embroidery", "woven")                                # a thread may have a colour that no ink has
DYE = ("sublimation",)                                          # a dye goes into the thing and has no white, so what is below shows through
TOUCH_MM2 = 0.5                                                 # two prints that share less than this only touch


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


def _on_page(drawing):
    """What the file prints: each colour inside the page, and how much of the drawing lies outside it."""
    left, top, wide, high = drawing.view_box
    page, whole = box(left, top, left + wide, top + high), mark.visible_by_colour(drawing.shapes)
    seen = {fill: area for fill, area in ((fill, area.intersection(page)) for fill, area in whole.items()) if area.area > 0}
    return seen, sum(area.area for area in whole.values()) - sum(area.area for area in seen.values())


def _hidden(data, thing, one):
    """Inks that nobody can see on this thing. Two colours count as one when they are as near as a print may come to its colour on the screen."""
    known, least = {row["role"]: row["srgb"] for row in data["colours"]}, limits.pick("colour-difference")
    below = known.get(thing["colour"])
    for role in one["colours"]:
        if below is None or role not in known:
            continue
        shown = colour.dyed(known[role], below) if one["process"] in DYE else known[role]
        apart = round(colour.difference(colour.lab_of(shown), colour.lab_of(below)), 1)
        if apart <= least["value"]:
            yield {"kind": "cannot-be-seen", "text": role, "measured": apart, "limit": least,
                   "advice": f"on {thing['colour']} it looks like the thing it is printed on" + ("; a dye has no white, so the thing must be white" if one["process"] in DYE else "; take another colour")}


def _print(folder, data, thing, one):
    """One print: its findings, its size, what nobody could check, and where its ink lies on the face, in mm."""
    try:
        drawing = svg.read(rec.inside(folder, one["file"]))
    except svg.SvgError as error:
        raise svg.SvgError(f"{thing['id']}/{one['id']}: {one['file']}: {error}") from None
    left, top, wide, high = drawing.view_box
    scale, found, open_ = one["width_mm"] / wide, [], []
    seen, outside = _on_page(drawing)
    if not seen:
        return [{"kind": "empty", "advice": f"{one['file']} prints nothing on its page"}], {}, [], None
    if outside * scale ** 2 > TOUCH_MM2:
        found.append({"kind": "cut-off", "measured": round(outside * scale ** 2, 1), "advice": "square mm of the drawing lie outside its page and will not be printed; make the page larger"})
    if drawing.stretch:
        found.append({"kind": "stretched-page", "measured": drawing.stretch, "advice": "`width` and `height` of the file have another shape than its `viewBox`; take them out or correct them"})
    ink = unary_union(list(seen.values()))
    for what, areas in (("line", seen.values()), ("gap", [measure.background(ink)])):
        limit = _limit(one, what)
        if limit:
            found += [spot for area in areas for spot in _thin(area, scale, what, limit, left, top)]
        else:
            open_.append(f"no sourced smallest {what} for {one['process']}; ask the maker and write it into printer_limits")
    letter, tall = _limit(one, "letter"), high * scale
    if one.get("smallest_letter_mm", 0) > tall:
        found.append({"kind": "letter", "measured": one["smallest_letter_mm"], "advice": f"the whole print is {tall:.4g} mm high, so its smallest letter is lower than that; measure it again"})
    elif "smallest_letter_mm" in one and not letter:
        open_.append(f"no sourced smallest letter for {one['process']}; ask the maker and write it into printer_limits")
    elif "smallest_letter_mm" in one and one["smallest_letter_mm"] < letter["value"]:
        found.append({"kind": "letter", "measured": one["smallest_letter_mm"], "limit": letter, "advice": "set the words larger, use fewer words, or ask the maker for the real limit"})
    elif "smallest_letter_mm" not in one:
        open_.append("the height of the smallest capital is not written, so it was not compared; leave `smallest_letter_mm` out only when there are no words")
    roles = {row["role"]: compose.hex_of(row["srgb"]).lower() for row in data["colours"]}
    allowed = {roles[role] for role in one["colours"] if role in roles}
    if one["process"] not in NO_INK:
        found += [{"kind": "other-ink", "text": fill, "advice": "the file prints a colour that `colours` does not list"} for fill in seen if fill.lower() not in allowed]
        found += _hidden(data, thing, one)
    if one["process"] not in (*NO_INK, *THREAD):
        found += [{"kind": "never-printed", "text": row["role"], "advice": "the record says that this colour is for screens only"} for row in data["colours"] if row["role"] in one["colours"] and "screen_only" in row]
    size = [round(one["width_mm"], 1), round(tall, 1)]
    room = one.get("area_mm")
    if room and (size[0] > room["size"][0] or size[1] > room["size"][1]):
        found.append({"kind": "larger-than-the-print-area", "measured": size, "limit": room["size"], "advice": f"{room['from']} gives this area"})
    if thing["kind"] in placing.PLACED:
        try:
            why = placing.misplaced(thing, one, tall)
        except placing.PlaceError as error:
            why = str(error)
        found += [{"kind": "cannot-stand-there", "advice": f"{why}. This is measured on the studio's own drawing of a {thing['kind']}, no source gives it"}] if why else []
        open_ += [] if room else [f"the largest print that the maker of this {thing['kind']} takes; write it into `area_mm`, with the page or the mail that says so"]
    elif thing["kind"] in placing.SIZES:
        open_.append(f"where the print stands on a {thing['kind']}; its maker in the studio measures that")
        try:
            placing.size_of(thing)
        except placing.PlaceError as error:
            found.append({"kind": "cannot-stand-there", "advice": str(error)})
    else:
        open_.append(f"where the print stands on a {thing['kind']}; ask the maker for a drawing")
    x, y = one["at"]
    return found, {"size_mm": size, "inks": len(seen)}, open_, affine_transform(ink, (scale, 0, 0, scale, x - one["width_mm"] / 2 - left * scale, y - top * scale))


def _crowded(thing, laid):
    """Two prints on one spot of the same face. A wall that goes round is laid out three times, because its ends meet."""
    turns = (-1, 0, 1) if thing["kind"] in placing.WALL else (0,)
    try:
        whole = pi * placing.size_of(thing)["wide"] if len(turns) > 1 else 0
    except placing.PlaceError:                                      # named already, by the print itself
        return
    for (one, a), (two, b) in combinations(laid, 2):
        if one["face"] == two["face"] and any(a.intersection(translate(b, turn * whole)).area > TOUCH_MM2 for turn in turns):
            yield {"kind": "prints-overlap", "place": f"{thing['id']}/{one['id']}", "text": two["id"], "advice": "both are printed on one spot; move one with `at`, or draw them in one file"}


def check(folder):
    data = rec.load(folder)
    roles, found, rows = {row["role"] for row in data["colours"]}, [], {}
    for thing in data.get("goods", []):
        laid = []
        for one in thing["prints"]:
            place = f"{thing['id']}/{one['id']}"
            faults, told, open_, spot = _print(folder, data, thing, one)
            laid += [(one, spot)] if spot is not None else []
            found += [{"place": place, **fault} for fault in faults]
            rows[place] = {"process": one["process"], **told, **({"not verified": open_} if open_ else {})}
        found += _crowded(thing, laid)
        for role in dict.fromkeys([thing["colour"], *(role for one in thing["prints"] for role in one["colours"])]):
            if role not in roles:
                found.append({"kind": "no-such-colour", "place": thing["id"], "text": role, "advice": "the record has no colour with this role"})
    told = [f"not verified: {place}, {why}" for place, row in rows.items() for why in row.get("not verified", [])]
    return {"ok": not found, "prints": rows, "told": told, "findings": found}
