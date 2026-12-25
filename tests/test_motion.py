"""The mark in motion and the safety of films: each fault is planted once, and the check must name it."""
import base64
import io
import json
import os
import shutil
import subprocess
import sys
from shutil import which
from xml.etree import ElementTree

import pytest
from PIL import Image
from PIL.PngImagePlugin import PngInfo

from design_os_brand import checks, flashes, gates, motion, motion_check, own_files, record as rec, svg
from shipped import FOLDERS, ROOT

sys.path.insert(0, str(ROOT / "studio"))
import film as studio_film  # noqa: E402
import motion as studio_motion  # noqa: E402

pytestmark = pytest.mark.skipif(not (which("ffmpeg") and which("rsvg-convert")), reason="needs ffmpeg and rsvg-convert")
DOTS = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 40"><path d="M0 0H100V18H0ZM0 22H100V40H0Z" fill="#1a3326"/><path d="M40 -12H52V-4H40Z" fill="#c33a21"/></svg>'
TABLE = {"size": [320, 180], "wide": 0.6, "ground": "paper", "seconds": 0.8, "hold": 0.6, "steps": [
    {"at": 0.1, "lasts": 0.6, "open": {"colour": "ink", "gap": 4, "line": [[0, 20], [100, 20]]}},
    {"at": 0.1, "lasts": 0.3, "arrive": {"pieces": [[38, -14, 54, -2]], "from": [0, -20], "turn": 30}}]}


def flash(path, times, colours=("white", "black"), size="320x180", patch="320x180", seconds=2):
    """A film of one colour in which a patch of the other comes and goes so many times a second."""
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", f"color={colours[1]}:s={size}:r=60:d={seconds}", "-f", "lavfi", "-i", f"color={colours[0]}:s={patch}:r=60:d={seconds}",
                    "-filter_complex", f"[0][1]overlay=enable='lt(mod(t,{1 / times}),{0.5 / times})',format=yuv444p", "-c:v", "libx264", "-crf", "8", str(path)], check=True, timeout=60)
    return path


@pytest.fixture
def moving(brand, edit):
    """A brand whose mark opens along a line, with both files made."""
    (brand / "mark/master.svg").write_text(DOTS, encoding="utf-8")
    (brand / "motion").mkdir()
    edit(brand, lambda d: d.update(motion={"move": "It opens like a door", "from": "The gap in the mark", "times": {"small_ms": 150, "large_ms": 500}, "ease": [0.2, 0, 0.4, 0.9],
                                           "still": ["Words"], "without": "It stands open", "mark": "motion/mark.json"}))
    table(brand)
    make(brand)
    return brand


def table(folder, **changes):
    (folder / "motion/mark.json").write_text(json.dumps({**TABLE, **changes}), encoding="utf-8")


def make(folder):
    scene = motion.scene(folder, rec.load(folder))
    (folder / "motion/mark.svg").write_text(motion.animated(scene), encoding="utf-8")
    studio_motion.film(scene, folder / "motion/mark.mp4")
    own_files.remember(folder, "motion.py", folder / "motion/mark.svg", folder / "motion/mark.mp4")


def kinds(folder):
    return [one["kind"] for one in motion_check.check(folder)["findings"]]


def test_the_move_starts_closed_and_ends_on_the_master_itself(moving):
    scene = motion.scene(moving, rec.load(moving))
    whole = lambda second: svg.read_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 -14 100 60">{motion.frame(scene, second)}</svg>')  # noqa: E731
    from shapely.ops import unary_union
    area = lambda second: unary_union([one.area for one in whole(second).shapes]).area  # noqa: E731
    master = unary_union([one.area for one in svg.read_text(DOTS).shapes]).area
    assert area(0) == pytest.approx(4000, rel=0.01) and area(0) > area(0.4) and area(9) == pytest.approx(master)
    assert motion.frame(scene, 9).count("<path") == 2
    assert kinds(moving) == []


def test_the_svg_is_the_mark_for_a_person_who_switched_motion_off(moving):
    text = (moving / "motion/mark.svg").read_text(encoding="utf-8")
    rules = text[text.index("<style>") + 7:text.index("</style>")]
    assert rules.startswith("@media (prefers-reduced-motion:no-preference){") and text.count('opacity="0"') == text.count('class="go"') > 20


