"""The page of a brand, made from one table: each rule the tool holds has a broken input that it catches, and the pages of the examples are current."""
import importlib.util
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
from PIL import Image

from design_os_brand import kit, motion_check, record as rec

ROOT = Path(__file__).resolve().parents[1]
TOOL = ROOT / "studio" / "site.py"
EXAMPLES = sorted(path.parents[1] for path in ROOT.glob("examples/*/page/page.json"))


def _load():
    """The tool under a name of its own: Python already has a module called `site`."""
    sys.path.insert(0, str(TOOL.parent))
    spec = importlib.util.spec_from_file_location("brand_page_tool", TOOL)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


site = _load()


def record():
    return {"format": "design-os-brand/1",
            "identity": {"name": 'Thử "<b>"', "languages": ["vi"], "category": "Trà", "offer": "Một món", "owners": ["An"]}, "approvals": [],
            "mark": {"kind": "symbol", "master": "mark.svg", "clear_space": {"share_of_height": 0.5}, "min_width_px": 24, "forms": [{"id": "one-ink", "file": "mark.svg", "use": "one ink"}]},
            "colours": [{"role": "ink", "name": "Ink", "srgb": [0, 0, 0]}, {"role": "paper", "name": "Paper", "srgb": [1, 1, 1]}],
            "pairs": [{"front": "ink", "back": "paper", "use": "text"}],
            "type": [{"role": "display", "family": "Face", "file": "face.ttf", "licence": "OFL-1.1", "languages": ["vi"]}],
            "pictures": [{"id": "shot", "file": "shot.png", "shows": "goods", "made": "render"}],
            "motion": {"move": "It falls", "from": "a leaf", "still": ["words"], "without": "It stands", "times": {"small_ms": 100, "large_ms": 400}, "ease": [0.2, 0, 0.4, 1],
                       "enter": {"from": [0, 0.5]}},
            "places": {"seen_in": [{"id": "page", "kind": "page", "file": "page/index.html"}], "left_out": [{"part": "mark/one-ink", "why": "small"}]}}


def table():
    return {"top": {"says": "Một câu.", "button": {"words": "Xem", "to": "a"}, "show": {"picture": "shot.png", "alt": "Một tấm ảnh"}},
            "chapters": [{"id": "a", "says": "Đầu", "words": ["Một đoạn."], "layout": "full", "show": [{"drawing": "mark.svg", "alt": "Dấu", "enter": True}]},
                         {"id": "b", "then": "but", "says": "Nhưng", "layout": "beside", "show": [{"mark": True, "alt": "Dấu"}]}],
            "end": {"says": "Hết."}, "style": "page/style.css"}


