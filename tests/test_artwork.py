import json

import pytest
from shapely.geometry import box as square

from boxes import BODY, MASTER, WASH, box, fixed_limits, kinds, lay, redraw  # noqa: F401
from design_os_brand import artwork, bleed as edges, colour, compose, record as rec, svg


def test_good_artwork_passes(box):
    result = lay(box)
    assert result["ok"], result["findings"]
    assert result["surfaces"][0]["mark_width_mm"] == pytest.approx(30, abs=0.01)


def test_flood_reaches_past_the_cut_and_only_a_little_onto_the_glue(box):
    lay(box)
    art = artwork.load(box, rec.load(box)["surfaces"][0])
    assert art.background.bounds[2] == pytest.approx(280.9 + 3, abs=0.02)
    assert art.background.intersection(art.box.panels["glue"].buffer(-0.01)).bounds[0] == pytest.approx(30 - 2, abs=0.02)


def test_missing_bleed_names_the_panel(box):
    assert lay(box, floods=WASH)["ok"]
    redraw(box, '<g id="background">', '<g id="background" transform="translate(1.5 0)">')
    result = artwork.check(box)
    assert "bleed" in kinds(result) and any(f["panel"] == "lid" for f in result["findings"] if f["kind"] == "bleed")


def test_text_too_close_to_a_fold(box):
    result = lay(box, items=[{"panel": "front", "kind": "mark", "x": 1, "y": 20, "width": 30}])
    finding, = result["findings"]
    assert finding["kind"] == "safe-area" and finding["panel"] == "front" and finding["measured_mm"] == pytest.approx(1, abs=0.05)


def test_text_too_close_to_the_cut(box):
    result = lay(box, items=[{"panel": "front", "kind": "mark", "x": 25, "y": 102.5, "width": 30}])
    finding, = [f for f in result["findings"] if f["kind"] == "safe-area"]
    assert finding["limit_mm"] == 3 and finding["measured_mm"] == pytest.approx(2.5, abs=0.05)


def test_ink_on_the_glue_flap(box):
    result = lay(box, floods=[{"panels": BODY + ["glue"], "colour": "wash"}])
    assert "glue" in kinds(result)


def test_drawing_across_a_fold(box):
    result = lay(box, items=[{"panel": "front", "kind": "mark", "x": 70, "y": 20, "width": 30}])
    assert [f["panel"] for f in result["findings"]] == ["front"] and result["findings"][0]["measured_mm"] < 0


def test_mark_that_drifted_from_the_master(box):
    lay(box)
    redraw(box, 'id="mark-1"', 'id="mark-1" data-note="x"')
    assert artwork.check(box)["ok"]
    (box / "mark/master.svg").write_text(MASTER.replace('r="15"', 'r="12"'), encoding="utf-8")
    assert kinds(artwork.check(box)) == ["mark-drift"]


def test_mark_smaller_than_the_size_it_was_checked_at(box):
    result = lay(box, items=[{"panel": "front", "kind": "mark", "x": 25, "y": 20, "width": 20}])
    assert kinds(result) == ["mark-size"]


def crowd(box, y):
    """The mark is 15 mm high and asks for half of that around it, 7.5 mm."""
    word = {"panel": "front", "kind": "text", "x": 40, "y": y, "size_mm": 4, "font": "body", "colour": "ink", "align": "middle", "lines": ["Ngàn"]}
    return lay(box, items=[{"panel": "front", "kind": "mark", "x": 25, "y": 20, "width": 30}, word])


def test_words_too_close_to_the_mark(box):
    assert crowd(box, 48)["ok"]
    finding, = crowd(box, 43)["findings"]
    assert (finding["kind"], finding["near"]) == ("clear-space", "another element") and finding["limit_mm"] == 7.5 > finding["measured_mm"] > 0


@pytest.mark.parametrize(("band", "gap"), [("M80 99H150V101H80Z", None), ("M80 86H150V88H80Z", 3), ("M80 74H150V75H80Z", 0)])
def test_a_line_of_the_pattern_too_close_to_the_mark(box, band, gap):
    lay(box)
    top = artwork.load(box, rec.load(box)["surfaces"][0]).box.panels["front"].bounds[1]
    drop = top + 35 + 3 - 86                                          # the second band starts 3 mm under the mark
    redraw(box, "</g>", f'<path d="{band}" transform="translate(0 {drop})" fill="#ddeeff"/></g>'.replace("#ddeeff", "#fffad7"))
    found = [f for f in artwork.check(box)["findings"] if f["kind"] == "clear-space"]
    assert [f["measured_mm"] for f in found] == ([] if gap is None else [pytest.approx(gap, abs=0.1)])