@pytest.mark.parametrize("times, patch, expected", [(5, "320x180", ["flashes"]), (3, "320x180", []), (5, "24x24", [])])
def test_a_film_flashes_only_when_it_is_fast_and_large(moving, edit, times, patch, expected):
    flash(moving / "film.mp4", times, patch=patch)
    edit(moving, lambda d: d["motion"].update(films=[{"id": "launch", "file": "film.mp4"}]))
    assert kinds(moving) == expected


def test_red_has_its_own_rule(tmp_path):
    one = flashes.measure(flash(tmp_path / "red.mp4", 5, ("0x5a0000", "0x2a2a2a")))
    assert one["red"]["share"] > 0.25 and one["light"]["share"] == 0
    assert flashes.measure(flash(tmp_path / "blue.mp4", 5, ("0x00005a", "0x2a2a2a")))["red"]["share"] == 0


def test_a_slow_change_and_a_bright_pair_are_no_flash(tmp_path):
    assert flashes.measure(flash(tmp_path / "bright.mp4", 5, ("0xffffff", "0xf0f0f0")))["light"]["share"] == 0


@pytest.mark.parametrize("break_it, expected", [
    (lambda b: table(b, hold=0.7), []),
    (lambda b: table(b, steps=TABLE["steps"][:1]), ["old-file"]),
    (lambda b: (b / "mark/master.svg").write_text(DOTS.replace("M40", "M44"), encoding="utf-8"), ["old-file"]),
    (lambda b: (b / "motion/mark.mp4").unlink(), ["not-made"]),
    (lambda b: flash(b / "motion/mark.mp4", 1), ["ends-on-another-mark"]),
    (lambda b: (b / "motion/mark.mp4").write_text("no film", encoding="utf-8"), ["unreadable-film"]),
    (lambda b: table(b, seconds=0.5), ["table"]),
    (lambda b: table(b, steps=[{"at": 0, "arrive": {"pieces": [[0, 0, 5, 5]], "from": [0, 9]}}]), ["table"]),
    (lambda b: table(b, steps=[{"at": 0, "open": {"colour": "ink", "gap": 1, "line": [[0, 20], [9, 20]]}}]), ["table"]),
])
def test_each_fault_of_the_moving_mark_is_named(moving, break_it, expected):
    break_it(moving)
    assert [kind for kind in kinds(moving)][:1] == expected


def test_a_large_change_takes_longer(moving, edit):
    edit(moving, lambda d: d["motion"]["times"].update(small_ms=900))
    assert "times" in kinds(moving)


@pytest.mark.parametrize("page, beside, expected", [
    ("<style>a{transition: color .2s}</style>", "", ["no-still-version"]),
    ('<video src="a.mp4" muted autoplay></video>', "", ["no-still-version"]),
    ("<style>a{transition: color .2s} @media (prefers-reduced-motion: reduce){a{transition:none}}</style>", "", []),
    ('<link rel="stylesheet" href="look.css">', "b{animation: go 1s}", ["no-still-version"]),
    ("<p>Nothing moves here.</p>", "", []),
])
def test_a_page_that_moves_needs_a_still_version(moving, edit, page, beside, expected):
    (moving / "page").mkdir()
    (moving / "page/index.html").write_text(f"<!doctype html><title>Trà Mây</title>{page}", encoding="utf-8")
    (moving / "page/look.css").write_text(beside, encoding="utf-8")
    flash(moving / "page/a.mp4", 1)
    edit(moving, lambda d: d.update(places={"seen_in": [{"id": "page", "kind": "page", "file": "page/index.html"}]}))
    assert kinds(moving) == expected


def test_the_receipt_goes_stale_when_the_film_changes(moving):
    checks.run_check(moving, "motion")
    assert "motion" in gates.checks_of(rec.load(moving), "launch")
    flash(moving / "motion/mark.mp4", 1)
    with pytest.raises(gates.GateError, match="motion"):
        gates._require_receipt(moving, rec.load(moving), "motion")


