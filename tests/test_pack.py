import json
import shutil
from pathlib import Path

import pytest
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
BRAND = ROOT / "examples/cham-pha"


@pytest.fixture
def pack(monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT / "studio"))
    import pack
    monkeypatch.setattr(pack.book, "main", lambda brand, out: Path(out).write_bytes(b"%PDF-"))         # the book has its own tests
    return pack


@pytest.fixture
def brand(tmp_path):
    return Path(shutil.copytree(BRAND, tmp_path / "brand", ignore=shutil.ignore_patterns("__pycache__")))


def test_a_name_becomes_a_file_name_that_every_system_reads(pack):
    assert pack.plain("Đề can: Túi 24%") == "de-can-tui-24"


def test_everything_a_printer_and_a_maker_need_is_in_the_folder(pack, brand, tmp_path):
    out = tmp_path / "out"
    count = pack.Pack(brand, out).build()
    files = {file.relative_to(out).as_posix() for file in out.rglob("*") if file.is_file()}
    plan, data = json.loads((brand / "board/board.json").read_text()), json.loads((brand / "brand.json").read_text())
    assert count == len(files) == len((out / "SHA256SUMS").read_text().splitlines()) + 1
    assert {f"file-in/{s['id']}-draft.pdf" for s in data["surfaces"] if s["id"] not in plan.get("leave", [])} <= files
    assert {"logo/master.svg", "logo/master.png", "mau-va-chu/brand.tokens.json", "so-thuong-hieu.pdf", "to-tong-quan.jpg"} <= files
    assert len([name for name in files if name.startswith("ban-ve/")]) == len(plan["drawings"])
    assert any(name.endswith("OFL.txt") for name in files)
    first = (out / "DOC-TRUOC.md").read_text()
    assert "bản nháp, không đem in" in first and "logo, màu và chữ" in first and all(row in first for row in plan["open"])


def test_a_surface_that_lives_only_on_screens_needs_no_print_file(pack, brand, tmp_path):
    made = pack.Pack(brand, tmp_path)
    made.data["surfaces"].append({"id": "phone", "object": "Màn hình", "material": "screen"})
    made.prints()
    assert not list(tmp_path.rglob("phone*")) and not any("phone" in note for note in made.notes)


def test_the_large_render_is_found_by_what_it_shows(pack, tmp_path):
    shot = Image.linear_gradient("L").resize((400, 300)).convert("RGB")
    shot.resize((200, 150)).save(tmp_path / "small.jpg")
    shot.save(tmp_path / "any-name.png")
    shot.rotate(180).save(tmp_path / "other.png")
    assert pack.large(tmp_path / "small.jpg", [tmp_path / "other.png", tmp_path / "any-name.png"]).name == "any-name.png"
    assert pack.large(tmp_path / "small.jpg", [tmp_path / "other.png"]) is None


@pytest.mark.parametrize("fault, said", [
    (lambda brand: (brand / "print/pouch-draft.pdf").unlink(), "pouch has no print file"),
    (lambda brand: [file.unlink() for file in (brand / "fonts").glob("Bricolage*.txt")], "no licence text"),
    (lambda brand: Image.new("RGB", (90, 60)).save(brand / "board/board.jpg"), "older than the record"),
])
def test_a_folder_with_a_gap_is_not_handed_over(pack, brand, tmp_path, fault, said):
    fault(brand)
    with pytest.raises(SystemExit, match=said):
        pack.Pack(brand, tmp_path / "out").build()


def test_a_folder_that_holds_something_is_left_alone(pack, brand, tmp_path):
    (tmp_path / "out").mkdir()
    (tmp_path / "out/mine.txt").write_text("keep")
    with pytest.raises(SystemExit, match="not empty"):
        pack.Pack(brand, tmp_path / "out").build()
    assert [file.name for file in (tmp_path / "out").iterdir()] == ["mine.txt"]


def test_a_stop_halfway_leaves_nothing_behind(pack, brand, tmp_path):
    [file.unlink() for file in (brand / "fonts").glob("Bricolage*.txt")]
    with pytest.raises(SystemExit, match="no licence text"):
        pack.Pack(brand, tmp_path / "out").build()
    assert list((tmp_path / "out").iterdir()) == [] and [p.name for p in tmp_path.iterdir() if p.name.startswith("tmp")] == []


def test_the_printer_gets_a_page_of_their_own(pack, brand, tmp_path):
    made = pack.Pack(brand, tmp_path)
    made.prints()
    said = (tmp_path / "file-in/GUI-XUONG.md").read_text(encoding="utf-8")
    left = [s for s in made.data["surfaces"] if s["material"] != "screen" and s["id"] not in made.plan.get("leave", [])]
    assert all(f"`{s['id']}-draft.pdf`. BẢN NHÁP" in said for s in left) and said.count("- Mực:") == len(left) == said.count("- Cỡ tờ phẳng:")
    spots = {c["name"] for c in made.data["colours"] if "spot" in c}
    assert any(f"{name}: mực pha" in said for name in spots) and "Dieline" in said and "Xưởng xác nhận giúp" in said
    assert "Vật liệu: chưa chọn; các phép kiểm dùng giới hạn của nhãn dán" in said              # a bamboo pick is not a label