def brand(tmp_path, data=None, rows=None, css="h1{margin:0}"):
    folder = tmp_path / "brand"
    (folder / "page").mkdir(parents=True)
    Image.new("RGB", (40, 30), "white").save(folder / "shot.png")
    (folder / "mark.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 4"><path d="M0 0h10v4z"/></svg>', encoding="utf-8")
    (folder / "face.ttf").write_bytes(b"not read by the tool")
    (folder / "page/style.css").write_text(css, encoding="utf-8")
    (folder / "brand.json").write_text(json.dumps(data or record(), ensure_ascii=False), encoding="utf-8")
    (folder / "page/page.json").write_text(json.dumps(rows or table(), ensure_ascii=False), encoding="utf-8")
    return folder


def refused(folder, capsys, *words):
    assert site.main([str(folder)]) == 1
    said = capsys.readouterr().err
    assert len(said.strip().splitlines()) == 1 and "Traceback" not in said, said
    assert all(word in said for word in words), said
    assert not (folder / "page/index.html").exists()


def change(path, value=None, drop=False):
    """The table with one thing set or taken out; `path` is such as chapters.1.then."""
    rows = table()
    *steps, last = [int(step) if step.isdigit() else step for step in path.split(".")]
    at = rows
    for step in steps:
        at = at[step]
    if drop:
        del at[last]
    else:
        at[last] = value
    return rows


def test_a_whole_table_makes_a_page(tmp_path, capsys):
    folder = brand(tmp_path)
    assert site.main([str(folder)]) == 0
    assert capsys.readouterr().out.splitlines()[:2] == ["1. Đầu", "2. but: Nhưng"]
    page = (folder / "page/index.html").read_text(encoding="utf-8")
    assert '<html lang="vi">' in page and "font-display:swap" in page and 'src="../shot.png" width="40" height="30"' in page
    assert "<b>" not in page and "&lt;b&gt;" in page
    assert page.count('class="go"') == 2 and "<video" not in page
    assert not kit.check(folder)["findings"] or {one["kind"] for one in kit.check(folder)["findings"]} <= {"no-place"}
    assert motion_check.check(folder)["ok"]
    assert site.main([str(folder), "--check"]) == 0


BROKEN = [
    ("extra", {}, "'extra' is not a key"),
    ("top.badge", "new", "'badge' is not a key"),
    ("top.link", "x", "'link' is not a key"),
    ("chapters.0.eyebrow", "x", "'eyebrow' is not a key"),
    ("chapters.0.show.0.caption", "x", "'caption' is not a key"),
    ("chapters.0.then", "so", "follows nothing"),
    ("chapters.1.then", "and", '"but" or "so"'),
    ("chapters.1.id", "a", "its own name"),
    ("chapters.0.words", ["a", "b", "c"], "two short paragraphs"),
    ("chapters.0.layout", "grid", "use one of"),
    ("chapters.0.layout", "pair", "holds 2 to 2"),
    ("chapters.0.says", "  ", "not empty"),
    ("chapters", "x", "must be a list"),
    ("top.button.to", "nowhere", "no chapter has the id"),
    ("top.show.picture", "gone.png", "is not in the brand folder"),
    ("top.show.picture", "/etc/hosts", "from the brand folder"),
    ("top.show.picture", "https://example.invalid/a.png", "from the brand folder"),
    ("top.show.picture", "../brand.png", "outside the brand folder"),
    ("top.show.picture", "face.ttf", "must be one of"),
    ("top.show.alt", "", "alt"),
    ("top.show.drawing", "mark.svg", "exactly one of"),
    ("top.show.shows", ["surfaces/none"], "no part 'surfaces/none'"),
    ("top.show.shows", ["mark/one-ink"], "left_out"),
    ("top.show.poster", "shot.png", "does not belong"),
    ("top.show", {"goods": "none", "alt": "x"}, "nothing named 'none'"),
    ("top.show", {"film": "shot.png", "alt": "x"}, "must be one of"),
    ("end.says", 3, "must be words"),
    ("end.button", {}, "'button' is not a key"),
    ("style", "page/none.css", "is not in the brand folder"),
    ("top.show.picture", "stage\\tea.jpg", "from the brand folder"),
    ("top", [], "must be an object"),
    ("top.show.enter", "yes", "true or false"),
    ("top.show", {"mark": False, "alt": "x"}, "write true"),
    ("chapters.0.id", "Một Hai", "its own name"),
    ("chapters", [], "at least one chapter"),
    ("chapters.0.lead", {}, "add 'still' or 'moves'"),
    ("chapters.0.lead", {"still": "gone.svg"}, "is not in the brand folder"),
    ("chapters.0.lead", {"still": "mark.svg", "loop": True}, "'loop' is not a key"),
    ("end.lead", {"moves": "mark.svg"}, "must be a list"),
]


@pytest.mark.parametrize("path,value,words", BROKEN, ids=[f"{row[0]}-{n}" for n, row in enumerate(BROKEN)])
def test_a_broken_table_is_one_sentence(tmp_path, capsys, path, value, words):
    refused(brand(tmp_path, rows=change(path, value)), capsys, words)


@pytest.mark.parametrize("path,words", [("chapters.1.then", "add \"then\""), ("top.show.alt", "alt"), ("top.button", "add 'button'"), ("end", "add 'end'")])
def test_a_missing_key_is_named(tmp_path, capsys, path, words):
    refused(brand(tmp_path, rows=change(path, drop=True)), capsys, words)


def test_a_film_needs_its_poster_and_the_words_of_its_button(tmp_path, capsys):
    folder = brand(tmp_path, rows=change("top.show", {"film": "clip.mp4", "alt": "x"}))
    (folder / "clip.mp4").write_bytes(b"film")
    refused(folder, capsys, "poster")
    (folder / "page/page.json").write_text(json.dumps(change("top.show", {"film": "clip.mp4", "poster": "shot.png", "alt": "x"})), encoding="utf-8")
    refused(folder, capsys, "play")
    (folder / "page/page.json").write_text(json.dumps(change("top.show", {"film": "clip.mp4", "poster": "shot.png", "alt": "x", "play": ["Chạy", "Dừng"]})), encoding="utf-8")
    assert site.main([str(folder)]) == 0
    page = (folder / "page/index.html").read_text(encoding="utf-8")
    assert re.search(r'<video[^>]* poster="\.\./shot\.png"[^>]* muted playsinline controls', page) and "autoplay" not in page


def test_a_picture_that_cannot_be_read(tmp_path, capsys):
    folder = brand(tmp_path)
    (folder / "shot.png").write_bytes(b"not a picture")
    refused(folder, capsys, "cannot be read")
    Image.new("RGB", (4, 4)).save(folder / "shot.png")
    (folder / "mark.svg").write_text("<svg xmlns='http://www.w3.org/2000/svg'/>", encoding="utf-8")
    refused(folder, capsys, "viewBox")


@pytest.mark.parametrize("css,words", [
    ("h1{transition:color 1s}", "for everybody"),
    ("@keyframes x{to{opacity:0}}", "for everybody"),
    ("@media (prefers-reduced-motion:no-preference){h1{transition:color 300ms}}", "its own time"),
    ("h1{filter:blur(2px)}", "a blur"),
    ("@media (prefers-reduced-motion:no-preference){h1{animation:x var(--slow) infinite}}", "never ends"),
    ("@media (prefers-reduced-motion:no-preference){h1{transition:color var(--slow) cubic-bezier(0,2,1,1)}}", "ease of its own"),
    ("@import 'x.css';", "@import"),
    ("@media (max-width:56rem){h1{margin:0}\n}\n}\nh2{margin:0}", "line 3: this } closes nothing"),
    ("@media (max-width:56rem){h1{margin:0}", "opens 1 more {"),
    ("h1{background:url(https://example.invalid/a.png)}", "must be a path"),
    ("h1{background:url(../gone.png)}", "names no file"),
    ("</style><script>", "closing style tag"),
    ("/* </style><script>alert(1)</script> */", "closing style tag"),
    ('h1{background:image-set("https://example.invalid/a.png" 1x)}', "from a network"),
    ("h1{background:image-set('//example.invalid/a.png' 1x)}", "from a network"),
    ("h1{scroll-behavior:smooth}", "for everybody"),
    ('h1::after{content:"\\2014"}', "a backslash"),
])
def test_the_css_of_the_brand_is_held(tmp_path, capsys, css, words):
    refused(brand(tmp_path, css=css), capsys, words)


def test_an_empty_file_a_flat_drawing_and_a_table_that_is_not_there(tmp_path, capsys):
    folder = brand(tmp_path)
    (folder / "shot.png").write_bytes(b"")
    refused(folder, capsys, "is not in the brand folder")
    Image.new("RGB", (4, 4)).save(folder / "shot.png")
    (folder / "mark.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 0 0"/>', encoding="utf-8")
    refused(folder, capsys, "has no size")
    (folder / "page/page.json").unlink()
    refused(folder, capsys, "is not there")


@pytest.mark.parametrize("spoil,words", [
    (lambda data: data.pop("type"), "no `type`"),
    (lambda data: data["type"][0].update(file="gone.ttf"), "is not in the brand folder"),
    (lambda data: data.pop("pairs"), "pair of colours for text"),
    (lambda data: data["motion"].pop("times"), "/motion/times: is missing"),
    (lambda data: data.update(surfaces=[{"id": "bag", "object": "A bag", "material": "screen", "mark_width_mm": 20}]), "has no artwork"),
    (lambda data: data.pop("mark"), "give the record a mark"),
    (lambda data: data["colours"][0].update(role="ink</style><script>alert(1)</script>"), "/colours/0/role"),
], ids=["type", "font", "pair", "times", "artwork", "mark", "role"])
def test_a_record_that_cannot_carry_a_page(tmp_path, capsys, spoil, words):
    data = record()
    spoil(data)
    rows = change("top.show", {"surface": "bag", "alt": "x"}) if words == "has no artwork" else None
    refused(brand(tmp_path, data, rows), capsys, words)


def test_motion_comes_from_the_record_and_never_bounces(tmp_path, capsys):
    data = record()
    data["motion"]["ease"] = [0.3, 1.6, 0.5, 1]
    refused(brand(tmp_path / "one", data), capsys, "/motion/ease/1", "is above 1")
    del data["motion"]
    still = brand(tmp_path / "two", data)
    assert site.main([str(still)]) == 0
    assert "prefers-reduced-motion:no-preference" not in (still / "page/index.html").read_text(encoding="utf-8")


def test_a_picture_made_with_ai_says_so_beside_it(tmp_path, capsys):
    data = record()
    data["pictures"][0]["made"] = "ai"
    refused(brand(tmp_path / "one", data), capsys, "label")
    data["pictures"][0]["label"] = "Ảnh làm bằng AI"
    folder = brand(tmp_path / "two", data)
    assert site.main([str(folder)]) == 0
    assert "<figcaption" in (folder / "page/index.html").read_text(encoding="utf-8").split("</figure>")[0]
    assert not [one for one in kit.check(folder)["findings"] if one["kind"] == "label-not-shown"]


def test_bad_json_twice_said_keys_and_a_page_somebody_else_wrote(tmp_path, capsys):
    folder = brand(tmp_path)
    (folder / "page/page.json").write_text("{", encoding="utf-8")
    refused(folder, capsys, "not valid JSON")
    (folder / "page/page.json").write_text('{"end": 1, "end": 2}', encoding="utf-8")
    refused(folder, capsys, "written twice")
    (folder / "page/page.json").write_text(json.dumps(table()), encoding="utf-8")
    (folder / "page/index.html").write_text("<p>by hand</p>", encoding="utf-8")
    assert site.main([str(folder)]) == 1 and (folder / "page/index.html").read_text(encoding="utf-8") == "<p>by hand</p>"
    assert site.main([str(folder), "--check"]) == 1


def test_the_command_prints_no_traceback(tmp_path):
    done = subprocess.run([sys.executable, str(TOOL), str(tmp_path)], capture_output=True, text=True)
    assert done.returncode == 1 and "Traceback" not in done.stderr and len(done.stderr.strip().splitlines()) == 1


def test_there_are_two_example_pages():
    assert len(EXAMPLES) >= 2


@pytest.mark.parametrize("folder", EXAMPLES, ids=lambda path: path.name)
def test_an_example_page_is_current_and_whole(folder):
    out, text, chain = site.build(folder)
    assert out.read_text(encoding="utf-8") == text, f"run python studio/site.py examples/{folder.name}"
    data = rec.load(folder)
    left_out = {row["part"] for row in data["places"].get("left_out", [])}
    shown = {part for held in re.findall(r'data-part="([^"]*)"', text) for part in held.split()}
    in_film = {part for shows in json.loads((folder / "film/seen.json").read_text(encoding="utf-8")).values() for part in shows if part.startswith("pictures/film-")}
    assert shown == set(kit.parts(data)) - left_out - in_film                     # the closer pictures of the film are seen there
    assert any(one["kind"] == "page" and one["file"] == "page/index.html" for one in data["places"]["seen_in"])
    assert kit.check(folder)["ok"] and motion_check.check(folder)["ok"]
    assert all(re.search(r' width="\d+" height="\d+" alt="', tag) for tag in re.findall(r"<img [^>]*>", text))
    assert all(line.split(". ", 1)[1].startswith(("but: ", "so: ")) for line in chain[1:])
    for path in [out, *out.parent.glob("*.json"), *out.parent.glob("*.css"), *out.parent.glob("*.py")]:
        written = path.read_text(encoding="utf-8")
        assert str(ROOT) not in written and str(Path.home()) not in written and not re.search(r"""(src|href|poster)="(/|[a-z]+:)""", written), path.name
        assert not re.search(r"\bshowcase\b", written, re.I)


def test_a_file_written_into_the_css_is_not_a_network(tmp_path, capsys):
    folder = brand(tmp_path, css="""h1{background:url("data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg'/>")}""")
    assert site.main([str(folder)]) == 0, capsys.readouterr().err


def test_a_name_with_a_number_sign_still_loads(tmp_path):
    folder = brand(tmp_path, rows=change("top.show", {"picture": "trà #1.png", "alt": "x"}))
    Image.new("RGB", (40, 30), "white").save(folder / "trà #1.png")
    assert site.main([str(folder)]) == 0
    text = (folder / "page/index.html").read_text(encoding="utf-8")
    assert 'src="../tr%C3%A0%20%231.png"' in text
    assert not [one for one in kit.check(folder)["findings"] if one["kind"] == "no-such-file"]


def test_a_pattern_fills_its_room_with_tiles_and_nothing_else_takes_tile(tmp_path, capsys):
    data = record()
    data["drawings"] = [{"id": "dots", "file": "dots.svg", "kind": "pattern", "job": "Marks the tea", "used_on": ["page"]}]
    folder = brand(tmp_path, data, change("chapters.0.show.0", {"drawing": "dots.svg", "alt": "Chấm", "tile": 0.1}))
    (folder / "dots.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 8 8"><circle cx="4" cy="4" r="2" fill="#000000"/></svg>', encoding="utf-8")
    assert site.main([str(folder)]) == 0, capsys.readouterr().err
    text = (folder / "page/index.html").read_text(encoding="utf-8")
    assert 'class="tiles" role="img" aria-label="Chấm" style="background-image:url(../dots.svg);background-size:max(10.0%,6rem) auto"' in text and 'data-part="drawings/dots"' in text
    (folder / "page/index.html").unlink()
    for tile, words in ((0, "share of the room"), (True, "share of the room")):
        (folder / "page/page.json").write_text(json.dumps(change("chapters.0.show.0", {"drawing": "dots.svg", "alt": "Chấm", "tile": tile})), encoding="utf-8")
        refused(folder, capsys, words)
    (folder / "page/page.json").write_text(json.dumps(change("chapters.0.show.0", {"drawing": "mark.svg", "alt": "Dấu", "tile": 0.1})), encoding="utf-8")
    refused(folder, capsys, "only for a drawing that the record lists with the kind")


@pytest.mark.parametrize("css", ['a[href^="https://"]{color:red}', 'h1::after{content:"https://tea.example"}', "h1::after{content:'/*'}h2{color:red}h2::after{content:'*/'}"])
def test_an_address_that_loads_nothing_is_no_fault(tmp_path, css):
    assert site.main([str(brand(tmp_path, css=css))]) == 0


@pytest.mark.parametrize("css", ["h1{background:-webkit-image-set(url('//example.invalid/a.png') 1x)}", "@font-face{src:src('https://example.invalid/a.woff2')}",
                                 "h1::after{content:'/*'}h2{background:image-set('https://example.invalid/a.png' 1x)}h2::after{content:'*/'}"])
def test_every_way_to_load_from_a_network_is_found(tmp_path, capsys, css):
    refused(brand(tmp_path, css=css), capsys, "from a network")


def test_a_page_that_somebody_changed_stays(tmp_path, capsys):
    folder = brand(tmp_path)
    page = folder / "page/index.html"
    assert site.main([str(folder)]) == site.main([str(folder)]) == 0
    page.write_text(page.read_text(encoding="utf-8").replace("</body>", "<p>My own line</p></body>"), encoding="utf-8")
    assert site.main([str(folder)]) == 1 and "was changed after this tool made it" in capsys.readouterr().err
    (folder / "checks/made.json").unlink()                        # nobody can tell any more whose page it is, so it stays
    assert site.main([str(folder)]) == 1 and "did not make it" in capsys.readouterr().err
    assert "My own line" in page.read_text(encoding="utf-8")