@pytest.mark.parametrize("notes", ["", '<title>Tea &amp; Co</title><defs/><sodipodi:namedview id="view"/>'])
def test_a_mark_saved_by_a_drawing_program_is_not_refused(moving, notes):
    master = DOTS.replace('viewBox="0 0 100 40">', 'viewBox="0 0 100 40" xmlns:inkscape="http://www.inkscape.org/namespaces/inkscape" '
                          'xmlns:sodipodi="http://sodipodi.sourceforge.net/DTD/sodipodi-0.0.dtd">' + notes)
    master = master.replace('<path d="M0 0', '<path inkscape:label="Tea &amp; &lt;Co&gt;" data-name="&quot;Tea&quot; &amp; Co" d="M0 0')
    (moving / "mark/master.svg").write_text(master, encoding="utf-8")
    make(moving)
    ElementTree.fromstring((moving / "motion/mark.svg").read_text(encoding="utf-8"))
    assert kinds(moving) == []


def tool(folder, *more, script="motion.py", path=None):
    env = {**os.environ, **({"PATH": f"{path}{os.pathsep}{os.environ['PATH']}"} if path else {})}
    done = subprocess.run([sys.executable, str(ROOT / "studio" / script), str(folder), *more], capture_output=True, text=True, env=env)
    assert "Traceback" not in done.stderr, done.stderr
    return done


def breaks(room):
    """An ffmpeg that empties the file it was to write, and fails."""
    fake = room / "broken/ffmpeg"
    fake.parent.mkdir()
    fake.write_text('#!/bin/sh\ncat > /dev/null\nfor last; do :; done\n: > "$last"\nexit 1\n', encoding="utf-8")
    fake.chmod(0o755)
    return fake.parent


def held(folder):
    return {str(path.relative_to(folder)): path.read_bytes() for path in folder.rglob("*") if path.is_file()}


def test_a_table_beside_the_mark_does_not_destroy_it(moving, edit):
    shutil.copy(moving / "motion/mark.json", moving / "mark/master.json")
    edit(moving, lambda d: d["motion"].update(mark="mark/master.json"))
    before = held(moving)
    done = tool(moving)
    assert done.returncode == 1 and "mark/master.svg" in done.stderr and "record names" in done.stderr and held(moving) == before
    assert kinds(moving) == ["in-the-way"]


@pytest.mark.parametrize("name, mine", [("motion/mark.svg", "<svg xmlns='http://www.w3.org/2000/svg'/>"), ("motion/mark.mp4", "my own film")])
def test_a_file_that_the_tool_did_not_make_stays(moving, name, mine):
    (moving / name).write_text(mine, encoding="utf-8")
    made = moving / own_files.MADE
    made.write_text(json.dumps({key: value for key, value in json.loads(made.read_text(encoding="utf-8")).items() if key != name}), encoding="utf-8")
    before = held(moving)
    done = tool(moving)
    assert done.returncode == 1 and name in done.stderr and "did not make" in done.stderr and held(moving) == before


def cut(path, seconds="0.3"):
    """What an owner does with a film: cut it, and keep all that the file says about itself."""
    short = path.with_name("short.mp4")
    subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(path), "-t", seconds, "-c", "copy", str(short)], check=True, timeout=60)
    short.replace(path)


@pytest.mark.parametrize("name, change", [("motion/mark.mp4", cut), ("motion/mark.svg", lambda path: path.write_text(path.read_text(encoding="utf-8") + "<!-- my own note -->", encoding="utf-8"))])
def test_a_file_that_somebody_changed_since_stays(moving, name, change):
    change(moving / name)
    before = held(moving)
    done = tool(moving)
    assert done.returncode == 1 and f"{name} was changed after this tool made it" in done.stderr and held(moving) == before


def test_the_tool_makes_its_own_files_again(moving):
    sheet = moving / "sheet.png"
    for _ in range(2):
        done = tool(moving, "--sheet", str(sheet))
        assert done.returncode == 0 and tool(moving).returncode == 0, done.stderr
    assert kinds(moving) == []
    with Image.open(sheet) as page:
        said = page.info
        page = page.copy()
    page.paste("#ff0000", (0, 0, 9, 9))
    info = PngInfo()
    info.add_text("comment", said["comment"])
    page.save(sheet, pnginfo=info)                                # painted over, and the note in the file is still ours
    before = held(moving)
    done = tool(moving, "--sheet", str(sheet))
    assert done.returncode == 1 and "did not make it as it is now" in done.stderr and held(moving) == before


