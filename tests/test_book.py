import json
import shutil
import subprocess
import sys
import unicodedata
from pathlib import Path

import pytest
from PIL import Image
from shapely.geometry import MultiPolygon, box

ROOT = Path(__file__).resolve().parents[1]
BRAND = ROOT / "examples/lung-deo"


@pytest.fixture
def studio(monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT / "studio"))
    import book
    import flats
    import page
    return book, page, flats


def test_words_are_broken_evenly_and_leave_no_single_word_behind(studio):
    sheet = studio[1].Page(BRAND, 2400, 1800)
    words = "Chân hộp là đồi chè nhìn ngang, nắp hộp là đồi chè nhìn từ trên."
    room = sheet.width(words, 40, sheet.text) - 5
    assert len(sheet._broken(words, 40, room, None)[-1].split()) == 1
    lines = sheet.lines(words, 40, room)
    assert len(lines) == 2 and " ".join(lines) == words and len(lines[-1].split()) > 3
    assert sheet.lines("Trà", 40, 1) == ["Trà"]


def test_only_a_much_narrower_picture_gets_more_table(studio):
    shot = Image.new("RGB", (400, 300), "#eeeeee")
    shot.paste("#aa0000", (100, 0, 300, 300))
    wide = studio[1].widened(shot, 1.6)
    assert wide.size == (480, 300) and wide.getpixel((2, 150)) == wide.getpixel((477, 150)) == (238, 238, 238)
    assert wide.crop((40, 0, 440, 300)).tobytes() == shot.tobytes()
    near = Image.new("RGB", (450, 300))
    assert studio[1].widened(near, 1.6) is near
    shot.paste("#c08040", (380, 60, 400, 90))                     # a stick that runs out of the picture
    assert studio[1].widened(shot, 1.6) is shot