def test_a_plate_behind_the_mark_only_is_part_of_it(box):
    lay(box)
    left, top = artwork.load(box, rec.load(box)["surfaces"][0]).box.panels["front"].bounds[:2]
    redraw(box, "</g>", f'<rect x="{left + 30}" y="{top + 25}" width="5" height="5" fill="#fffad7"/></g>')
    assert artwork.check(box)["ok"]


def test_no_mark_at_all(box):
    assert kinds(lay(box, items=[])) == ["no-mark"]


def test_colour_that_is_not_in_the_record(box):
    lay(box)
    redraw(box, 'fill="#ffffff"', 'fill="#fffffe"')
    assert kinds(artwork.check(box)) == ["colour"]


def test_a_colour_for_screens_only_has_no_ink_and_stops_a_print_file(box):
    data = rec.load(box)
    data["colours"].append({"role": "cream", "name": "Cream", "srgb": [244 / 255, 236 / 255, 226 / 255], "screen_only": True})
    rec.save(box, data)
    assert "cream" not in colour.inks(data, data["surfaces"][0])
    assert lay(box)["ok"]
    result = lay(box, floods=[{"panels": BODY, "colour": "cream"}])
    assert any(f["kind"] == "colour" and "screens only" in f["advice"] for f in result["findings"])


def test_a_surface_that_prints_one_ink_refuses_the_others(box):
    data = rec.load(box)
    data["surfaces"][0]["colours"] = ["ink"]
    rec.save(box, data)
    assert list(colour.inks(data, data["surfaces"][0])) == ["ink"]
    result = lay(box, floods=[{"panels": BODY, "colour": "paper"}])
    assert any(f["kind"] == "colour" and "this surface prints" in f["advice"] for f in result["findings"])


def test_reversed_mark_keeps_its_shape(box):
    result = lay(box, floods=[{"panels": BODY, "colour": "ink"}],
                 items=[{"panel": "front", "kind": "mark", "x": 25, "y": 20, "width": 30, "recolour": {"ink": "paper"}}])
    assert result["ok"], result["findings"]


def test_text_below_the_smallest_size(box):
    items = [{"panel": "front", "kind": "mark", "x": 25, "y": 20, "width": 30},
             {"panel": "back", "kind": "text", "x": 10, "y": 20, "size_mm": 1.5, "font": "body", "colour": "ink",
              "lines": ["Nhỏ"]}]
    finding, = lay(box, items=items)["findings"]
    assert finding["kind"] == "text-size" and finding["text"] == "Nhỏ" and finding["measured_pt"] == pytest.approx(4.25, abs=0.01)


def test_text_whose_outline_does_not_match_its_words(box):
    lay(box)
    redraw(box, 'data-text="Ngàn"', 'data-text="Ngàn Hoa"')
    assert kinds(artwork.check(box)) == ["text-changed"]


def line_of(folder, words):
    """The outline of one line of text, as it stands in the artwork file."""
    text = (folder / "box/artwork.svg").read_text(encoding="utf-8")
    start = text.rindex('<path d="', 0, text.index(f'data-text="{words}"')) + 9
    return text[start:text.index('"', start)]


def test_a_letter_that_is_gone_from_the_middle_of_a_line(box):
    """The line keeps its width and its height, so its size alone does not tell."""
    lay(box)
    whole = line_of(box, "Trà Mây")
    letters = [f"M{part}" for part in whole.split("M")[1:]]
    redraw(box, whole, "".join(letters[:2] + letters[3:]))
    finding, = artwork.check(box)["findings"]
    assert finding["kind"] == "text-changed" and finding["text"] == "Trà Mây"


def drawn(path, size):
    return svg.read_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 9 9"><path d="{path}" fill="#000000" data-size-mm="{size}"/></svg>').shapes[0]


def test_a_thin_dot_is_not_lost_in_small_print():
    letter, dot = "M0 0H0.6V0.6H0Z", "M0.2 0.7H0.23V0.73H0.2Z"
    foot = "M0 0.8H0.6V0.9H0Z"
    assert not artwork._same_letters(drawn(foot + letter, 1.06), letter + dot + foot)
    assert artwork._same_letters(drawn(foot + letter + dot, 1.06), letter + dot + foot)


