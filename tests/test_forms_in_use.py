"""The form of the mark that a surface names is the one that is shown, copied, and bound to a receipt."""
import json
import shutil

import pytest
from PIL import Image, ImageChops

from design_os_brand import assemble, checks, compose, gates, pictures, proof, record as rec
from shipped import LABEL, change, copy, needs_press, surface_of

SEAL = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 40 40"><rect width="40" height="40" fill="{ink}"/></svg>'


@pytest.fixture
def brand(tmp_path):
    """An example whose surface uses a plain square, in the first ink of the brand, as its mark."""
    folder = copy(LABEL, tmp_path)
    red, green, blue = rec.load(folder)["colours"][0]["srgb"]
    (folder / "mark/seal.svg").write_text(SEAL.format(ink="#%02x%02x%02x" % tuple(round(v * 255) for v in (red, green, blue))), encoding="utf-8")

    def use(data):
        data["mark"]["forms"] = [{"id": "seal", "file": "mark/seal.svg", "use": "small packs"}]
        data["surfaces"][0].update(mark_form="seal", mark_width_mm=20)
    change(folder, rec.FILE, use)
    change(folder, surface_of(folder)["layout"], lambda d: [i.pop("recolour", None) or i.update(width=20) for i in d["items"] if i["kind"] == "mark"])
    compose.write(folder, surface_of(folder)["id"])
    return folder


@pytest.mark.parametrize("name", ["mark", "artwork"])
def test_a_receipt_reads_every_form(brand, name):
    assert {"mark/seal.svg", rec.load(brand)["mark"]["master"]} <= set(checks._files(rec.load(brand), name))


def test_a_changed_form_makes_the_receipt_old(brand):
    checks.run_check(brand, "mark")
    gates._require_receipt(brand, rec.load(brand), "mark")
    with open(brand / "mark/seal.svg", "a", encoding="utf-8") as drawing:
        drawing.write("\n")
    with pytest.raises(gates.GateError, match="older than the files"):
        gates._require_receipt(brand, rec.load(brand), "mark")


@needs_press
def test_a_built_folder_gets_every_form(brand, tmp_path):
    spec = json.loads(json.dumps(assemble.spec_of(brand, "x")))
    assemble.build(spec, brand, tmp_path / "new")
    assert (tmp_path / "new/mark/seal.svg").read_bytes() == (brand / "mark/seal.svg").read_bytes()
    (brand / "mark/seal.svg").unlink()
    with pytest.raises(assemble.SpecError, match="mark/seal.svg"):
        assemble.build(spec, brand, tmp_path / "other")


def test_the_proof_sheet_shows_the_form_at_its_size(brand, monkeypatch):
    seen = []
    monkeypatch.setattr(proof.svg, "read", lambda path, read=proof.svg.read: seen.append(path.name) or read(path))
    data, words = rec.load(brand), proof.WORDS["en"]
    sheet = proof._Sheet(rec.inside(brand, data["type"][-1]["file"]), "en")
    proof._mark(sheet, brand, data, data["surfaces"][0], words, (20, 20))
    assert seen == ["seal.svg"]


@needs_press
@pytest.mark.skipif(any(not shutil.which(n) for n in pictures.NEEDS), reason="librsvg or Poppler is missing")
def test_strangers_see_the_form_and_the_master(brand, tmp_path):
    ident = surface_of(brand)["id"]
    assert all(ok for _, ok, _ in pictures.look(brand, ident, tmp_path / "sheet.png"))
    both = Image.open(tmp_path / f"{ident}-strangers.png").convert("L")
    one = both.height // 2
    square = both.crop((0, 0, both.width // len(pictures.TURNS), one)).point(lambda v: 255 if v < 128 else 0)
    left, top, right, bottom = square.getbbox()
    assert abs((right - left) - (bottom - top)) <= 2 and square.crop((left, top, right, bottom)).histogram()[255] > 0.98 * (right - left) * (bottom - top)
    assert ImageChops.difference(both.crop((0, 0, both.width, one)), both.crop((0, one, both.width, 2 * one))).getbbox()
