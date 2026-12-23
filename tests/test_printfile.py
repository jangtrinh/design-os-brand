import re
import shutil
import subprocess
import zlib

import pytest
from PIL import Image, ImageChops

from boxes import BODY, box, fixed_limits, lay  # noqa: F401
from design_os_brand import printfile, record as rec

MARK = {"panel": "front", "kind": "mark", "x": 25, "y": 20, "width": 30}
SMALL = {"panel": "front", "kind": "text", "x": 25, "y": 60, "size_mm": 3, "font": "body", "colour": "ink", "lines": ["Trà"]}
LARGE = {**SMALL, "y": 80, "size_mm": 6}


@pytest.fixture
def made(box):
    assert lay(box, items=[MARK, SMALL, LARGE])["ok"]
    return printfile.write(box, "tea-box", draft=True)


def parts(path):
    raw = path.read_bytes()
    stream = re.search(rb"stream\n(.*?)\nendstream", raw, re.S).group(1)
    return raw.decode("latin-1"), zlib.decompress(stream).decode("ascii")


def test_exact_inks_reach_the_file(made):
    raw, body = parts(made)
    assert "0 0 0 1 k" in body and " rg" not in body and "/Separation /Sun#20ink /DeviceCMYK" in raw


def test_dieline_is_a_spot_ink_that_overprints_on_its_own_layer(made):
    raw, body = parts(made)
    cut = body[body.index("/L1 BDC"):body.index("EMC", body.index("/L1 BDC"))]
    assert "/Over gs" in cut and " SCN" in cut and "/Separation /Dieline" in raw and "/Separation /Crease" in raw
    assert "/OP true /op true" in raw


def test_small_black_text_overprints_and_large_does_not(made):
    rows = [line for line in parts(made)[1].splitlines() if "0 0 0 1 k" in line]
    assert [line.split()[0] for line in rows if len(line) > 0].count("/Over") == 1


def test_trim_and_bleed_boxes(made):
    raw = parts(made)[0]
    trim, bleed = ([float(v) for v in re.search(rf"/{n} \[([^\]]+)\]", raw).group(1).split()] for n in ("TrimBox", "BleedBox"))
    assert [round((t - b) / 72 * 25.4, 2) for t, b in zip(trim, bleed)] == [3, 3, -3, -3]


def test_nothing_leaves_with_an_open_finding(box):
    lay(box, items=[{**MARK, "width": 20}])
    with pytest.raises(printfile.PrintError, match="1 finding"):
        printfile.write(box, "tea-box", draft=True)
    assert not (box / "print/tea-box-draft.pdf").exists()


def test_no_ink_mix_no_file(box):
    data = rec.load(box)
    data["colours"][0].pop("cmyk")
    rec.save(box, data)
    lay(box, items=[MARK, LARGE])
    with pytest.raises(printfile.PrintError, match="no ink mix for ink"):
        printfile.write(box, "tea-box", draft=True)


def test_the_same_input_gives_the_same_bytes(box, made):
    first = made.read_bytes()
    assert printfile.write(box, "tea-box", draft=True).read_bytes() == first


def test_the_page_looks_like_the_artwork(box, made, tmp_path, has_rsvg):
    if not shutil.which("pdftoppm"):
        pytest.skip("pdftoppm is not installed")
    subprocess.run(["pdftoppm", "-r", "50.8", "-gray", "-singlefile", str(made), str(tmp_path / "pdf")], check=True)
    subprocess.run(["rsvg-convert", "-b", "white", "-w", str(Image.open(tmp_path / "pdf.pgm").width), str(box / "box/artwork.svg"),
                    "-o", str(tmp_path / "svg.png")], check=True)
    one = Image.open(tmp_path / "pdf.pgm").convert("L").point(lambda v: 255 if v < 80 else 0)
    two = Image.open(tmp_path / "svg.png").convert("L").resize(one.size).point(lambda v: 255 if v < 80 else 0)
    different = sum(ImageChops.difference(one, two).histogram()[128:])
    assert sum(two.histogram()[128:]) > 1000 and different < 0.1 * sum(two.histogram()[128:])


def test_a_final_file_needs_the_packaging_approval(box):
    assert lay(box, items=[MARK, LARGE])["ok"]
    with pytest.raises(printfile.PrintError, match="packaging is blocked"):
        printfile.write(box, "tea-box")
