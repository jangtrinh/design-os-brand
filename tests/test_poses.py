"""A pack folded from its own dieline: it closes, it says when it does not, and the picture shows the print where it is."""
import json
import re

import pytest

from design_os_brand import artwork, cli, dieline, fold, pictures, poses, printfile, proof, record as rec, validation
from shipped import BOX, copy

WIDE, DEEP, HIGH = 40, 20, 30


def lines(group, rows):
    return f'<g id="{group}">' + "".join(f'<line x1="{a}" y1="{b}" x2="{c}" y2="{d}"/>' for a, b, c, d in rows) + "</g>"


def tube(glue=10, back=WIDE):
    """A sleeve: front with a window, right, back, left, glue flap. Its back can be made too narrow on purpose."""
    x = [0, WIDE, WIDE + DEEP, WIDE + DEEP + back, 2 * DEEP + WIDE + back, 2 * DEEP + WIDE + back + glue]
    cuts = [(x[0], 0, x[-1], 0), (x[-1], 0, x[-1], HIGH), (x[-1], HIGH, x[0], HIGH), (x[0], HIGH, x[0], 0),
            (10, 10, 30, 10), (30, 10, 30, 20), (30, 20, 10, 20), (10, 20, 10, 10)]
    names = {"front": 5, "hole-window": 20, "right": x[1] + 5, "back": x[2] + 5, "left": x[3] + 5, "glue": x[4] + 5}
    marks = "".join(f'<circle id="{n}" cx="{cx}" cy="15"/>' for n, cx in names.items())
    page = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {0} {1}">'.format(x[-1], HIGH)
    art = f'{page}<g id="background"><path d="M0 0H{x[-1]}V{HIGH}H0Z" fill="#112233"/></g></svg>'
    return x[-1], f'{page}{lines("CUT", cuts)}{lines("CREASE", [(v, 0, v, HIGH) for v in x[1:5]])}<g id="NAMES">{marks}</g></svg>', art


SLEEVE = {"surface": "sleeve", "root": "front", "at": [0, 0, HIGH], "across": [1, 0, 0], "down": [0, 0, -1],
          "folds": {"right": 90, "back": 90, "left": 90, "glue": 90}}
SHUT = {"name": "shut", "packs": [SLEEVE], "glued": [["sleeve:glue", "sleeve:front"]]}


def put(brand, **shape):
    wide, cut, art = tube(**shape)
    (brand / "box/sleeve.svg").write_text(cut, encoding="utf-8")
    (brand / "box/sleeve-art.svg").write_text(art, encoding="utf-8")
    data = rec.load(brand)
    data["surfaces"][0].update(id="sleeve", artwork="box/sleeve-art.svg",
                               dieline={"generator": "design-os-brand", "style": "drawn", "size_mm": {"width": wide, "height": HIGH}, "svg": "box/sleeve.svg"})
    rec.save(brand, data)
    return poses.Stage(brand)


@pytest.fixture
def sleeve(brand):
    return put(brand)


def corner(stage, pack, panel):
    placed = fold.fold(stage.box("sleeve"), pack)[panel]
    left, top = placed.area.bounds[:2]
    return [round(v, 6) + 0 for v in placed.at(left, top)]


def test_a_hole_is_cut_out_of_its_panel_and_is_not_a_panel(sleeve):
    box = sleeve.box("sleeve")
    assert set(box.panels) == {"front", "right", "back", "left", "glue"} and box.glue == ["glue"]
    assert box.panels["front"].area == WIDE * HIGH - 200


def test_each_panel_goes_where_the_creases_send_it(sleeve):
    assert corner(sleeve, SLEEVE, "right") == [WIDE, 0, HIGH]
    assert corner(sleeve, SLEEVE, "back") == [WIDE, DEEP, HIGH]
    assert corner(sleeve, SLEEVE, "left") == [0, DEEP, HIGH]
    assert corner(sleeve, SLEEVE, "glue") == [0, 0, HIGH]
    assert fold.fold(sleeve.box("sleeve"), SLEEVE)["back"].printed == pytest.approx((0, 1, 0))


