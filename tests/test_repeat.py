"""A pattern fills its room with tiles in a launch picture and in a film; everything else is shown once."""
import json

import pytest
from PIL import Image

from design_os_brand import record as rec
from test_film import film, filmed, put, run  # noqa: F401
from test_launch import make, ready, rows, studio  # noqa: F401
from test_motion import moving  # noqa: F401

DOT = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 20"><rect x="5" y="5" width="10" height="10" fill="#1a3326"/></svg>'


def dots(shot, row):
    """How many dark runs one row of pixels crosses."""
    line = [shot.getpixel((x, row))[1] < 128 for x in range(shot.width)]
    return sum(b and not a for a, b in zip([False, *line], line))


def pattern(folder, edit, kind="pattern"):
    (folder / "dot.svg").write_text(DOT, encoding="utf-8")
    edit(folder, lambda d: d.update(drawings=[{"id": "dot", "file": "dot.svg", "kind": kind, "job": "Marks the tea", "used_on": ["tea-box"]}]))


@pytest.mark.parametrize("tile, across", [(None, 4), (0.125, 8)])
def test_a_launch_picture_repeats_the_tile(ready, studio, edit, tile, across):  # noqa: F811
    pattern(ready, edit)
    rows(ready, lambda t: t["pictures"][0].update(picture="dot.svg", mark="none", words=["Tea"], **({"tile": tile} if tile else {})))
    make(studio, ready)
    with Image.open(ready / "launch/story.png") as shot:
        side = round((tile or 0.25) * shot.width)
        assert dots(shot.convert("RGB"), shot.height // side * side - side // 2) == across


def test_a_template_shows_no_line_between_the_tiles_at_another_size(ready, studio, edit):  # noqa: F811
    (ready / "sheet.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 20"><rect width="20" height="20" fill="#e8e4d8"/></svg>', encoding="utf-8")
    edit(ready, lambda d: d.update(drawings=[{"id": "sheet", "file": "sheet.svg", "kind": "pattern", "job": "Fills the ground", "used_on": ["tea-box"]}]))
    row = {**rows(ready)["pictures"][0], "picture": "sheet.svg", "mark": "none", "ground": rec.load(ready)["colours"][0]["role"], "layout": "above"}
    drawn = studio[0].drawn(studio[0].template(ready, row), 501).convert("RGB")
    assert len(drawn.crop((0, 0, 499, 400)).getcolors()) == 1


def test_a_drawing_that_is_no_pattern_is_shown_once_and_takes_no_tile(ready, studio, edit):  # noqa: F811
    pattern(ready, edit, "drawing")
    rows(ready, lambda t: t["pictures"][0].update(picture="dot.svg", mark="none", words=["Tea"]))
    make(studio, ready)
    with Image.open(ready / "launch/story.png") as shot:
        assert max(dots(shot.convert("RGB"), row) for row in range(shot.height // 2, shot.height, 40)) == 1
    rows(ready, lambda t: t["pictures"][0].update(tile=0.1))
    with pytest.raises(rec.RecordError, match="only for a drawing that the record lists with the kind `pattern`"):
        make(studio, ready)


def test_a_film_takes_a_drawing_and_repeats_a_pattern(filmed, edit):  # noqa: F811
    pattern(filmed, edit)
    plan = {"size": [320, 180], "ground": "paper", "ink": "ink"}
    seen = film.Shot(filmed, plan, {"picture": "dot.svg", "seconds": 1, "layout": "beside", "share": 0.5}, (320, 180)).bare(0)
    assert dots(seen, 22) in (3, 4) and not dots(seen.crop((0, 0, 159, 180)), 22)
    pattern(filmed, edit, "drawing")
    once = film.Shot(filmed, plan, {"picture": "dot.svg", "seconds": 1, "layout": "beside", "share": 0.5}, (320, 180)).bare(0)
    assert max(dots(once, row) for row in range(0, 180, 10)) == 1


def test_a_film_tells_when_it_cuts_the_words_off_a_launch_picture(filmed, monkeypatch, edit, capsys):  # noqa: F811
    ink = rec.load(filmed)["colours"][0]["role"]
    (filmed / "launch").mkdir()
    Image.new("RGB", (400, 400), "#d8e4ee").save(filmed / "launch/post.jpg")
    (filmed / "launch/launch.json").write_text(json.dumps({"facts": [], "pictures": [
        {"file": "launch/post.jpg", "for": "a post", "size": {"px": [400, 400], "from": "chosen by us"}, "words": ["Tea is up"], "ink": ink, "shows": ["mark/master"]}]}), encoding="utf-8")
    edit(filmed, lambda d: d.update(launch="launch/launch.json"))
    put(filmed, [{"picture": "launch/post.jpg", "seconds": 1}, {"picture": "film/sky.jpg", "seconds": 1}])
    run(monkeypatch, filmed, "--stills", str(filmed / "stills.png"))
    said = capsys.readouterr().out
    assert "launch/post.jpg has words of its own, and the film cuts away 44% of it" in said and "film/sky.jpg has words" not in said
