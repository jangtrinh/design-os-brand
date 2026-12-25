"""A film from one table: it holds what the table says, it is called old when something it shows changes, and a wrong table says what to change."""
import json
import shutil
import subprocess
import sys

import pytest
from PIL import Image

from design_os_brand import kit, motion_check, record as rec
from shipped import ROOT
from test_motion import breaks, cut, held, moving, tool  # noqa: F401

sys.path.insert(0, str(ROOT / "studio"))
import film  # noqa: E402

FONT = ROOT / "fonts/ngay-ngan/ttf/NgayNgan-Regular.ttf"


@pytest.fixture
def filmed(moving, edit):  # noqa: F811
    """The moving brand with two pictures, one of them made by AI, and the table of a short film."""
    (moving / "film").mkdir()
    for name, colour in (("sky", "#d8e4ee"), ("hand", "#efe4d6")):
        Image.new("RGB", (640, 360), colour).save(moving / f"film/{name}.jpg")
    edit(moving, lambda d: (d.update(pictures=[{"id": "sky", "file": "film/sky.jpg", "shows": "place", "made": "camera"},
                                               {"id": "hand", "file": "film/hand.jpg", "shows": "person", "made": "ai", "allowed_by": "nobody real", "label": "Picture made with AI"}]),
                            d["motion"].update(films=[{"id": "film", "file": "film/film.mp4"}])))
    for face in rec.load(moving)["type"]:
        (moving / face["file"]).parent.mkdir(exist_ok=True)
        (moving / face["file"]).write_bytes(FONT.read_bytes())
    put(moving)
    return moving


SHOTS = [{"picture": "film/sky.jpg", "seconds": 1.2, "words": ["Trà lên đèo"], "shows": ["surfaces/tea-box"]}, {"picture": "film/hand.jpg", "seconds": 1, "layout": "beside", "share": 0.5}]


def put(folder, shots=SHOTS, **more):
    (folder / "film/film.json").write_text(json.dumps({"size": [320, 180], "ground": "paper", "ink": "ink", "shots": shots, **more}), encoding="utf-8")


def run(monkeypatch, folder, *more):
    monkeypatch.setattr(sys, "argv", ["film.py", str(folder), *more])
    film.main()


def test_the_film_holds_every_shot_and_tells_the_kit_what_people_see(filmed, monkeypatch, edit, capsys):
    run(monkeypatch, filmed)
    probe = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=width,height:format=duration", "-of", "csv=p=0", str(filmed / "film/film.mp4")], capture_output=True, text=True).stdout
    assert probe.startswith("320,180") and float(probe.split()[-1]) == pytest.approx(2.2, abs=0.05) and not (filmed / "film/film-tall.mp4").exists()
    seen = json.loads((filmed / "film/seen.json").read_text(encoding="utf-8"))
    assert seen == {"film/film.mp4 0:00 Trà lên đèo": ["pictures/sky", "surfaces/tea-box"], "film/film.mp4 0:01 no words": ["pictures/hand"]}
    edit(filmed, lambda d: d.update(places={"seen_in": [{"id": "film", "kind": "list", "file": "film/seen.json"}]}))
    assert "film/film.mp4" in kit.needed(filmed, rec.load(filmed)) and "3 words" in capsys.readouterr().out
    assert [one["kind"] for one in motion_check.check(filmed)["findings"]] == []


@pytest.mark.parametrize("spoil", [
    lambda folder, edit: put(folder, [{**SHOTS[0], "words": ["Tea"]}, SHOTS[1]]),
    lambda folder, edit: Image.new("RGB", (640, 360), "#aa3322").save(folder / "film/sky.jpg"),
    lambda folder, edit: edit(folder, lambda d: d["colours"][0].update(srgb=[0.3, 0, 0])),
    lambda folder, edit: edit(folder, lambda d: d["pictures"][1].update(label="Made with AI")),
    lambda folder, edit: (folder / "film/hand.jpg").unlink(),
])
def test_a_film_is_old_when_something_it_shows_has_changed(filmed, monkeypatch, edit, spoil):
    run(monkeypatch, filmed)
    spoil(filmed, edit)
    assert "old-film" in [one["kind"] for one in motion_check.check(filmed)["findings"]]


def test_a_film_that_nobody_made_names_the_tool(filmed):
    found = motion_check.check(filmed)["findings"]
    assert [one["kind"] for one in found] == ["not-made"] and "studio/film.py" in found[0]["advice"]


def test_the_words_of_an_ai_picture_stand_on_its_shot(filmed):
    plan = json.loads((filmed / "film/film.json").read_text(encoding="utf-8"))
    with_words = film.Shot(filmed, plan, SHOTS[1], (320, 180))
    said = with_words.at_time(0)                                 # from the first frame, not after a move
    assert said.tobytes() != with_words.bare(0).tobytes() and film.Shot(filmed, plan, {**SHOTS[1], "picture": "film/sky.jpg"}, (320, 180)).words == []


