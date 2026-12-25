"""What the picture studio is given: the same folded pack and the same artwork file as the checks and the printer."""
import importlib.util
import json
import re
from pathlib import Path

import pytest
from PIL import Image

from design_os_brand import compose, record as rec
from test_poses import DEEP, HIGH, SHUT, WIDE, put

ROOT = Path(__file__).parents[1]
spec = importlib.util.spec_from_file_location("studio_export", ROOT / "studio/export.py")
export = importlib.util.module_from_spec(spec)
spec.loader.exec_module(export)


def scene(brand, poses=(SHUT,), **item):
    (brand / "box/poses.json").write_text(json.dumps({"poses": list(poses)}), encoding="utf-8")
    (brand / "scene.json").write_text(json.dumps({"size": [10, 10], "items": [{"pack": "box/poses.json", **item}]}), encoding="utf-8")
    export.main(brand, brand / "scene.json", brand / "out")
    return json.loads((brand / "out/ready.json").read_text(encoding="utf-8"))


def test_the_pack_and_its_artwork_reach_the_table_at_true_size(brand):
    put(brand)
    ready = scene(brand)
    panels = {p["name"]: p for p in ready["items"][0]["folded"][0]["panels"]}
    spots = [[round(v, 3) for v in c["space"]] for p in panels.values() for c in p["rings"][0]]
    assert [max(s[i] for s in spots) for i in range(3)] == [WIDE, DEEP, HIGH]
    assert len(panels["front"]["rings"]) == 2, "the window is an opening"
    art = ready["art"]["sleeve"]
    assert Path(art["file"]).stat().st_size > 0 and art["page"][3] == HIGH


def test_both_sides_of_a_fold_share_their_corners(brand):
    put(brand)
    front, right = (next(p for p in scene(brand)["items"][0]["folded"][0]["panels"] if p["name"] == n) for n in ("front", "right"))
    on = [{tuple(round(v, 3) for v in c["space"]) for c in p["rings"][0] if c["fold"]} for p in (front, right)]
    assert on[0] & on[1] == {(WIDE, 0, 0), (WIDE, 0, HIGH)}


def test_a_pack_that_does_not_close_is_not_photographed(brand):
    put(brand, back=36)
    with pytest.raises(SystemExit, match="does not close"):
        scene(brand)


def test_a_position_nobody_wrote_and_a_surface_without_artwork_say_so(brand):
    put(brand)
    with pytest.raises(SystemExit, match="it has shut"):
        scene(brand, pose="open")
    data = rec.load(brand)
    del data["surfaces"][0]["artwork"]
    rec.save(brand, data)
    with pytest.raises(SystemExit, match="no artwork file yet"):
        scene(brand)


def test_board_without_ink_is_paper_and_not_a_hole(brand):
    put(brand)
    art = brand / "box/sleeve-art.svg"
    art.write_text(re.sub(r"<path [^>]*/>", '<path d="M0 0H10V10H0Z" fill="#112233"/>', art.read_text(encoding="utf-8")), encoding="utf-8")
    image = Image.open(scene(brand)["art"]["sleeve"]["file"]).convert("RGBA")
    paper = tuple(int(compose.hex_of(next(c["srgb"] for c in rec.load(brand)["colours"] if c["role"] == "paper"))[i:i + 2], 16) for i in (1, 3, 5))
    assert image.getpixel((5, 5)) == (0x11, 0x22, 0x33, 255)
    assert image.getpixel((image.width - 5, image.height - 5)) == (*paper, 255)


@pytest.mark.parametrize("item, says", [({"good": "shirt"}, "shows nothing"), ({"goods": "shirt"}, "no colour has the role gold")])
def test_a_scene_that_shows_nothing_or_a_colour_nobody_wrote_says_so(brand, item, says):
    edited = rec.load(brand)
    edited["goods"] = [{"id": "shirt", "object": "A shirt", "kind": "shirt", "use": "Worn", "colour": "gold", "prints": []}]
    rec.save(brand, edited)
    (brand / "scene.json").write_text(json.dumps({"items": [item]}), encoding="utf-8")
    with pytest.raises(SystemExit, match=says):
        export.main(brand, brand / "scene.json", brand / "out")


@pytest.mark.parametrize("page", ['viewBox="0,0,34,24"', "viewBox='0 0 34 24'"])
def test_a_page_is_read_however_it_is_written(tmp_path, page):
    (tmp_path / "a.svg").write_text(f'<svg xmlns="http://www.w3.org/2000/svg" {page}/>', encoding="utf-8")
    assert export.page_of(tmp_path / "a.svg") == [0, 0, 34, 24]