def test_no_pictures_are_promised_when_there_are_none(pack, brand, tmp_path):
    made = pack.Pack(brand, tmp_path)
    made.plan = {**made.plan, "objects": [], "front": {"file": "x.svg"}}
    made.pictures(), made.first()
    said = (tmp_path / "DOC-TRUOC.md").read_text(encoding="utf-8")
    assert not (tmp_path / "anh").exists() and "`anh`" not in said and "Chưa có ảnh sản phẩm." in said


def test_what_a_brand_has_beyond_its_packs_goes_in_too(pack, tmp_path):
    source = Path(shutil.copytree(ROOT / "examples/lung-deo", tmp_path / "brand"))
    data = json.loads((source / "brand.json").read_text(encoding="utf-8"))
    (source / "web").mkdir()
    (source / "web/index.html").write_text('<img src="../goods/mug.jpg" alt="Ly"><img src="https://example.com/a.jpg">', encoding="utf-8")
    data["places"]["seen_in"] = [{"id": "web", "kind": "page", "file": "web/index.html"}]
    (source / "brand.json").write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    out = tmp_path / "out"
    made = pack.Pack(source, out)
    out.mkdir()
    made.more = pack.pack_more.fill(made)
    files = {file.relative_to(out).as_posix() for file in out.rglob("*") if file.is_file()}
    table = json.loads((source / data["launch"]).read_text(encoding="utf-8"))
    assert {f"do-dung/{thing['id']}-{one['id']}.svg" for thing in data["goods"] for one in thing["prints"]} <= files
    carried = [name for post in table["posts"] for name in post["pictures"]]                  # some of them stand outside `launch`
    assert {f"ra-mat/{name}" for name in [*(row["file"] for row in table["pictures"]), *carried]} <= files and {"chuyen-dong/mark.svg", "chuyen-dong/mark.mp4", "chuyen-dong/film.mp4"} <= files
    assert {"trang/web/index.html", "trang/goods/mug.jpg"} <= files                            # the page finds its pictures where it looks for them
    maker, posts = (out / "do-dung/GUI-XUONG.md").read_text(encoding="utf-8"), (out / "ra-mat/LICH-DANG.md").read_text(encoding="utf-8")
    assert all(line in maker for thing in data["goods"] for line in thing["ask_the_maker"]) and "Xưởng cho biết vùng in lớn nhất" in maker and "chuyển nhiệt" in maker
    assert all(need in posts for post in table["posts"] for need in post["needs"]) and "[GIÁ]" in posts
    made.first()
    assert "mở `trang/web/index.html`" in (out / "DOC-TRUOC.md").read_text(encoding="utf-8")


@pytest.mark.parametrize("gone, said", [("launch/story.jpg", "studio/launch.py"), ("motion/mark.svg", "studio/motion.py"), ("film/film.mp4", "studio/film.py")])
def test_a_missing_part_beyond_the_packs_names_the_tool_that_makes_it(pack, tmp_path, gone, said):
    source = Path(shutil.copytree(ROOT / "examples/lung-deo", tmp_path / "brand"))
    (source / gone).unlink()
    (tmp_path / "out").mkdir()
    with pytest.raises(SystemExit, match=said):
        pack.pack_more.fill(pack.Pack(source, tmp_path / "out"))


def test_a_brand_with_only_packs_gets_none_of_these_folders(pack, brand, tmp_path):
    made = pack.Pack(brand, tmp_path)
    for part in ("goods", "launch", "motion", "places"):
        made.data.pop(part, None)
    assert pack.pack_more.fill(made) == {} and not any((tmp_path / name).exists() for name in ("do-dung", "ra-mat", "chuyen-dong", "trang"))


def test_every_picture_of_every_post_is_handed_over_under_a_name_of_its_own(pack, tmp_path):
    source = Path(shutil.copytree(ROOT / "examples/lung-deo", tmp_path / "brand"))
    table = json.loads((source / "launch/launch.json").read_text(encoding="utf-8"))
    for name, colour in (("launch/facebook/cover.jpg", "red"), ("launch/instagram/cover.jpg", "blue"), ("photos/hand.jpg", "green")):
        (source / name).parent.mkdir(parents=True, exist_ok=True)
        Image.new("RGB", (8, 8), colour).save(source / name)
    table["pictures"] = [{**table["pictures"][0], "file": f"launch/{channel}/cover.jpg"} for channel in ("facebook", "instagram")]
    for post, name in zip(table["posts"], ("launch/facebook/cover.jpg", "launch/instagram/cover.jpg", "photos/hand.jpg")):
        post["pictures"] = [name]
    table["posts"] = table["posts"][:3]
    (source / "launch/launch.json").write_text(json.dumps(table, ensure_ascii=False), encoding="utf-8")
    out = tmp_path / "out"
    out.mkdir()
    made = pack.Pack(source, out)
    made.names = {**made.names, "launch": "ra-mat"}
    pack.pack_more._launch(made, pack.pack_more.NAMES[made.language])
    named = [line.strip("- `") for line in (out / "ra-mat/LICH-DANG.md").read_text(encoding="utf-8").splitlines() if line.startswith("- `")]
    assert sorted(named) == ["launch/facebook/cover.jpg", "launch/instagram/cover.jpg", "photos/hand.jpg"]
    assert all((out / "ra-mat" / name).read_bytes() == (source / name).read_bytes() for name in named)
    (source / "photos/hand.jpg").unlink()
    with pytest.raises(SystemExit, match="carries photos/hand.jpg, and the brand folder has no such file"):
        pack.pack_more._launch(made, pack.pack_more.NAMES[made.language])