def test_the_same_pack_comes_out_from_any_first_panel(sleeve):
    other = {**SLEEVE, "root": "back", "at": [WIDE, DEEP, HIGH], "across": [-1, 0, 0], "folds": {"right": 90, "front": 90, "left": 90, "glue": 90}}
    assert corner(sleeve, other, "front") == [0, 0, HIGH]


def test_a_sound_blank_closes(sleeve):
    assert sleeve.findings(SHUT) == []


@pytest.mark.parametrize("change, kind", [({"back": 36}, "glue-misses"), ({"back": 43}, "glue-misses")])
def test_a_blank_with_one_wrong_panel_is_found(brand, change, kind):
    found = put(brand, **change).findings(SHUT)
    assert kind in {f["kind"] for f in found} and all(f["pose"] == "shut" for f in found)


def test_a_wrong_angle_is_found(sleeve):
    found = sleeve.findings({**SHUT, "packs": [{**SLEEVE, "folds": {**SLEEVE["folds"], "left": 60}}]})
    assert {f["kind"] for f in found} == {"glue-misses"}


def test_two_packs_that_run_into_each_other_are_found_and_a_named_pair_may(sleeve):
    inner = {**SLEEVE, "id": "inner", "at": [25, 10, HIGH + 7]}
    pose = {"name": "in", "packs": [SLEEVE, inner]}
    found = sleeve.findings(pose)
    assert ("sleeve:right", "inner:front") in {(f["panel"], f["other"]) for f in found if f["kind"] == "fold-crossing"}
    every = [[f["panel"], f["other"]] for f in found]
    assert sleeve.findings({**pose, "through": every}) == [] and len(sleeve.findings({**pose, "through": every[1:]})) == 1


def test_a_flap_that_only_touches_or_sinks_in_by_a_board_is_fine(sleeve):
    near = {**SLEEVE, "id": "near", "at": [WIDE - 0.4, 3, HIGH], "folds": {}}
    assert [f for f in sleeve.findings({"name": "n", "packs": [SLEEVE, near]}) if f["other"] == "near:front"] == []


@pytest.mark.parametrize("change, words", [
    ({"root": "lid"}, "has no panel lid"),
    ({"folds": {"roof": 90}}, "has no panel roof"),
    ({"across": [2, 0, 0]}, "square to each other"),
    ({"colour": "red"}, "look at colour"),
])
def test_a_pack_that_cannot_be_folded_says_why(sleeve, change, words):
    with pytest.raises((poses.PoseError, fold.FoldError), match=words):
        sleeve.fold({"name": "open", "packs": [{**SLEEVE, **change}]})


def test_a_second_piece_on_the_sheet_needs_its_own_entry(tmp_path):
    square = lambda x: [(x, 0, x + 10, 0), (x + 10, 0, x + 10, 10), (x + 10, 10, x, 10), (x, 10, x, 0)]
    text = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 30 10">{lines("CUT", square(0) + square(20))}'
            '<g id="NAMES"><circle id="cap" cx="5" cy="5"/><circle id="stem" cx="25" cy="5"/></g></svg>')
    (tmp_path / "d.svg").write_text(text)
    box = dieline.read(tmp_path / "d.svg", "drawn", {"width": 30, "height": 10})
    pack = {"surface": "button", "root": "cap", "at": [0, 0, 0], "across": [1, 0, 0], "down": [0, 0, -1]}
    assert set(fold.fold(box, pack)) == {"cap"}
    with pytest.raises(fold.FoldError, match="stem does not hang on cap"):
        fold.fold(box, {**pack, "folds": {"stem": 90}})


def test_a_row_of_small_cuts_folds_like_a_crease_and_stays_its_own_line(tmp_path):
    text = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 10">{lines("CUT", [(0, 0, 20, 0), (20, 0, 20, 10), (20, 10, 0, 10), (0, 10, 0, 0)])}'
            f'{lines("PERF", [(10, 0, 10, 10)])}<g id="NAMES"><circle id="a" cx="5" cy="5"/><circle id="b" cx="15" cy="5"/></g></svg>')
    (tmp_path / "d.svg").write_text(text)
    box = dieline.read(tmp_path / "d.svg", "drawn", {"width": 20, "height": 10})
    placed = fold.fold(box, {"surface": "strip", "root": "a", "at": [0, 0, 0], "across": [1, 0, 0], "down": [0, 1, 0], "folds": {"b": 90}})
    assert box.folds.is_empty and round(box.tears.length) == 10 and placed["b"].at(20, 0) == pytest.approx((10, 0, 10))