def test_a_curve_that_became_corners():
    """Every point is in its place, and only the kind of the stroke changed."""
    bowl = "M0 0C0 2 3 2 3 0Z"
    assert artwork._same_letters(drawn(bowl, 4), bowl)
    assert not artwork._same_letters(drawn("M0 0L0 2L3 2L3 0Z", 4), bowl)


def test_a_speck_is_not_the_same_as_words_that_draw_nothing():
    speck = drawn("M0 0H0.01V0.01H0Z", 2)
    assert not artwork._same_letters(speck, "") and not artwork._same_letters(speck, "M0 0L0.01 0Z")


@pytest.mark.parametrize("turn", [0, 90, 37.5])
def test_the_same_letters_drawn_with_other_commands_pass(box, turn):
    items = [{"panel": "front", "kind": "mark", "x": 25, "y": 20, "width": 30},
             {"panel": "front", "kind": "text", "x": 30, "y": 75, "size_mm": 4, "font": "body", "colour": "ink", "lines": ["Trà Mây"], "turn": turn}]
    assert lay(box, items=items)["ok"]
    rings, _ = svg.outline(line_of(box, "Trà Mây"))
    redraw(box, line_of(box, "Trà Mây"), compose.path_of(svg.fill_area(rings)))
    assert artwork.check(box)["ok"]


def test_loose_shape(box):
    lay(box)
    redraw(box, "</svg>", '<rect x="100" y="100" width="2" height="2" fill="#ffffff"/></svg>')
    assert kinds(artwork.check(box)) == ["loose"]


def test_different_page(box):
    lay(box)
    redraw(box, 'viewBox="0 0 295.9', 'viewBox="0 0 290.9')
    assert kinds(artwork.check(box)) == ["page"]


def test_unknown_words_in_a_layout_are_refused(box):
    with pytest.raises(compose.LayoutError, match="lidd"):
        lay(box, floods=[{"panels": ["lidd"], "colour": "paper"}])
    with pytest.raises(compose.LayoutError, match="gold"):
        lay(box, floods=[{"panels": ["front"], "colour": "gold"}])
    with pytest.raises(compose.LayoutError, match="sizemm"):
        lay(box, items=[{"panel": "front", "kind": "text", "x": 1, "y": 1, "sizemm": 4, "font": "body", "colour": "ink",
                         "lines": ["a"]}])
    with pytest.raises(compose.LayoutError, match="size_mm"):
        lay(box, items=[{"panel": "front", "kind": "text", "x": 1, "y": 1, "font": "body", "colour": "ink", "lines": ["a"]}])


def replace_background(folder, area):
    old = (folder / "box/artwork.svg").read_text(encoding="utf-8")
    start = old.index('<path d="', old.index('id="background"')) + 9
    (folder / "box/artwork.svg").write_text(old[:start] + compose.path_of(area) + old[old.index('"', start):], encoding="utf-8")


def test_ink_that_stops_at_the_seam(box):
    lay(box, floods=WASH)
    art = artwork.load(box, rec.load(box)["surfaces"][0])
    replace_background(box, art.background.difference(art.box.panels["glue"]))
    finding, = artwork.check(box)["findings"]
    assert finding["kind"] == "glue-seam" and finding["panel"] == "left"


def test_ink_that_stops_at_the_cut_over_white_that_goes_on(box):
    """White board under the ink used to count as bleed, so an ink edge exactly on the cut line passed."""
    lay(box, floods=[{"panels": BODY, "colour": "paper"}, {"panels": BODY, "colour": "wash"}])
    art = artwork.load(box, rec.load(box)["surfaces"][0])
    text = (box / "box/artwork.svg").read_text(encoding="utf-8")
    inside = art.background.difference(art.box.panels["glue"]).intersection(art.box.blank)
    start = text.index('<path d="', text.index('fill="#ffffff"')) + 9
    (box / "box/artwork.svg").write_text(text[:start] + compose.path_of(inside) + text[text.index('"', start):], encoding="utf-8")
    found = {(f["kind"], f["panel"]) for f in artwork.check(box)["findings"]}
    assert ("bleed", "back") in found and ("glue-seam", "left") in found