def test_words_stand_still_once_they_have_arrived(filmed):
    shot = film.Shot(filmed, json.loads((filmed / "film/film.json").read_text(encoding="utf-8")), {**SHOTS[0], "seconds": 9, "from": [0, 0, 1], "to": [0, 0, 1]}, (320, 180))
    assert shot.at_time(shot.settled).tobytes() == shot.at_time(8.9).tobytes() != shot.at_time(0).tobytes()


@pytest.mark.parametrize("change, says", [
    ({"shots": [{**SHOTS[0], "word": ["Tea"]}]}, "shot 1: word"),
    ({"shots": [SHOTS[0], {"picture": "film/sky.jpg"}]}, "shot 2: needs `mark`, or `picture` and `seconds`"),
    ({"shots": [{**SHOTS[0], "from": [0.2, 0, 0.9]}]}, "runs over the edge"),
    ({"shots": [{**SHOTS[0], "picture": "film/none.jpg"}]}, "none.jpg"),
    ({"music": "film/song.mp3"}, "music_from"),
    ({"musik": "film/song.mp3"}, "the table: musik is not a key"),
])
def test_a_wrong_table_says_what_to_change(filmed, monkeypatch, change, says):
    put(filmed, **{"shots": SHOTS, **change})
    done = subprocess.run([sys.executable, str(ROOT / "studio/film.py"), str(filmed)], capture_output=True, text=True)
    assert done.returncode == 1 and done.stderr.startswith("cannot run: ") and says in done.stderr and "Traceback" not in done.stderr


def test_a_new_shot_opens_and_does_not_slide(filmed, edit):
    """A striped picture that slid in would flash; opened in place, each point of the screen changes once."""
    striped = Image.new("RGB", (640, 360), "white")
    for y in range(0, 360, 24):
        striped.paste("#103020", (0, y, 640, y + 12))
    striped.save(filmed / "film/hand.jpg")
    still = {"from": [0, 0, 1], "to": [0, 0, 1]}
    plan = {"ground": "paper", "ink": "ink", "size": [320, 180]}
    shots = [film.Shot(filmed, plan, row, (320, 180)) for row in ({"picture": "film/sky.jpg", "seconds": 1, **still}, {"picture": "film/hand.jpg", "seconds": 2, **still})]
    middle = [film.frame(shots, [0, 1], n).getpixel((160, 100))[1] > 128 for n in range(30, 60)]
    assert sum(a != b for a, b in zip(middle, middle[1:])) <= 1
    left, right = (film.frame(shots, [0, 1], n) for n in (30, 59))
    assert left.getpixel((160, 5)) != right.getpixel((160, 5)) and right.tobytes() == shots[1].at_time(29 / 30).tobytes()


def test_a_falling_line_does_not_cross_the_line_above_it(filmed, edit):
    edit(filmed, lambda d: d["motion"].update(enter={"from": [0, -2]}))
    plan = {"ground": "paper", "ink": "ink", "size": [320, 180]}
    shot = film.Shot(filmed, plan, {"picture": "film/sky.jpg", "seconds": 9, "words": ["mmm mmm"], "share": 0.3, "from": [0, 0, 1], "to": [0, 0, 1]}, (320, 180))
    (first, *_), (_, _, low, size, late) = [shot.words[n] for n in (0, 1)]
    assert low > shot.words[0][2]                                # two lines
    shot.words = [shot.words[1]]
    seen = [shot.at_time(late + shot.slow * share).convert("L").point(lambda v: 255 * (v < 160)).getbbox() for share in (0.45, 0.6, 1)]
    assert all(box[1] >= low - size * 1.0 for box in seen if box) and seen[-1]


@pytest.mark.parametrize("name, mine", [("film/film.mp4", "my own film"), ("film/film-tall.mp4", "my own tall film"), ("film/seen.json", '{"book p. 3": []}')])
def test_a_file_that_the_film_did_not_make_stays(filmed, name, mine):
    put(filmed, tall=[180, 320])
    (filmed / name).write_text(mine, encoding="utf-8")
    before = held(filmed)
    done = tool(filmed, script="film.py")
    assert done.returncode == 1 and name in done.stderr and "did not make" in done.stderr and held(filmed) == before


def test_a_film_is_made_again_over_itself(filmed):
    put(filmed, tall=[180, 320])
    assert tool(filmed, script="film.py").returncode == 0
    assert tool(filmed, script="film.py").returncode == 0
    for _ in range(2):
        assert tool(filmed, "--stills", str(filmed / "stills.png"), script="film.py").returncode == 0


def test_stills_do_not_replace_a_picture_of_the_brand(filmed):
    before = held(filmed)
    done = tool(filmed, "--stills", str(filmed / "film/sky.jpg"), script="film.py")
    assert done.returncode == 1 and "record names" in done.stderr and held(filmed) == before


def test_a_failed_film_leaves_the_old_one(filmed, tmp_path):
    assert tool(filmed, script="film.py").returncode == 0
    before = held(filmed)
    done = tool(filmed, script="film.py", path=breaks(tmp_path))
    assert done.returncode == 1 and "ffmpeg stopped" in done.stderr and "Command '" not in done.stderr and held(filmed) == before