@pytest.mark.parametrize("folder", [one for one in FOLDERS if "mark" in rec.load(one).get("motion", {})], ids=lambda one: one.name)
def test_the_files_in_the_examples_are_known_as_made_by_the_tools(folder):
    beside = folder / rec.load(folder)["motion"]["mark"]
    data = rec.load(folder)
    films = [folder / one["file"] for one in data["motion"].get("films", [])]
    targets = [*(("motion.py", beside.with_suffix(end)) for end in (".svg", ".mp4")), *(("film.py", path) for one in films for path in (one, studio_film.listing(one.with_suffix(".json"))))]
    assert all(path.is_file() for _, path in targets)
    assert [own_files.refused(folder, data, *one) for one in targets] == [None] * len(targets)
    assert (folder / "page/index.html").is_file() and own_files.kept(folder, "site.py", folder / "page/index.html") is None


def test_the_sheet_does_not_replace_a_picture_of_ones_own(moving):
    before = held(moving)
    done = tool(moving, "--sheet", str(moving / "mark/master.svg"))
    assert done.returncode == 1 and "record names" in done.stderr and held(moving) == before


def test_a_film_that_cannot_be_encoded_leaves_the_old_one(moving, tmp_path):
    before = held(moving)
    done = tool(moving, path=breaks(tmp_path))
    assert done.returncode == 1 and "ffmpeg stopped" in done.stderr and "Command '" not in done.stderr and held(moving) == before


def test_an_odd_size_is_said_before_anything_is_drawn(moving):
    table(moving, size=[321, 181])
    before = held(moving)
    done = tool(moving)
    assert done.returncode == 1 and "even numbers" in done.stderr and held(moving) == before


ARRIVE = {"pieces": [[38, -14, 54, -2]], "from": [0, -20]}
OPEN = {"colour": "ink", "gap": 4, "line": [[0, 20], [100, 20]]}


@pytest.mark.parametrize("changes, says", [
    ({"seconds": "2"}, "`seconds`"), ({"seconds": 0}, "`seconds`"), ({"hold": "long"}, "`hold`"), ({"wide": 0}, "`wide`"), ({"steps": {}}, "`steps`"), ({"steps": ["open"]}, "step 1"),
    ({"steps": [{"at": 0, "open": {"colour": "ink", "gap": 4}}]}, "step 1: `line`"), ({"steps": [{"at": "0", "arrive": ARRIVE}]}, "step 1: `at`"),
    ({"steps": [{"at": 0, "lasts": 0, "open": OPEN}]}, "step 1: `lasts`"), ({"steps": [{"at": 0, "arrive": {"pieces": [[0, 0, 1]], "from": [0, 1]}}]}, "step 1: `pieces`"),
    ({"steps": [{"at": 0, "arrive": {"pieces": ARRIVE["pieces"]}}]}, "step 1: `from`"),
])
def test_a_wrong_value_in_the_table_of_the_mark_is_a_sentence(moving, changes, says):
    table(moving, **changes)
    found = motion_check.check(moving)["findings"]
    assert [one["kind"] for one in found] == ["table"] and says in found[0]["advice"]
    with pytest.raises(motion.MotionError):
        motion.scene(moving, rec.load(moving))