def drawn(stage, **pose):
    return poses.view(stage, {"name": "p", "packs": [SLEEVE], **pose})


def test_the_print_shows_outside_and_bare_board_inside(sleeve):
    body = drawn(sleeve)[1]
    assert body.count("#art-sleeve") == 3 and body.count(poses.BOARD) == 2


def test_the_window_stays_open_and_what_is_behind_it_is_drawn_first(sleeve):
    defs, body, _ = drawn(sleeve, turn=0, tilt=0)
    assert re.search(r'<clipPath id="clip-sleeve-front"><path d="M[^M]+M[^"]+" clip-rule="evenodd"', defs)
    assert body.index(poses.BOARD) < body.index("#clip-sleeve-front")


def test_a_shape_inside_is_hidden_by_the_front_and_stands_before_the_back(sleeve):
    pouch = {"points": [[5, 10, 2], [35, 10, 2], [35, 10, 28], [5, 10, 28]], "fill": "#abcdef"}
    body = drawn(sleeve, turn=0, tilt=0, shapes=[pouch])[1]
    assert body.index(poses.BOARD) < body.index("#abcdef") < body.index("#clip-sleeve-front")
    assert body.rindex("#clip-sleeve-front") < drawn(sleeve, turn=0, tilt=0, shapes=[{**pouch, "layer": 1}])[1].rindex("#abcdef")


def test_a_glued_flap_lies_inside_the_wall(sleeve):
    order = re.findall(r"clip-sleeve-(\w+)\)|(#f3f1ec)", drawn(sleeve, turn=0, tilt=0, glued=SHUT["glued"])[1])
    assert order[-1] == ("front", "")


def test_positions_stand_side_by_side_at_one_scale(sleeve):
    (sleeve.folder / "box/poses.json").write_text(json.dumps({"poses": [SHUT, {**SHUT, "name": "turned", "turn": 212}]}), encoding="utf-8")
    text = poses.sheet(sleeve.folder, "box/poses.json")
    assert text.count("<defs>") == 2 and "p1-clip-sleeve-front" in text and "p2-clip-sleeve-" in text and "scale(" not in text
    assert text.count('id="art-sleeve"') == 1                    # the page holds the artwork once


def test_an_empty_file_is_refused(sleeve):
    (sleeve.folder / "box/poses.json").write_text('{"poses": []}', encoding="utf-8")
    with pytest.raises(poses.PoseError, match="at least one position"):
        poses.sheet(sleeve.folder, "box/poses.json")


def test_the_artwork_check_and_the_proof_use_the_positions(tmp_path):
    brand = copy(BOX, tmp_path)
    stage = put(brand, back=36)
    (brand / "box/poses.json").write_text(json.dumps({"poses": [SHUT]}), encoding="utf-8")
    data = rec.load(brand)
    data["surfaces"][0]["poses"] = "box/poses.json"
    rec.save(brand, data)
    assert rec.problems(data) == []
    assert "glue-misses" in {f["kind"] for f in artwork.check(brand)["findings"]}
    text = proof.build(stage.folder, "sleeve")
    assert "p1-clip-sleeve-front" in text and text.count('id="art"') == 1 and 'id="art-sleeve"' not in text


def test_a_broken_positions_file_is_a_message_and_not_a_crash(tmp_path, capsys):
    brand = copy(BOX, tmp_path)
    put(brand)
    data = rec.load(brand)
    data["surfaces"][0]["poses"] = "box/poses.json"
    rec.save(brand, data)
    for text, words in (("{", "not valid JSON"), (json.dumps({"poses": [{**SHUT, "packs": [{**SLEEVE, "root": "lid"}]}]}), "has no panel lid")):
        (brand / "box/poses.json").write_text(text, encoding="utf-8")
        assert cli.main(["-C", str(brand), "artwork"]) != 0
        assert words in capsys.readouterr().err
        assert any(words in line for line in validation._check("artwork")(brand))


def test_every_line_ink_of_the_print_file_is_known_to_look():
    assert pictures.LINE_INKS == {title for title, *_ in printfile.LINES.values()} and "Perforation" in pictures.LINE_INKS
