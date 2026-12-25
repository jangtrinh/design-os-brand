"""What an owner and a stranger can see before a pack is drawn, and how a change runs through the whole brand."""
import json
import shutil

import pytest
from PIL import Image

from design_os_brand import cli, dieline, early, record as rec, svg, validation
from shipped import BOX, LABEL, change, copy, first_surface, needs_press, surface_of


def run(folder, *words):
    return cli.main(["-C", str(folder), *words])


def young(folder, *keep):
    """The brand as it is before any artwork: surfaces are planned, nothing is drawn."""
    def strip(data):
        data["surfaces"] = [{k: v for k, v in s.items() if k not in ("dieline", "layout", "artwork", "poses", "label")} for s in data["surfaces"][:2]]
        for part in [p for p in ("mark", "colours", "pairs", "type", "surfaces") if p not in keep]:
            del data[part]
    change(folder, rec.FILE, strip)
    return folder


def test_the_mark_can_be_shown_to_strangers_before_there_is_a_pack(tmp_path, has_rsvg, capsys):
    folder = young(copy(LABEL, tmp_path), "mark", "surfaces")
    assert run(folder, "look", "--out", str(tmp_path / "out")) == 0
    assert sorted(p.name for p in (tmp_path / "out").iterdir()) == ["mark-look.png", "mark-strangers.png"]
    assert run(folder, "mark") == 0, capsys.readouterr().out


def test_the_picture_for_strangers_shows_the_mark_and_nothing_else(tmp_path, has_rsvg):
    folder = young(copy(LABEL, tmp_path), "mark")
    assert run(folder, "look", "--out", str(tmp_path / "out")) == 0
    with Image.open(tmp_path / "out/mark-strangers.png") as seen:
        tones = seen.convert("RGB").getcolors(1 << 24)
    assert max(max(tone) - min(tone) for _, tone in tones) < 12


@needs_press
def test_each_colour_stands_beside_itself_after_printing(tmp_path, has_rsvg):
    folder = young(copy(BOX, tmp_path), "colours", "pairs", "type", "surfaces")
    assert run(folder, "look", "--out", str(tmp_path / "out")) == 0
    first = rec.load(folder)["colours"][0]["srgb"]
    with Image.open(tmp_path / "out/colours-look.png") as seen:
        screen, printed = (seen.convert("RGB").getpixel((x, 200)) for x in (200, 500))
    assert screen == tuple(round(v * 255) for v in first) and max(abs(a - b) for a, b in zip(screen, printed)) < 30


def test_a_colour_without_a_press_is_not_shown_as_measured(tmp_path):
    folder = young(copy(BOX, tmp_path), "colours", "pairs", "surfaces")
    change(folder, rec.FILE, lambda d: [s.pop("press", None) for s in d["surfaces"]])
    assert run(folder, "look", "--out", str(tmp_path / "out")) == 0
    with Image.open(tmp_path / "out/colours-look.png") as seen:
        assert seen.convert("RGB").getpixel((500, 130)) == (255, 255, 255)


def test_an_empty_record_says_what_to_write(tmp_path, capsys):
    words = ["init", "--name", "Mây", "--language", "vi", "--category", "Trà", "--offer", "Trà xanh", "--owner", "Lan"]
    assert run(tmp_path / "new", *words) == 0
    assert run(tmp_path / "new", "look", "--out", str(tmp_path / "out")) == 2 and "`mark` or `colours`" in capsys.readouterr().err
    assert run(tmp_path / "new", "status") == 0
    said = capsys.readouterr().out
    assert "`foundation`: audience, promise, proof, character, refuses" in said and "approve foundation" not in said


@needs_press
def test_one_command_carries_a_change_through(tmp_path, capsys):
    folder = copy(LABEL, tmp_path)
    change(folder, rec.FILE, first_surface)
    assert run(folder, "rebuild") == 0, capsys.readouterr().out
    before = (folder / "proof" / f"{surface_of(folder)['id']}.svg").read_bytes()
    change(folder, surface_of(folder)["layout"], lambda plan: plan["items"][1].update(size_mm=plan["items"][1]["size_mm"] * 0.97) if "size_mm" in plan["items"][1] else plan["items"][0].update(x=plan["items"][0]["x"] + 0.2))
    assert any("artwork-current" in line for line in validation.judge(folder)["problems"])
    assert run(folder, "rebuild") == 0, capsys.readouterr().out
    assert validation.judge(folder)["problems"] == [] and (folder / "proof" / f"{surface_of(folder)['id']}.svg").read_bytes() != before


@needs_press
def test_a_change_that_breaks_a_check_stops_before_the_proof(tmp_path, capsys):
    folder = copy(LABEL, tmp_path)
    change(folder, rec.FILE, first_surface)
    shutil.rmtree(folder / "proof"), shutil.rmtree(folder / "print")
    change(folder, surface_of(folder)["layout"], lambda plan: plan["items"][3].update(x=0.5))
    assert run(folder, "rebuild") == 1
    said = capsys.readouterr().out
    assert "safe-area" in said and "stopped here" in said and not (folder / "proof").exists() and not (folder / "print").exists()


