"""Validate on a brand built from an example: it passes, and one broken input for each check gives a line from that check and no other."""
import json
import shutil

import pytest

from design_os_brand import assemble, checks, compose, gates, kit, profiles, record as rec, validation
from fontmaker import make
from shipped import FOLDERS, LABEL, change, copy, needs_press, surface_of

pytestmark = needs_press


@pytest.fixture(scope="session")
def finished(tmp_path_factory):
    room = tmp_path_factory.mktemp("finished")
    source = copy(LABEL, room / "source")
    lines, good = assemble.build(assemble.spec_of(source, "unused"), source, room / "brand")
    assert good, lines
    return room / "brand"


@pytest.fixture
def brand(finished, tmp_path):
    return shutil.copytree(finished, tmp_path / "brand")


def test_a_finished_brand_passes_and_says_what_an_owner_still_owes(brand):
    result, wanted = validation.judge(brand), list(gates.used(rec.load(brand)))
    untold = result.pop("open")
    assert wanted[:6] == list(gates.GATES) and result == {"problems": [], "not_judged": [], "waiting": wanted}
    assert all(": not verified: " in line for line in untold) and any("goods: not verified: " in line for line in untold)
    assert validation.words({**result, "open": []}) == f"ok\nwaiting for the owner: {', '.join(wanted)}"


def test_artwork_without_a_layout_passes_while_its_files_are_current(brand):
    without_a_layout(brand)
    assert validation.judge(brand)["problems"] == []


def record(brand):
    change(brand, rec.FILE, lambda d: d["surfaces"][0].pop("process"))


def files(brand):
    (brand / rec.load(brand)["mark"]["master"]).unlink()


def approvals(brand):
    gates.approve(brand, "foundation", rec.load(brand)["identity"]["owners"][0], "Đúng rồi")
    change(brand, rec.FILE, lambda d: d["foundation"].update(promise="Another promise"))


def mark(brand):
    change(brand, rec.FILE, lambda d: d["surfaces"][0].update(mark_width_mm=8))


def mark_with_a_picture(brand):
    path = brand / rec.load(brand)["mark"]["master"]
    path.write_text(path.read_text(encoding="utf-8").replace("</svg>", '<image href="x.png"/></svg>'), encoding="utf-8")


def second_form(brand, text):
    (brand / "mark/seal.svg").write_text(text, encoding="utf-8")
    change(brand, rec.FILE, lambda d: d["mark"].update(forms=[{"id": "seal", "file": "mark/seal.svg", "use": "a stamp"}]))


def missing_form(brand):
    second_form(brand, "<svg/>")
    (brand / "mark/seal.svg").unlink()


def broken_form_that_no_surface_uses(brand):
    second_form(brand, "not a drawing")


def empty_form_that_no_surface_uses(brand):
    second_form(brand, '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10"></svg>')


def colour(brand):
    role = rec.load(brand)["colours"][0]["role"]
    change(brand, rec.FILE, lambda d: d["pairs"].append({"front": role, "back": role, "use": "text"}))


def colour_without_the_profile(brand):
    change(brand, rec.FILE, lambda d: d["surfaces"][0]["press"].update(profile_sha256="0" * 64))


def letters(brand):
    face = rec.load(brand)["type"][-1]
    make(brand / face["file"], letters="abc")


def broken_font(brand):
    (brand / rec.load(brand)["type"][-1]["file"]).write_bytes(b"not a font")


def artwork_current(brand):
    change(brand, surface_of(brand)["layout"], lambda d: d["items"][0].update(x=d["items"][0]["x"] + 1))


def unknown_field(brand):
    change(brand, surface_of(brand)["layout"], lambda d: d["items"][0].update(colour_of_the_sky="blue"))


def missing_flood_colour(brand):
    change(brand, surface_of(brand)["layout"], lambda d: d.update(floods=[{"panels": ["front"]}]))


def broken_layout(brand):
    (brand / surface_of(brand)["layout"]).write_text("{", encoding="utf-8")


def kit_without_a_place(brand):
    change(brand, rec.FILE, lambda d: d.update(places={"seen_in": [{"id": "film", "kind": "list", "file": "film.json"}]}))
    (brand / "film.json").write_text('{"0:04": ["mark/master"]}', encoding="utf-8")


def launch_picture_not_made(brand):
    (brand / "launch.json").write_text(json.dumps({"facts": [], "pictures": [
        {"file": "story.png", "for": "a Story", "size": {"limit": "instagram-story-ad"}, "words": ["Tea"], "shows": ["mark/master"]}]}), encoding="utf-8")
    (brand / "film.json").write_text('{"0:04": ["mark/master"]}', encoding="utf-8")
    change(brand, rec.FILE, lambda d: d.update(launch="launch.json", places={"seen_in": [{"id": "film", "kind": "list", "file": "film.json"}], "left_out": [
        {"part": part, "why": "shown later"} for part in kit.parts(d) if part != "mark/master"]}))


def goods_line_too_thin(brand):
    (brand / "back.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 9 9"><path d="M1 1H8V1.1H1Z" fill="{}"/></svg>'.format(
        compose.hex_of(rec.load(brand)["colours"][0]["srgb"])), encoding="utf-8")
    (brand / "film.json").write_text('{"0:04": ["mark/master"]}', encoding="utf-8")
    change(brand, rec.FILE, lambda d: d.update(goods=[{"id": "shirt", "object": "A shirt", "kind": "shirt", "use": "Worn at work", "colour": d["colours"][1]["role"], "prints": [
        {"id": "back", "file": "back.svg", "face": "back", "process": "screen-print", "width_mm": 9, "at": [0, 60], "colours": [d["colours"][0]["role"]], "where": "Back"}]}]))
    change(brand, rec.FILE, lambda d: d.update(places={"seen_in": [{"id": "film", "kind": "list", "file": "film.json"}], "left_out": [
        {"part": part, "why": "shown later"} for part in kit.parts(d) if part != "mark/master"]}))