@pytest.mark.parametrize("master", [None, b"<svg", b"\xff\xfe\x00", b'<svg xmlns="http://www.w3.org/2000/svg"><path d="M0 0H1V1Z"/></svg>',
                                    b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10"><path d="M0 0Q"/></svg>'])
def test_a_master_that_cannot_be_used_is_a_sentence(moving, master):
    path = moving / "mark/master.svg"
    path.unlink() if master is None else path.write_bytes(master)
    found = motion_check.check(moving)["findings"]
    assert [one["kind"] for one in found] == ["table"] and "mark/master.svg" in found[0]["advice"]
    assert "Traceback" not in tool(moving).stderr


@pytest.mark.parametrize("held_bytes", [None, b"\xff\xfe<\x00"])
def test_a_page_that_cannot_be_read_is_named(moving, edit, held_bytes):
    if held_bytes:
        (moving / "page.html").write_bytes(held_bytes)
    edit(moving, lambda d: d.update(places={"seen_in": [{"id": "page", "kind": "page", "file": "page.html"}]}))
    assert kinds(moving) == ["unreadable-page"]


@pytest.mark.parametrize("lost, kind", [(("ffmpeg", "ffprobe"), "not-measured"), (("rsvg-convert",), "not-verified")])
def test_a_check_that_could_not_run_does_not_pass(moving, monkeypatch, lost, kind):
    for where in (motion_check, flashes):
        monkeypatch.setattr(where, "which", lambda name: None if name in lost else which(name))
    result = checks.run_check(moving, "motion")
    assert not result["ok"] and any(line.startswith("not verified: ") and "mark.mp4" in line for line in result["told"])
    assert [one["kind"] for one in result["findings"]] == [kind] and lost[0] in result["findings"][0]["advice"]
    with pytest.raises(gates.GateError, match="motion"):
        gates._require_receipt(moving, rec.load(moving), "motion")


def test_a_film_that_stops_half_way_is_not_called_measured(moving, tmp_path, monkeypatch):
    fake = tmp_path / "half/ffmpeg"
    fake.parent.mkdir()
    fake.write_text(f'#!/bin/sh\n{which("ffmpeg")} "$@"\nexit 1\n', encoding="utf-8")
    fake.chmod(0o755)
    monkeypatch.setenv("PATH", f"{fake.parent}{os.pathsep}{os.environ['PATH']}")
    with pytest.raises(flashes.FilmError):
        flashes.measure(moving / "motion/mark.mp4")


def test_a_screen_recording_with_a_changing_frame_rate_is_counted_by_the_clock(tmp_path):
    steady = flash(tmp_path / "steady.mp4", 5, seconds=9)
    uneven = tmp_path / "uneven.mp4"                             # four seconds of every frame, then one frame a second
    subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(steady), "-vf", r"select=lt(t\,4)+not(mod(n\,60))", "-fps_mode", "vfr", "-c:v", "libx264", "-crf", "8", str(uneven)], check=True, timeout=60)
    one = flashes.measure(uneven)
    assert one["light"]["share"] > 0.25 and one["seconds"] == pytest.approx(9, abs=1.1)


def shown(folder, edit, body, **files):
    """A page of the brand that shows `body`, and the files beside it."""
    (folder / "page").mkdir(exist_ok=True)
    (folder / "page/index.html").write_text(f"<!doctype html><title>Trà Mây</title>{body}", encoding="utf-8")
    edit(folder, lambda d: d.update(places={"seen_in": [{"id": "page", "kind": "page", "file": "page/index.html"}]}))


def blink(path, ms=100, **more):
    """Two pictures that take turns for ever."""
    first, second = (Image.new("RGB", (320, 180), colour) for colour in ("white", "black"))
    first.save(path, save_all=True, append_images=[second], duration=ms, loop=0, **more)


STILL_TOO = "<style>@media (prefers-reduced-motion: reduce){video{display:none}}</style>"


@pytest.mark.parametrize("name, tag", [("loop.gif", "img"), ("loop.webp", "img"), ("loop.png", "img"), ("loop.mp4", "video"), ("short.mp4", "video loop")])
def test_what_a_page_plays_is_measured_though_no_film_names_it(moving, edit, name, tag):
    shown(moving, edit, f'{STILL_TOO}<{tag} src="{name}"></video>')
    if name.endswith(".mp4"):
        flash(moving / "page" / name, 5, seconds=0.4 if name == "short.mp4" else 2)
    else:
        blink(moving / "page" / name)
    found = motion_check.check(moving)["findings"]
    assert [(one["kind"], one["where"].split(" at ")[0]) for one in found] == [("flashes", f"page/{name}")]
    assert f"page/{name}" in gates.moving_files(rec.load(moving), moving)


def test_a_still_picture_on_a_page_is_no_film(moving, edit):
    shown(moving, edit, '<img src="cup.png"><!-- <video src="gone.mp4"></video> -->')
    Image.new("RGB", (32, 32), "white").save(moving / "page/cup.png")
    assert motion_check.check(moving)["films"].keys() == {"mark"} and kinds(moving) == []


@pytest.mark.parametrize("body", ['<video src="https://cdn.example.com/a.mp4"></video>', '<video><source src="gone.mp4"></video>', '<img src="http://example.com/a.gif?x=1">',
                                  '<style>b{background:url("https://example.com/a.gif")}</style>'])