def test_the_book_has_a_page_for_each_object_and_stops_at_an_old_picture(studio, tmp_path):
    book = studio[0]
    folder = tmp_path / "lung-deo"
    shutil.copytree(BRAND, folder)
    plan = json.loads((folder / "board/board.json").read_text(encoding="utf-8"))
    flats = -(-len(json.loads((folder / "brand.json").read_text(encoding="utf-8"))["surfaces"]) // 6)
    pages = book.Book(folder).build()
    assert len(pages) == 6 + len(plan["objects"]) + 1 + flats + len(plan["drawings"]) + 1
    drawn = subprocess.run(["rsvg-convert", "--unlimited", "-w", "60"], input=pages[-1].svg().encode(), capture_output=True, check=True).stdout
    assert drawn.startswith(b"\x89PNG")
    scene = folder / plan["objects"][-1]["scene"]
    scene.write_text(json.dumps({**json.loads(scene.read_text(encoding="utf-8")), "table": "#102030"}), encoding="utf-8")
    with pytest.raises(SystemExit, match="take it again"):
        book.Book(folder).build()


def test_a_box_gives_its_flat_size_and_its_folded_size(studio):
    words = studio[0].WORDS["en"]
    said = lambda size, flat: studio[2].measured(words, size, box(*flat)).replace("\u00a0", " ")
    assert said({"width": 78, "depth": 48, "height": 120}, (10, 10, 287.9, 266.4)) == "278 × 256 mm, 78 × 48 × 120 mm when folded"
    assert said({"width": 150, "height": 50}, (10, 10, 160, 60)) == "150 × 50 mm"


def test_a_size_is_never_broken_over_two_lines(studio):
    sheet = studio[1].Page(BRAND, 2400, 1800)
    size = studio[2].measured(studio[0].WORDS["en"], {"width": 78, "depth": 48, "height": 120}, box(0, 0, 268, 246))
    lines = sheet.lines(size + ", draft", 32, 400)
    assert len(lines) > 1 and all(line.count("×") in (0, 1, 2) for line in lines) and any("78\u00a0×\u00a048\u00a0×\u00a0120\u00a0mm" in line for line in lines)


def test_the_print_files_show_where_to_cut_and_where_to_fold(studio):
    sheet = studio[1].Page(BRAND, 2400, 1800)
    surface = next(s for s in sheet.data["surfaces"] if s["id"] == "tea-box")
    sheet.forme(surface["dieline"], 0, 0, 600, 600)
    cut, fold = (sheet.out[-1].split(f'stroke="{ink}"')[0].split('<path d="')[-1] for ink in ("#e6007e", "#0077c8"))
    assert cut.count("M") >= 1 and fold.count("M") >= 4 and "stroke-dasharray" in sheet.out[-1]


def test_a_mark_in_white_keeps_no_other_colour(studio):
    import base64
    sheet = studio[1].Page(BRAND, 2400, 1800)
    sheet.held("mark/master.svg", 0, 0, 600, 300, white=True)
    drawn = base64.b64decode(sheet.out[-1].split("base64,")[1].split('"')[0]).decode()
    assert set(part.split('"')[0] for part in drawn.split('fill="')[1:]) == {"#ffffff"}


def said_by(module, monkeypatch):
    told, say = [], module.Page.say
    monkeypatch.setattr(module.Page, "say", lambda self, x, y, words, *rest, **more: (told.append(words), say(self, x, y, words, *rest, **more))[1])
    return told


def test_the_first_page_can_be_a_picture_and_an_older_pack_can_stay_out(studio, monkeypatch):
    book, page, flats = studio
    made, told = book.Book(BRAND), said_by(page, monkeypatch)
    ids = [s["id"] for s in made.data["surfaces"] if "artwork" in s and "dieline" in s]
    made.plan = {**made.plan, "leave": ids[1:]}
    made.flats()
    names = [flats.short(made.data, s) for s in made.data["surfaces"]]
    assert len(made.pages) == 1 and [name for name in names if name in told] == names[:1]
    made.plan["front"] = {"scene": made.plan["objects"][0]["scene"]}
    made.cover()
    assert "data:image/jpeg" in "".join(made.pages[-1].out)


@pytest.mark.parametrize("many", (1, 9))
def test_a_long_list_of_proof_starts_higher_and_keeps_the_margin(studio, monkeypatch, many):
    book, page, _ = studio
    made, low, say = book.Book(BRAND), [], page.Page.say
    monkeypatch.setattr(page.Page, "say", lambda self, x, y, *rest, **more: (low.append((y, rest[0])), say(self, x, y, *rest, **more))[1])
    made.data = {**made.data, "foundation": {**made.data["foundation"], "proof": ["Trồng từ năm 2008, hái bằng tay mỗi sáng"] * many}}
    made.why()
    title = [y for y, words in low if words == made.words["proof"]]
    assert max(y for y, words in low if not words.isdigit()) <= book.H - book.SIDE
    assert (title[0] == 1180) == (many == 1)


def test_a_single_family_is_for_everything(studio):
    sheet = studio[1].Page(BRAND, 2400, 1800)
    sheet.data = {**sheet.data, "type": [{"family": "Inter", "role": "chu"}]}
    assert sheet.families(full=True) == [("Inter", "mọi chữ")]


def test_a_colour_without_ink_says_so(studio):
    sheet = studio[1].Page(BRAND, 2400, 1800)
    sheet.known = {"thread": {"role": "thread", "name": "Cam", "srgb": [1, 0.35, 0.08], "screen_only": True}}
    assert sheet.mix("thread") == "Không in"


@pytest.mark.parametrize("more, left", [({}, 1), ({"screen_only": True}, 0)])
def test_only_a_colour_that_is_printed_must_have_a_mix(studio, more, left):
    data = {"colours": [{"role": "thread", "name": "Cam", "srgb": [1, 0.35, 0.08], **more}]}
    lines = studio[1].needs.missing(BRAND, data, {"inks": ["thread"]}, "page")
    assert sum("has no `cmyk`" in line for line in lines) == left


def test_only_the_lines_on_the_page_are_named(studio, monkeypatch):
    book, page, _ = studio
    for brand, keep, folds in ((BRAND, "tea-box", True), (BRAND.parent / "cham-pha", "jar-label", False)):
        made, told = book.Book(brand), said_by(page, monkeypatch)
        made.plan = {**made.plan, "leave": [s["id"] for s in made.data["surfaces"] if s["id"] != keep]}
        made.flats()
        assert any(made.words["cut"] in line for line in told) and any(made.words["fold"] in line for line in told) == folds


def test_a_mixed_ink_names_the_nearest_process_colour(studio):
    salt = studio[1].Page(BRAND.parent / "cham-pha", 2400, 1800)
    assert "C5 M93 Y95" in salt.mix("chilli")


def test_the_screen_page_keeps_its_margins(studio):
    made = studio[0].Book(BRAND)
    made.screens()
    boxes = [[float(part.split(f'{side}="')[1].split('"')[0]) for side in ("x", "y", "width", "height")] for part in made.pages[-1].out if part.startswith("<image")]
    edge = studio[0].SIDE
    assert len(boxes) == 5 and all(x >= edge - 1 and x + w <= studio[0].W - edge + 1 and y + h <= studio[0].H - edge + 1 for x, y, w, h in boxes)


def test_the_maker_gets_a_page_for_each_measured_drawing(studio):
    made = studio[0].Book(BRAND)
    made.plan["drawings"] = [{"file": "mark/master.svg", "name": f"Piece {n}", "size": f"{n} mm"} for n in range(3)]
    made.plan["drawings"][1]["titled"] = True
    said, say = [], studio[1].Page.say
    studio[1].Page.say = lambda self, x, y, words, *rest, **more: (said.append(words), say(self, x, y, words, *rest, **more))
    try:
        made.drawings()
    finally:
        studio[1].Page.say = say
    assert len(made.pages) == 3 and said.count(made.words["units"]) == 3 and {"Piece 0", "Piece 2", "2 mm"} <= set(said)
    assert not {"Piece 1", "1 mm"} & set(said), "the drawing has its own title"


def test_equal_pieces_are_measured_one_by_one(studio):
    words, one = studio[0].WORDS["en"], box(0, 0, 90, 50)
    size = {"width": 200, "height": 50}
    assert studio[0].flats.measured(words, size, MultiPolygon([one, box(110, 0, 200, 50)])) == "2 pieces, 90\u00a0×\u00a050\u00a0mm each"
    assert studio[0].flats.measured(words, size, MultiPolygon([one, box(110, 0, 200, 30)])) == "whole sheet 200\u00a0×\u00a050\u00a0mm"
    assert studio[0].flats.measured(words, {"width": 90, "height": 50}, one) == "90\u00a0×\u00a050\u00a0mm"


def test_a_phrase_that_belongs_together_is_not_broken(studio):
    page = studio[1].Page(BRAND, 100, 100)
    words, room = "one range of motion two three four", page.width("range of motion", 40, page.text) + 1
    assert not any("range of motion" in line for line in page.lines(words, 40, room))
    page.together = ["range of motion"]
    assert "range\u00a0of\u00a0motion" in page.lines(words, 40, room)


def bare(folder):
    """A brand whose studio was never opened: no scene, no picture of an object, no screen set."""
    shutil.copytree(BRAND, folder)
    path = folder / "board/board.json"
    plan = json.loads(path.read_text(encoding="utf-8"))
    kept = {key: plan[key] for key in ("inks", "pattern", "sample", "open")}
    path.write_text(json.dumps(kept, ensure_ascii=False), encoding="utf-8")
    data = json.loads((folder / "brand.json").read_text(encoding="utf-8"))
    data["surfaces"] = data["surfaces"][:1]
    (folder / "brand.json").write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    return folder


def test_a_brand_without_studio_pictures_gets_its_page_and_its_book(studio, tmp_path):
    import board
    folder = bare(tmp_path / "bare")
    shot, _ = board.main(folder)
    with Image.open(shot) as seen:
        photo = seen.convert("RGB").crop((0, 0, seen.width, seen.height // 2))
    assert len(photo.getcolors(1 << 24)) > 50 and board.current(folder) == shot
    assert len(studio[0].Book(folder).build()) == 6 + 1 + 1                          # no object, no screen set, one page of print files, what is open
    art = folder / json.loads((folder / "brand.json").read_text())["surfaces"][0]["artwork"]
    art.write_text(art.read_text(encoding="utf-8").replace("</svg>", "<!-- moved --></svg>"), encoding="utf-8")
    assert board.current(folder) is None


def test_everything_that_is_missing_is_told_at_once(studio, tmp_path):
    folder = bare(tmp_path / "bare")
    data = json.loads((folder / "brand.json").read_text(encoding="utf-8"))
    data["taste"]["heroes"][0]["file"], role = "refs/gu.md", data["colours"][0].pop("cmyk") and data["colours"][0]["role"]
    del data["rules"]
    (folder / "refs").mkdir(exist_ok=True)
    (folder / "refs/gu.md").write_text("words", encoding="utf-8")
    (folder / "brand.json").write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    (folder / "board/board.json").write_text(json.dumps({"inks": [role], "screens": ["screen/none.png"]}), encoding="utf-8")
    with pytest.raises(SystemExit) as stop:
        studio[0].Book(folder)
    said = str(stop.value)
    for part in ("`rules`", "`pattern`", "`sample`", "`open`", f"colour {role} has no `cmyk`", "refs/gu.md", "screen/none.png", "the avatar and the cover"):
        assert part in said


def test_a_photo_can_be_the_first_hero(studio, tmp_path):
    folder = bare(tmp_path / "bare")
    Image.new("RGB", (80, 40), "#aa0000").save(folder / "photo.png")
    page = studio[1].Page(folder, 400, 300)
    assert page.held("photo.png", 0, 0, 200, 200) == (200, 100) and "data:image/png" in page.out[-1]


@pytest.mark.parametrize("name", ["board", "book", "pack"])
def test_help_is_an_answer(name):
    done = subprocess.run([sys.executable, str(ROOT / f"studio/{name}.py"), "--help"], capture_output=True, text=True)
    assert done.returncode == 0 and "BRAND" in done.stdout
    assert subprocess.run([sys.executable, str(ROOT / f"studio/{name}.py")], capture_output=True).returncode == 1


def told(pdf):
    """The text of a PDF in the order it was written, with every run of spaces and line ends as one space."""
    out = subprocess.run(["pdftotext", "-raw", str(pdf), "-"], capture_output=True, encoding="utf-8", check=True).stdout
    assert unicodedata.is_normalized("NFC", out)
    return " ".join(out.split())


@pytest.fixture
def poppler(has_rsvg):
    if not all(map(shutil.which, ("pdftotext", "pdftoppm", "pdffonts"))):
        pytest.skip("poppler is not installed")


def one_page(studio, page, room, layer=True):
    """One page as `book.main` writes it, or without its text."""
    room.mkdir()
    names, settings = studio[1].embedded(room, [font for *_, font in page.told])
    (room / "page.svg").write_text(page.svg(names if layer else None), encoding="utf-8")
    subprocess.run(["rsvg-convert", "--unlimited", "-f", "pdf", "-o", str(room / "page.pdf"), str(room / "page.svg")], check=True, env=settings)
    subprocess.run(["pdftoppm", "-r", "48", "-png", "-singlefile", str(room / "page.pdf"), str(room / "seen")], check=True)
    return room / "page.pdf", (room / "seen.png").read_bytes()


def printed(folder):
    """The sentences of the two records that the book prints."""
    data = json.loads((folder / "brand.json").read_text(encoding="utf-8"))
    plan = json.loads((folder / "board/board.json").read_text(encoding="utf-8"))
    base, mark, colours = data["foundation"], data["mark"], {c["role"]: c for c in data["colours"]}
    rows = [base["promise"], base["audience"], *base["proof"], *base["refuses"], data["taste"]["heroes"][0]["why"]]
    rows += [form["use"] for form in mark.get("forms", [])] + [plan.get("white", {}).get("line", "")]
    rows += [rule["statement"] for rule in data["rules"]] + data["taste"]["vetoes"] + plan["open"] + [plan["sample"]]
    rows += [one[key] for one in plan.get("objects", []) for key in ("name", "line")]
    rows += [row[key] for row in plan.get("drawings", []) if not row.get("titled") for key in ("name", "size")]
    for role in plan["inks"]:
        rows += [colours[role]["name"], "#" + "".join(f"{round(v * 255):02x}" for v in colours[role]["srgb"])]
    pairs = [p for p in data["pairs"] if p["use"] == "text" and {p["front"], p["back"]} <= set(colours)][:3]
    rows += [f"{colours[p['front']]['name'].lower()} trên {colours[p['back']]['name'].lower()}" for p in pairs]
    rows += [face["family"] for face in data["type"]]
    import flats
    rows += [flats.short(data, s) for s in data["surfaces"] if "artwork" in s and "dieline" in s and s["id"] not in plan.get("leave", [])]
    return [" ".join(row.split()) for row in rows if row]


@pytest.mark.parametrize("name", sorted(path.parent.name for path in ROOT.glob("examples/*/brand.json")))
def test_every_sentence_of_the_record_comes_back_from_the_pdf(studio, poppler, tmp_path, name):
    folder = ROOT / "examples" / name
    studio[0].main(folder, tmp_path / "book.pdf")
    said, wanted = told(tmp_path / "book.pdf"), printed(folder)
    assert len(wanted) > 20 and [row for row in wanted if unicodedata.normalize("NFC", row) not in said] == []
    assert out_of_order(said, reading(folder)) is None


def reading(folder):
    """What the book says from the first page to the last."""
    data = json.loads((folder / "brand.json").read_text(encoding="utf-8"))
    plan = json.loads((folder / "board/board.json").read_text(encoding="utf-8"))
    base = data["foundation"]
    rows = [base["promise"], base["audience"], *base["proof"], *base["refuses"], *(rule["statement"] for rule in data["rules"])]
    return rows + [one["line"] for one in plan.get("objects", [])] + plan["open"]


def out_of_order(said, rows):
    """The first row that does not come after the one before it."""
    at = 0
    for row in (unicodedata.normalize("NFC", " ".join(row.split())) for row in rows):
        at = said.find(row, at)
        if at < 0:
            return row
        at += len(row)


def test_words_in_the_wrong_order_are_seen():
    assert out_of_order("một hai ba", ["một", "ba"]) is None and out_of_order("một hai ba", ["ba", "một"]) == "một"


@pytest.mark.parametrize("font", ("examples/lung-deo/fonts/NationalPark-Regular.ttf", "fonts/ngay-ngan/variable/NgayNgan[wght].ttf"))
def test_marks_codes_and_numbers_come_back_with_the_layout_kept(studio, poppler, tmp_path, font):
    folder = bare(tmp_path / "bare")
    shutil.copyfile(ROOT / font, folder / "fonts/test.ttf")
    data = json.loads((folder / "brand.json").read_text(encoding="utf-8"))
    data["type"] = [{**data["type"][0], "file": "fonts/test.ttf"}]
    (folder / "brand.json").write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    page, rows = studio[1].Page(folder, 1200, 500), ("Con đường uốn khúc trong logo", "một tôm hai lá", "#235142", "C90 M45 Y75 K45, 80 °C, 9,0")
    for n, row in enumerate(rows):
        page.say(40, 90 + n * 90, row, 44)
    pdf = one_page(studio, page, tmp_path / "page")[0]
    out = subprocess.run(["pdftotext", "-layout", str(pdf), "-"], capture_output=True, encoding="utf-8", check=True).stdout
    assert unicodedata.is_normalized("NFC", out) and [line.strip() for line in out.splitlines() if line.strip()] == list(rows)


def test_the_text_changes_no_pixel_and_without_it_nothing_comes_back(studio, poppler, tmp_path):
    made = studio[0].Book(BRAND)
    made.why()
    page, promise = made.pages[0], made.data["foundation"]["promise"]
    held, seen = one_page(studio, page, tmp_path / "with")
    bare, before = one_page(studio, page, tmp_path / "without", layer=False)
    assert promise in told(held) and promise not in told(bare) and seen == before


def test_marks_typed_apart_come_back_composed(studio, poppler, tmp_path):
    page = studio[1].Page(BRAND, 600, 200)
    apart = unicodedata.normalize("NFD", "một tôm hai lá")
    page.say(20, 100, apart + "\u00a0150\u00a0×\u00a050 <&>", 30)
    assert "một tôm hai lá 150 × 50 <&>" in told(one_page(studio, page, tmp_path / "page")[0])


def test_a_variable_font_gives_its_words(studio, poppler, tmp_path):
    folder = bare(tmp_path / "bare")
    shutil.copyfile(ROOT / "fonts/ngay-ngan/variable/NgayNgan[wght].ttf", folder / "fonts/Ngay[wght].ttf")
    data = json.loads((folder / "brand.json").read_text(encoding="utf-8"))
    data["type"] = [{**face, "family": "Ngay Ngan", "file": "fonts/Ngay[wght].ttf"} for face in data["type"]]
    (folder / "brand.json").write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    studio[0].main(folder, tmp_path / "book.pdf")
    said = told(tmp_path / "book.pdf")
    assert data["foundation"]["promise"] in said and all(row["statement"] in said for row in data["rules"])
    fonts = subprocess.run(["pdffonts", str(tmp_path / "book.pdf")], capture_output=True, text=True, check=True).stdout.splitlines()[2:]
    assert fonts and all("BookFace0" in row and " yes " in row for row in fonts)


def test_a_drawing_with_live_text_stops_the_book(studio, tmp_path):
    folder = bare(tmp_path / "bare")
    master = folder / "mark/master.svg"
    master.write_text(master.read_text(encoding="utf-8").replace("</svg>", '<text x="1" y="9">Trà</text></svg>'), encoding="utf-8")
    with pytest.raises(SystemExit, match="mark/master.svg holds live text"):
        studio[0].main(folder, tmp_path / "book.pdf")
    assert not (tmp_path / "book.pdf").exists()


def test_without_a_grid_the_columns_stand_where_they_did(studio):
    import board
    at, side = board.places({})
    assert side == 72 and [wide for _, wide in at] == [470, 700, 460, 434]
    assert [round(x, 2) for x, _ in at] == [72, 606, 1370, 1894]
    made = studio[0].Book(BRAND)
    assert made.side == 130
    assert made.row(3, 80) == [(130 + n * ((2400 - 260 - 160) / 3 + 80), (2400 - 260 - 160) / 3) for n in range(3)]


def test_a_grid_moves_the_columns_of_the_page_and_the_book(studio, tmp_path):
    import board
    grid = {"columns": 12, "gutter": 24, "margin": 0.05}
    at, side = board.places({"grid": grid})
    step = (2400 - 240 - 11 * 24) / 12
    assert side == 120 and [round(x, 2) for x, _ in at] == [round(120 + n * 3 * (step + 24), 2) for n in range(4)]
    assert at[-1][0] + at[-1][1] == pytest.approx(2400 - 120)
    folder = bare(tmp_path / "bare")
    board.main(folder)
    path = folder / "board/board.json"
    path.write_text(json.dumps({**json.loads(path.read_text(encoding="utf-8")), "grid": grid}, ensure_ascii=False), encoding="utf-8")
    assert board.current(folder) is None
    made = studio[0].Book(folder)
    made.why()
    starts = {round(x, 2) for x, *_ in made.pages[0].told}
    assert starts == {round(120 + n * 4 * (step + 24), 2) for n in range(3)}


@pytest.mark.parametrize("grid, said", [
    ({"columns": 12, "gutter": 24}, "needs `columns`, `gutter` and `margin`"),
    ({"columns": 12, "gutter": 24, "margin": 100, "rows": 3}, "nothing else"),
    ({"columns": 0, "gutter": 24, "margin": 100}, "whole number"),
    ({"columns": 12, "gutter": -1, "margin": 100}, "0 or more"),
    ({"columns": 12, "gutter": 24, "margin": 0.4}, "leaves no room"),
    ({"columns": 12, "gutter": 300, "margin": 100}, "leaves no room"),
    ({"columns": 2, "gutter": 24, "margin": 100}, "4 blocks"),
    ({"columns": 4, "gutter": 180, "margin": 600}, "narrower than")])
def test_a_grid_that_cannot_be_laid_out_is_told(studio, grid, said):
    import board
    with pytest.raises(SystemExit, match=said):
        board.places({"grid": grid})
