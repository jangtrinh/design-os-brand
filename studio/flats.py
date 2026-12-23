"""The pages of the brand book for the people who make things: the flat print files under their cutting forms, and the measured drawings."""


def short(data, surface):
    """The object up to its first comma or bracket, or to its second comma when another object starts the same."""
    parts = [part.strip() for part in surface["object"].split(" (")[0].split(",")]
    same = sum(one["object"].split(",")[0].strip() == parts[0] for one in data["surfaces"])
    return ", ".join(parts[:2] if same > 1 else parts[:1])


def measured(words, size, blank):
    """The size of the flat sheet, or of one piece when the sheet holds equal pieces. A box that the generator drew has its folded size too."""
    said = lambda *mm: "\u00a0×\u00a0".join(f"{v:.0f}" for v in mm) + "\u00a0mm"        # a size stays on one line
    if "depth" not in size:
        pieces = [tuple(round(b - a) for a, b in zip(part.bounds[:2], part.bounds[2:])) for part in getattr(blank, "geoms", [blank])]
        if len(pieces) == 1:
            return said(size["width"], size["height"])
        same = max(max(way) - min(way) for way in zip(*pieces)) <= 1
        return words["equal"].format(len(pieces), said(*pieces[0])) if same else words["sheet"].format(said(size["width"], size["height"]))
    left, top, right, bottom = blank.bounds
    return f"{said(right - left, bottom - top)}, {words['folded'].format(said(size['width'], size['depth'], size['height']))}"


def draw(page, room, words, rows, titled, across=3, down=2):
    """The ground of the page is a tint, so that white board shows."""
    full, tall, side = room
    folds = False
    wide, high = (full - 2 * side - 80 * (across - 1)) / across, (tall - 280 - 70) / down
    for n, surface in enumerate(rows):
        x, y = side + n % across * (wide + 80), 270 + n // across * high
        page.held(surface["artwork"], x, y, wide, high - 200)
        form = page.forme(surface["dieline"], x, y, wide, high - 200)
        folds = folds or not form.creases.is_empty
        below = page.tell(x, y + high - 145, short(page.data, surface), 32, wide, 42)
        state = next((name for name, end in (("final", ""), ("draft", "-draft")) if (page.brand / f"print/{surface['id']}{end}.pdf").is_file()), "none")
        page.tell(x, below, f"{measured(words, surface['dieline']['size_mm'], form.blank)}, {words[state]}", 32, wide, 42, ink=page.soft)
    if titled:
        page.say(side, 190, words["flat"], 76, page.bold)
        page.say(side + page.width(words["flat"], 76, page.bold) + 60, 190, f"{words['cut']} {words['fold'] if folds else ''}".strip(), 32)


def drawing(page, room, words, row):
    """One measured drawing, as large as the page lets it be. Its numbers count, not its size on the page."""
    full, tall, side = room
    top = 40 if row.get("titled") else 170
    if not row.get("titled"):
        page.say(side, 120, row["name"], 52, page.bold)
        page.say(side + page.width(row["name"], 52, page.bold) + 50, 120, row["size"], 34)
    page.held(row["file"], side, top, full - 2 * side, tall - top - 100)
    page.say(side, tall - 45, words["units"], 32, ink=page.soft)