def test_what_a_page_plays_from_elsewhere_is_not_verified(moving, edit, body):
    shown(moving, edit, STILL_TOO + body)
    result = motion_check.check(moving)
    assert [one["kind"] for one in result["findings"]] == ["not-measured"] and any(line.startswith("not verified: page/index.html") for line in result["told"])


def test_the_tall_film_beside_a_named_one_is_measured_and_covered(moving, edit):
    flash(moving / "film.mp4", 1)
    flash(moving / "film-tall.mp4", 5)
    edit(moving, lambda d: d["motion"].update(films=[{"id": "launch", "file": "film.mp4"}]))
    result = checks.run_check(moving, "motion")
    assert [one["where"].split(" at ")[0] for one in result["findings"]] == ["film-tall.mp4"] and "film-tall.mp4" in gates.files_of(rec.load(moving), "launch", moving)
    flash(moving / "film-tall.mp4", 1)
    with pytest.raises(gates.GateError, match="older"):
        gates._require_receipt(moving, rec.load(moving), "motion")


@pytest.mark.parametrize("code", [
    "<!-- todo: prefers-reduced-motion -->", "<style>/* prefers-reduced-motion */ a{}</style>", "<script>// prefers-reduced-motion\n</script>", "<script>/* prefers-reduced-motion */</script>",
    "<p>We like prefers-reduced-motion.</p>", '<!-- <link rel="stylesheet" href="note.css"> -->', '<link rel="stylesheet" href="note.css">',
])
def test_a_remark_is_no_still_version(moving, edit, code):
    shown(moving, edit, "<style>a{transition: color .2s}</style>" + code)
    (moving / "page/note.css").write_text("/* @media (prefers-reduced-motion) */" if "<!--" not in code else "@media (prefers-reduced-motion: reduce){a{}}", encoding="utf-8")
    assert kinds(moving) == ["no-still-version"]


@pytest.mark.parametrize("code", [
    '<script>var a = "https://example.com", still = matchMedia("(prefers-reduced-motion: reduce)");</script>',
    '<style>a{background:url(//x/y)} @media (prefers-reduced-motion: reduce){a{}}</style>', '<link media="(prefers-reduced-motion: reduce)" rel="stylesheet" href="x.css">',
])
def test_a_still_version_is_found_beside_an_address(moving, edit, code):
    shown(moving, edit, "<style>a{transition: color .2s}</style>" + code)
    (moving / "page/x.css").write_text("a{}", encoding="utf-8")
    assert kinds(moving) == []


def test_a_mark_film_whose_last_picture_cannot_be_read_does_not_pass(moving):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "color=white:s=320x180:r=1:d=3", str(moving / "motion/mark.mp4")], check=True, timeout=60)
    result = motion_check.check(moving)
    assert [one["kind"] for one in result["findings"]] == ["not-verified"] and any("mark.mp4" in line for line in result["told"])


def test_a_move_without_a_hold_is_made(moving):
    table(moving, hold=0)
    done = tool(moving)
    assert done.returncode == 0, done.stderr
    assert kinds(moving) == []


def test_a_still_picture_written_into_the_page_is_no_film(moving, edit):
    one = io.BytesIO()
    Image.new("P", (1, 1)).save(one, "GIF")
    shown(moving, edit, f'<img src="data:image/gif;base64,{base64.b64encode(one.getvalue()).decode()}">')
    assert kinds(moving) == []


@pytest.mark.parametrize("flashing, expected", [(False, []), (True, [("flashes", "page/img/dot.gif")])])
def test_a_picture_that_a_style_in_another_folder_names_is_found_from_there(moving, edit, flashing, expected):
    shown(moving, edit, '<link rel="stylesheet" href="css/look.css">')
    for name in ("css", "img"):
        (moving / "page" / name).mkdir()
    (moving / "page/css/look.css").write_text("b{background:url(../img/dot.gif)}", encoding="utf-8")
    if flashing:
        blink(moving / "page/img/dot.gif")
    else:
        Image.new("P", (1, 1)).save(moving / "page/img/dot.gif")
    assert [(one["kind"], one["where"].split(" at ")[0]) for one in motion_check.check(moving)["findings"]] == expected