def page_without_a_still_version(brand):
    (brand / "page.html").write_text("<style>a{transition: color .2s}</style><p data-part='mark/master'>Tea</p>", encoding="utf-8")
    change(brand, rec.FILE, lambda d: d.update(motion={"move": "It opens", "from": "The mark", "times": {"small_ms": 100, "large_ms": 400}, "ease": [0, 0, 1, 1], "still": ["Words"], "without": "Open"}))
    change(brand, rec.FILE, lambda d: d.update(places={"seen_in": [{"id": "page", "kind": "page", "file": "page.html"}], "left_out": [
        {"part": part, "why": "shown later"} for part in kit.parts(d) if part != "mark/master"]}))


def tokens(brand):
    (brand / "tokens/brand.tokens.json").write_text("{}", encoding="utf-8")


def artwork(brand):
    change(brand, surface_of(brand)["layout"], lambda d: next(i for i in d["items"] if i["kind"] == "text").update(x=0.2))
    compose.write(brand, surface_of(brand)["id"])


def proof_current(brand):
    with open(brand / f"proof/{surface_of(brand)['id']}.svg", "a", encoding="utf-8") as sheet:
        sheet.write("\n")


def print_current(brand):
    with open(brand / f"print/{surface_of(brand)['id']}-draft.pdf", "ab") as file:
        file.write(b"\n")


def without_a_layout(brand):
    change(brand, rec.FILE, lambda d: d["surfaces"][0].pop("layout"))


def proof_of_artwork_without_a_layout(brand):
    without_a_layout(brand)
    proof_current(brand)


def print_of_artwork_without_a_layout(brand):
    without_a_layout(brand)
    print_current(brand)


FAULTS = [("record", record), ("files", files), ("files", missing_form), ("approvals", approvals), ("mark", mark),
          ("mark", mark_with_a_picture), ("mark", broken_form_that_no_surface_uses), ("mark", empty_form_that_no_surface_uses), ("colour", colour),
          ("colour", colour_without_the_profile), ("type", letters), ("type", broken_font), ("artwork-current", artwork_current),
          ("artwork-current", unknown_field), ("artwork-current", missing_flood_colour), ("artwork-current", broken_layout),
          ("tokens", tokens), ("artwork", artwork), ("kit", kit_without_a_place), ("goods", goods_line_too_thin), ("launch", launch_picture_not_made), ("motion", page_without_a_still_version),
          ("proof-current", proof_current), ("print-current", print_current),
          ("proof-current", proof_of_artwork_without_a_layout), ("print-current", print_of_artwork_without_a_layout)]


@pytest.mark.parametrize("name, fault", FAULTS, ids=[fault.__name__ for _, fault in FAULTS])
def test_one_broken_input_is_named_by_its_own_check_only(brand, name, fault):
    fault(brand)
    result = validation.judge(brand)
    assert result["problems"] and {line.split(": ")[0] for line in result["problems"]} == {name}, result["problems"]
    stage = next(n for n, stage in enumerate(validation.STAGES) if name in stage)
    assert result["not_judged"] == [later for stage in validation.STAGES[stage + 1:] for later in stage]


def test_every_check_has_a_broken_input_here():
    assert {name for name, _ in FAULTS} == set(validation.NAMES)


@pytest.mark.parametrize("fault", [missing_form, broken_form_that_no_surface_uses, empty_form_that_no_surface_uses])
def test_a_faulty_form_is_named(brand, fault):
    fault(brand)
    line, = validation.judge(brand)["problems"]
    assert "/mark/forms/seal: " in line


def test_a_final_print_file_without_an_approval_must_not_leave(brand):
    ident = surface_of(brand)["id"]
    shutil.copyfile(brand / f"print/{ident}-draft.pdf", brand / f"print/{ident}.pdf")
    line, = validation.judge(brand)["problems"]
    assert line.startswith(f"print-current: {ident}.pdf: must not leave")


def test_validate_changes_nothing(brand):
    def state():
        return {p: (p.stat().st_mtime_ns, p.stat().st_size) for p in brand.rglob("*")}
    before = state()
    validation.judge(brand)
    assert state() == before


@pytest.mark.parametrize("folder", FOLDERS, ids=lambda folder: folder.name)
def test_the_files_shipped_with_an_example_are_current(folder):
    if not all(profiles.by_hash(s["press"]["profile_sha256"]) for s in rec.load(folder)["surfaces"] if "press" in s):
        pytest.skip("needs the exact press profile named in the record")
    assert validation.judge(folder)["problems"] == []


def test_a_line_about_a_film_names_the_film(tmp_path, monkeypatch):
    folder = copy(LABEL, tmp_path)
    found = [{"kind": "old-film", "where": f"film/{name}.mp4", "advice": "make it again"} for name in ("a", "a-tall")]
    monkeypatch.setitem(checks.RUN, "motion", lambda _: {"ok": False, "findings": found, "told": []})
    assert list(validation._check("motion")(folder)) == ["motion: film/a.mp4: old-film, make it again", "motion: film/a-tall.mp4: old-film, make it again"]
