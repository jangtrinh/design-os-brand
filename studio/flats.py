"""The pages of the brand book for the people who make things: the flat print files under their cutting forms, and the measured drawings."""


def short(data, surface):
    """The object up to its first comma or bracket, or to its second comma when another object starts the same."""
    parts = [part.strip() for part in surface["object"].split(" (")[0].split(",")]
    same = sum(one["object"].split(",")[0].strip() == parts[0] for one in data["surfaces"])
    return ", ".join(parts[:2] if same > 1 else parts[:1])


def measured(words, size, flat):
    """The size of the flat sheet. A box that the generator drew has its folded size in the record: then both."""
    said = lambda *mm: "\u00a0×\u00a0".join(f"{v:.0f}" for v in mm) + "\u00a0mm"        # a size stays on one line
    if "depth" not in size:
        return said(size["width"], size["height"])
    left, top, right, bottom = flat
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
        page.tell(x, below, f"{measured(words, surface['dieline']['size_mm'], form.blank.bounds)}, {words[state]}", 32, wide, 42, ink=page.soft)
    if titled:
        page.say(side, 190, words["flat"], 76, page.bold)
        page.say(side + page.width(words["flat"], 76, page.bold) + 60, 190, f"{words['cut']} {words['fold'] if folds else ''}".strip(), 32)


def drawings(page, room, words, rows, titled):
    full, tall, side = room
    wide, high = (full - 2 * side - 80) / 2, tall - 270 - 230
    for n, row in enumerate(rows):
        x = side + n * (wide + 80)
        page.held(row["file"], x, 270, wide, high)
        page.tell(x, page.tell(x, tall - 150, row["name"], 40, wide, 52, page.bold), row["size"], 32, wide, 42, ink=page.soft)
    if titled:
        page.say(side, 190, words["drawings"], 76, page.bold)
        page.say(side + page.width(words["drawings"], 76, page.bold) + 60, 190, words["units"], 32)