@pytest.mark.parametrize("sizes", [{"size": [321, 181]}, {"tall": [181, 320]}])
def test_an_odd_film_size_is_said_before_anything_is_drawn(filmed, sizes):
    put(filmed, **sizes)
    before = held(filmed)
    done = tool(filmed, script="film.py")
    assert done.returncode == 1 and "even numbers" in done.stderr and held(filmed) == before


@pytest.mark.parametrize("text, says", [
    ("{", "film/film.json is not valid JSON"), ("[]", "film/film.json is not valid JSON"), ('{"ground": "paper", "ink": "ink", "size": [320, 180], "shots": []}', "`shots`"),
    ('{"ground": "paper", "ink": "ink", "size": [320, 180], "shots": ["mark"]}', "shot 1"), ('{"ground": "paper", "ink": "ink", "shots": [{"mark": true}]}', "no `size`"),
])
def test_a_table_that_cannot_be_used_is_a_sentence(filmed, text, says):
    (filmed / "film/film.json").write_text(text, encoding="utf-8")
    done = tool(filmed, script="film.py")
    assert done.returncode == 1 and done.stderr.startswith("cannot run: ") and says in done.stderr


@pytest.mark.parametrize("change, says", [
    ({"seconds": "4"}, "`seconds`"), ({"seconds": 0}, "`seconds`"), ({"tall": {"seconds": 0}}, "`seconds`"), ({"tall": 1}, "`tall`"), ({"words": "Tea"}, "`words`"),
])
def test_a_wrong_value_in_a_shot_is_a_sentence(filmed, change, says):
    put(filmed, [{**SHOTS[0], **change}], tall=[180, 320])
    done = tool(filmed, script="film.py")
    assert done.returncode == 1 and done.stderr.startswith("cannot run: shot 1: ") and says in done.stderr


@pytest.mark.parametrize("text", ["{", "7", '{"shots": [1]}'])
def test_the_check_names_a_film_table_that_cannot_be_read(filmed, monkeypatch, text):
    run(monkeypatch, filmed)
    (filmed / "film/film.json").write_text(text, encoding="utf-8")
    assert [one["kind"] for one in motion_check.check(filmed)["findings"]] in (["table"], ["old-film"])


def test_the_tall_film_is_called_old_like_the_wide_one(filmed, monkeypatch):
    put(filmed, tall=[180, 320])
    run(monkeypatch, filmed)
    assert motion_check.check(filmed)["findings"] == []
    put(filmed, [{**SHOTS[0], "words": ["Tea"]}, SHOTS[1]], tall=[180, 320])
    found = motion_check.check(filmed)["findings"]
    assert [(one["kind"], one["where"]) for one in found] == [("old-film", "film/film.mp4"), ("old-film", "film/film-tall.mp4")]


@pytest.mark.parametrize("shots, more, says", [
    (SHOTS, {"ink": "blue"}, "`ink`: the record has no colour blue"), ([{**SHOTS[0], "ground": "blue"}], {}, "`ground`: the record has no colour blue"),
    ([{"mark": True}], {}, "names no table in motion.mark"),
])
def test_a_name_that_the_record_does_not_have_is_a_sentence(filmed, edit, shots, more, says):
    put(filmed, shots, **more)
    if "motion.mark" in says:
        edit(filmed, lambda d: d["motion"].pop("mark"))
    done = tool(filmed, script="film.py")
    assert done.returncode == 1 and says in done.stderr


def test_a_film_that_somebody_cut_stays_and_so_does_a_list_with_a_line_of_its_own(filmed):
    assert tool(filmed, script="film.py").returncode == 0
    whole = (filmed / "film/film.mp4").read_bytes()
    cut(filmed / "film/film.mp4", "1")
    before = held(filmed)
    done = tool(filmed, script="film.py")
    assert done.returncode == 1 and "film/film.mp4 was changed after this tool made it" in done.stderr and held(filmed) == before
    (filmed / "film/film.mp4").write_bytes(whole)
    seen = filmed / "film/seen.json"
    seen.write_text(json.dumps({**json.loads(seen.read_text(encoding="utf-8")), "film/film.mp4 0:09 my own line": ["mark/master"]}), encoding="utf-8")
    before = held(filmed)
    done = tool(filmed, script="film.py")
    assert done.returncode == 1 and "film/seen.json was changed" in done.stderr and held(filmed) == before


def test_two_films_in_one_folder_have_a_list_each(filmed):
    shutil.copy(filmed / "film/film.json", filmed / "film/short.json")
    assert [tool(filmed, *more, script="film.py").returncode for more in ((), ("film/short.json",), (), ("film/short.json",))] == [0] * 4
    lists = [json.loads((filmed / "film" / name).read_text(encoding="utf-8")) for name in ("seen.json", "short-seen.json")]
    assert all(line.startswith("film/film.mp4 ") for line in lists[0]) and all(line.startswith("film/short.mp4 ") for line in lists[1])


@pytest.mark.parametrize("tile", [0, -1, 2, "wide"])
def test_a_tile_without_a_size_is_named(filmed, tile):
    put(filmed, [{**SHOTS[0], "tile": tile}])
    done = tool(filmed, script="film.py")
    assert done.returncode == 1 and "`tile`" in done.stderr and not (filmed / "film/film.mp4").exists()