def test_bleed_one_third_too_short(box):
    lay(box, floods=WASH)
    art = artwork.load(box, rec.load(box)["surfaces"][0])
    replace_background(box, art.background.intersection(art.box.blank.buffer(2, join_style="mitre")))
    assert "bleed" in kinds(artwork.check(box))


def sheet(folder, bleed):
    """A bag laid flat: folds in both directions make nine panels, and the middle one lies far from every cut."""
    lines = lambda group, rows: f'<g id="{group}">' + "".join(f'<line x1="{a}" y1="{b}" x2="{c}" y2="{d}"/>' for a, b, c, d in rows) + "</g>"
    page = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="-5 -5 40 40">'
    names = "".join(f'<circle id="{down}-{along}" cx="{5 + 10 * x}" cy="{5 + 10 * y}"/>'
                    for y, down in enumerate(["top", "mid", "low"]) for x, along in enumerate(["left", "front", "right"]))
    (folder / "box/bag.svg").write_text(
        page + lines("CUT", [(0, 0, 30, 0), (30, 0, 30, 30), (30, 30, 0, 30), (0, 30, 0, 0)])
        + lines("CREASE", [(10, 0, 10, 30), (20, 0, 20, 30), (0, 10, 30, 10), (0, 20, 30, 20)]) + f'<g id="NAMES">{names}</g></svg>', encoding="utf-8")
    ink = compose.path_of(square(0, 0, 30, 30).buffer(bleed, join_style="mitre"))
    (folder / "box/bag-art.svg").write_text(f'{page}<g id="background"><path d="{ink}" fill="#1a3326"/></g></svg>', encoding="utf-8")
    return artwork.load(folder, {**rec.load(folder)["surfaces"][0], "artwork": "box/bag-art.svg", "dieline": {
        "generator": "design-os-brand", "style": "drawn", "size_mm": {"width": 30, "height": 30}, "svg": "box/bag.svg"}})


def test_a_panel_with_folds_on_every_side_needs_no_bleed_of_its_own(box):
    def short(bleed):
        bag = sheet(box, bleed)
        return {found["panel"] for found in edges.check(bag, (bag.background, bag.background), 3)}
    assert short(3.1) == set()
    assert len(short(1)) == 8 and "mid-front" not in short(1)


def two_colours(folder, wide, over):
    """A sheet with a slot from the top. Green covers the left side up to the slot, and `over` runs across the slot from the right."""
    page, right = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="-5 -5 50 40">', 10 + wide
    cut = [(0, 0), (10, 0), (10, 12), (right, 12), (right, 0), (40, 0), (40, 30), (0, 30), (0, 0)]
    lines = "".join(f'<line x1="{a}" y1="{b}" x2="{c}" y2="{d}"/>' for (a, b), (c, d) in zip(cut, cut[1:]))
    (folder / "box/slot.svg").write_text(f'{page}<g id="CUT">{lines}</g><g id="NAMES"><circle id="front" cx="5" cy="20"/></g></svg>', encoding="utf-8")
    whole = compose.path_of(square(0, 0, 40, 30).buffer(3.1, join_style="mitre"))
    left = compose.path_of(square(-3.1, -3.1, 10, 33.1))
    (folder / "box/slot-art.svg").write_text(
        f'{page}<g id="background"><path d="{whole}" fill="{over}"/><path d="{left}" fill="#1a3326"/></g></svg>', encoding="utf-8")
    art = artwork.load(folder, {**rec.load(folder)["surfaces"][0], "artwork": "box/slot-art.svg", "dieline": {
        "generator": "design-os-brand", "style": "drawn", "size_mm": {"width": 40, "height": 30}, "svg": "box/slot.svg"}})
    return [(f["kind"], f["length_mm"]) for f in edges.check(art, (art.background, art.background), 3)]


def test_a_picture_that_stops_on_the_cut_while_another_colour_runs_on(box):
    """The flood behind it bled, so this used to pass. A crooked cut would show a sliver of the flood."""
    (kind, length), = two_colours(box, 8, "#dd9933")
    assert kind == "bleed" and length == pytest.approx(12, abs=0.5)


def test_one_colour_on_both_sides_of_the_cut_is_a_bleed(box):
    assert two_colours(box, 8, "#1a3326") == []


def test_the_two_sides_of_a_narrow_slot_share_their_bleed(box):
    assert two_colours(box, 2, "#dd9933") == []