@pytest.mark.parametrize("page, files", [
    ("<link rel=stylesheet href=s.css>", {"s.css": "a{transition:all 1s}"}),
    ('<link rel="stylesheet" href="s">', {"s": "a{transition:all 1s}"}),
    ('<link rel="stylesheet" href="s.css">', {"s.css": '@import "m.css";', "m.css": "a{transition:all 1s}"}),
    ("<style>@import url(m.css);</style>", {"m.css": "a{transition:all 1s}"}),
    ("<script type=module src=a.js></script>", {"a.js": 'import { go } from "./b.js"; go()', "b.js": "export const go = () => document.body.animate([], 900)"}),
])
def test_motion_is_found_in_every_file_that_a_page_brings_in(moving, edit, page, files):
    shown(moving, edit, page)
    for name, text in files.items():
        (moving / "page" / name).write_text(text, encoding="utf-8")
    assert kinds(moving) == ["no-still-version"]
    last = moving / "page" / list(files)[-1]
    last.write_text(last.read_text(encoding="utf-8") + '\n@media (prefers-reduced-motion:reduce){a{transition:none}}' * last.name.startswith(("s", "m"))
                    + '\nmatchMedia("(prefers-reduced-motion: reduce)")' * last.name.endswith("js"), encoding="utf-8")
    assert kinds(moving) == []
    last.unlink()
    assert any(f"{list(files)[-1]} is not in the brand folder" in line for line in motion_check.check(moving)["told"])


def test_a_style_that_brings_in_itself_is_read_once(moving, edit):
    shown(moving, edit, '<link rel="stylesheet" href="s.css">')
    (moving / "page/s.css").write_text('@import "s.css"; a{color:red}', encoding="utf-8")
    assert kinds(moving) == []


@pytest.mark.parametrize("body, line", [('<iframe src="in.html"></iframe>', "in.html in a frame"), ('<iframe src="https://video.example.com/embed/1"></iframe>', "https://video.example.com/embed/1 in a frame"),
                                        ('<img src="x.svg">', "page/x.svg, a drawing that moves by itself"), ('<img src="https://cdn.example.com/tea.webp">', "https://cdn.example.com/tea.webp")])
def test_what_may_move_and_nobody_measured_is_told(moving, edit, body, line):
    shown(moving, edit, body)
    (moving / "page/x.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 9 9"><rect width="9" height="9"><animate attributeName="fill" values="#fff;#000" dur="0.1s"/></rect></svg>', encoding="utf-8")
    result = motion_check.check(moving)
    assert result["findings"] == [] and any(one.startswith("not verified: page/index.html shows ") and line in one for one in result["told"])


def test_the_mark_in_motion_on_a_page_is_measured_by_its_film(moving, edit):
    shown(moving, edit, '<img src="../motion/mark.svg">')
    assert not any("moves by itself" in line for line in motion_check.check(moving)["told"])


def test_a_page_in_a_frame_that_is_a_place_itself_is_read_there(moving, edit):
    shown(moving, edit, '<iframe src="in.html"></iframe>')
    (moving / "page/in.html").write_text("<style>a{animation:x 3s infinite}</style>", encoding="utf-8")
    edit(moving, lambda d: d["places"]["seen_in"].append({"id": "inner", "kind": "page", "file": "page/in.html"}))
    result = motion_check.check(moving)
    assert [(one["kind"], one["where"]) for one in result["findings"]] == [("no-still-version", "page/in.html")] and not any("in a frame" in line for line in result["told"])


@pytest.mark.parametrize("script", ['b.style.transition = "all 2s"', "b.style.setProperty('transition', 'all 2s')", 'b.style["animation"] = "x 2s"', "Object.assign(b.style, {transition: 'all 2s'})"])
def test_a_script_that_moves_an_element_is_motion(moving, edit, script):
    shown(moving, edit, f"<script>{script}</script>")
    assert kinds(moving) == ["no-still-version"]


@pytest.mark.parametrize("words", ['<p class="animation">Transition from tea to water</p>', '<script>addEventListener("transitionend", () => {}); const transition = 2</script>'])
def test_a_page_that_only_speaks_of_motion_stands_still(moving, edit, words):
    shown(moving, edit, words)
    assert kinds(moving) == []