def test_box_names_every_panel_with_its_size_and_leaves_a_drawn_form_alone(tmp_path, capsys):
    folder = copy(BOX, tmp_path)
    surface = next(s for s in rec.load(folder)["surfaces"] if s["dieline"]["style"] == dieline.DRAWN)
    before = (folder / surface["dieline"]["svg"]).read_bytes()
    assert run(folder, "--json", "box", "--surface", surface["id"]) == 0
    made, = json.loads(capsys.readouterr().out)
    known = dieline.read(folder / surface["dieline"]["svg"], dieline.DRAWN, surface["dieline"]["size_mm"]).panels
    assert made["file"] is None and set(made["panels"]) == set(known) and (folder / surface["dieline"]["svg"]).read_bytes() == before
    left, top, right, bottom = known[next(iter(known))].bounds
    assert made["panels"][next(iter(known))] == pytest.approx([right - left, bottom - top, left, top], abs=0.01)


def test_a_name_becomes_shapes_without_a_font(tmp_path, capsys):
    folder = copy(LABEL, tmp_path)
    words = ["outline", "Vách Ong", "--font", rec.load(folder)["type"][0]["file"], "--out", "mark/start.svg"]
    assert run(folder, *words) == 0
    shape, = svg.read(folder / "mark/start.svg").shapes
    assert shape.area.area > 0 and "<text" not in (folder / "mark/start.svg").read_text(encoding="utf-8")
    assert run(folder, *words) == 2 and "already exists" in capsys.readouterr().err


@needs_press
def test_a_planned_surface_does_not_stop_the_others_and_is_never_a_pass(tmp_path, capsys):
    """The guide says that the dieline can wait. This used to end in a traceback."""
    folder = copy(LABEL, tmp_path)

    def plan(data):
        first_surface(data)
        data["surfaces"] = [data["surfaces"][0], {k: data["surfaces"][0][k] for k in ("object", "material", "process", "mark_width_mm", "press")} | {"id": "seal"}]
    change(folder, rec.FILE, plan)
    assert run(folder, "check") == 0
    assert "not verified: seal, no dieline and no artwork yet" in capsys.readouterr().out
    assert run(folder, "rebuild") == 0
    assert validation.judge(folder)["problems"] == ["artwork: seal: no dieline and no artwork yet"]


@needs_press
def test_artwork_that_is_named_and_not_made_yet_is_told(tmp_path, capsys):
    folder = copy(LABEL, tmp_path)
    second = rec.load(folder)["surfaces"][1]
    change(folder, rec.FILE, lambda d: (first_surface(d), d["surfaces"].append(second)))
    (folder / second["artwork"]).unlink()
    assert run(folder, "check") == 0
    assert f"not verified: {second['id']}, no file {second['artwork']} yet" in capsys.readouterr().out
    assert run(folder, "proof", "--surface", second["id"]) == 2 and "`compose` makes the artwork" in capsys.readouterr().err


def test_ideas_for_a_mark_are_shown_before_one_is_chosen(tmp_path, has_rsvg, capsys):
    folder = young(copy(LABEL, tmp_path))
    master = next((folder / "mark").glob("*.svg"))
    shutil.copy(master, folder / "mark/other.svg")
    words = ["look", "--idea", f"mark/{master.name}", "--idea", "mark/other.svg", "--out", str(tmp_path / "out")]
    assert run(folder, *words) == 0
    assert sorted(p.name for p in (tmp_path / "out").iterdir()) == sorted(["ideas-look.png", f"{master.stem}-strangers.png", "other-strangers.png"])
    (folder / "more").mkdir()
    shutil.copy(master, folder / "more/other.svg")
    assert run(folder, *words, "--idea", "more/other.svg") == 2 and "same file name" in capsys.readouterr().err


@needs_press
def test_packs_stand_side_by_side_at_one_scale(tmp_path, has_rsvg):
    folder = copy(BOX, tmp_path)

    def two(data):
        data["surfaces"] = [next(s for s in data["surfaces"] if s["dieline"]["style"] == "tuck-box")]
        data["surfaces"].append({**data["surfaces"][0], "id": "twin"})
    change(folder, rec.FILE, two)
    with Image.open(early.packs(folder, tmp_path / "out")) as seen:
        shot = seen.convert("L").point(lambda v: 255 if v < 250 else 0)
    left, right = (shot.crop((x, 0, x + shot.width // 2, shot.height)).getbbox() for x in (0, shot.width // 2))
    assert left and right
    change(folder, rec.FILE, lambda d: d["surfaces"].pop())
    assert early.packs(folder, tmp_path / "one") is None and early.packs(folder, tmp_path / "one", least=1).is_file()


@needs_press
def test_a_word_the_brand_refuses_does_not_hold_back_the_proof_and_the_print_file(tmp_path, capsys):
    folder = copy(LABEL, tmp_path)
    ident, pair = surface_of(folder)["id"], {"instead_of": "Buy", "say": "Open", "why": "calm"}
    layout = json.loads((folder / surface_of(folder)["layout"]).read_text(encoding="utf-8"))
    word = next(line for item in layout["items"] for line in item.get("lines", []) if isinstance(line, str))
    change(folder, rec.FILE, lambda d: (first_surface(d), d.update(voice={"manner": ["Short"], "never": [word], "pairs": [pair] * 3})))
    shutil.rmtree(folder / "print")
    assert run(folder, "rebuild") == 1
    assert "refused-words" in capsys.readouterr().out and (folder / "proof" / f"{ident}.svg").is_file() and list((folder / "print").glob(f"{ident}*.pdf"))
    change(folder, rec.FILE, lambda d: d["voice"].update(never=["cheap"]))
    assert run(folder, "rebuild") == 0 and "not verified: nobody has written yet in `places`" not in capsys.readouterr().err
    assert validation.judge(folder)["problems"] == []
