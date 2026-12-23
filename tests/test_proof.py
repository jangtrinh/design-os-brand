import re
from math import sin
from xml.etree import ElementTree

import pytest

from design_os_brand import compose, dieline, folded, proof, record as rec
from shipped import BOX, FOLDERS, LABEL, change, copy, surface_of

def words(path):
    return [t.text for t in ElementTree.parse(path).iter("{http://www.w3.org/2000/svg}title")]


@pytest.mark.parametrize("source", FOLDERS, ids=lambda folder: folder.name)
def test_the_sheet_is_complete_and_stands_alone(source, tmp_path):
    folder = copy(source, tmp_path)
    path = proof.make(folder, surface_of(folder)["id"])
    text = path.read_text(encoding="utf-8")
    assert not re.search(r'(?:href|src)="(?!#)|<text|<image', text)
    ids = re.findall(r'id="([^"]+)"', text)
    assert len(ids) == len(set(ids)) and set(re.findall(r'(?:href="#|url\(#)([^")]+)', text)) <= set(ids)


def test_the_sheet_counts_open_findings_in_its_heading(tmp_path):
    folder = copy(LABEL, tmp_path)
    surface = surface_of(folder)
    change(folder, surface["layout"], lambda plan: plan["items"][3].update(x=0.5))
    compose.write(folder, surface["id"])
    said = words(proof.make(folder, surface["id"]))
    assert any(w.endswith("chỗ phải sửa") for w in said) and "Đạt mọi phép kiểm" not in said


def test_an_unmeasured_press_never_reads_as_a_pass(tmp_path):
    folder = copy(BOX, tmp_path)
    data = rec.load(folder)
    del data["surfaces"][0]["press"]
    rec.save(folder, data)
    said = words(proof.make(folder, surface_of(folder)["id"]))
    assert "Đạt mọi phép kiểm" not in said and "chưa đo được" in said


def test_spot_inks_have_no_total_ink_or_shift(tmp_path):
    folder = copy(LABEL, tmp_path)
    said = words(proof.make(folder, surface_of(folder)["id"]))
    assert "Tổng mực cao nhất" not in said and "mực pha" in said


def label(width, height, tmp_path):
    size = {"width": width, "height": height}
    (tmp_path / "cut.svg").write_text(dieline.generate("flat-label", size), encoding="utf-8")
    return dieline.read(tmp_path / "cut.svg", "flat-label", size)


def test_a_round_pack_shows_half_of_its_label(tmp_path):
    drawn, (left, top, right, bottom) = folded.around(label(170, 50, tmp_path), 54)
    assert (left, top, right, bottom) == pytest.approx((-27, 0, 27, 50))
    ends = [float(x) + float(w) for x, w in re.findall(r'<rect x="([-\d.]+)" y="0" width="([-\d.]+)"', drawn)]
    assert max(ends) <= 27.001


def test_a_short_label_does_not_reach_the_side_of_the_jar(tmp_path):
    _, (left, _, right, _) = folded.around(label(40, 50, tmp_path), 54)
    assert right == pytest.approx(27 * sin(20 / 27)) and left == -right
