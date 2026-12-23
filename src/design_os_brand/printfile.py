"""Write the file a printer opens: the checked artwork in exact inks, with the dieline on its own spot inks above it."""
from design_os_brand import artwork, colour, gates, limits, pdf, profiles, record as rec
from design_os_brand.compose import find_surface, hex_of
from design_os_brand.fineprint import PT

OVERPRINT_BELOW_PT = 12
LINES = {"cuts": ("Dieline", (0, 100, 0, 0), ""), "folds": ("Crease", (100, 0, 0, 0), "2 1"),
         "tears": ("Perforation", (0, 60, 100, 0), "1 1")}
BLACK = [0, 0, 0, 100]


class PrintError(Exception):
    """The artwork is not ready to leave."""


def _builds(data, surface):
    """The ink of each drawn colour, from the record or from the chosen press profile."""
    known = profiles.by_hash(surface["press"]["profile_sha256"]) if "press" in surface else None
    press = colour.Press(known["path"]) if known else None
    found = {}
    for row in data["colours"]:
        mix = row.get("cmyk") or (press.ink(row["srgb"]) if press else None)
        if mix is None:
            raise PrintError(f"no ink mix for {row['role']}: choose a press profile, or write `cmyk` for this colour")
        found[hex_of(row["srgb"])] = (row["spot"], mix) if "spot" in row else mix
    return found


def _rows(lines):
    parts = getattr(lines, "geoms", [lines])
    return [pair for part in parts if not part.is_empty for pair in zip(part.coords, part.coords[1:])]


def write(folder, surface_id, draft=False, into=None):
    """A final file needs an approved packaging gate. A draft may be written before that and says so in its name and title.

    `into` is another path for the file, for a comparison that must leave the brand folder alone.
    """
    data = rec.load(folder)
    surface = find_surface(data, surface_id)
    if "dieline" not in surface or "artwork" not in surface:
        raise PrintError(f"surface {surface_id} has no dieline or no artwork")
    left = [f for f in artwork.check(folder)["findings"] if f["surface"] == surface_id]
    if left:
        raise PrintError(f"{len(left)} finding(s) on {surface_id} must be fixed first; run `check artwork`")
    state = next(row for row in gates.status(folder) if row["gate"] == "packaging")
    if not draft and state["state"] != "approved":
        raise PrintError(f"packaging is {state['state']} ({state['why']}); get the owner's approval, or use --draft")
    builds, art = _builds(data, surface), artwork.load(folder, surface)
    page = pdf.Page(*art.box.view_box[2:])
    page.layer("Artwork")
    for shape in art.drawing.shapes:
        ink = builds[shape.fill]
        small = "text" in shape.data and float(shape.data["size-mm"]) * PT < OVERPRINT_BELOW_PT
        page.fill(shape.contours, ink, shape.even_odd, overprint=small and ink == BLACK)
    page.end_layer()
    for part, (title, mix, dash) in LINES.items():
        rows = _rows(getattr(art.box, part))
        if rows:
            page.layer(title)
            page.lines(rows, (title, mix), 0.18, dash)
            page.end_layer()
    trim = art.box.blank.bounds
    out = limits.pick("bleed", surface["material"], surface)["value"]
    bleed = (trim[0] - out, trim[1] - out, trim[2] + out, trim[3] + out)
    condition = surface["press"]["condition"] if "press" in surface else "not chosen"
    return pdf.save(into or rec.inside(folder, f"print/{surface_id}{'-draft' if draft else ''}.pdf"), page, trim, bleed,
                    f"{'DRAFT, not approved. ' if draft else ''}{data['identity']['name']}: {surface['object']}", f"Press condition: {condition}. Not a PDF/X file.")
