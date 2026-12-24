"""A fact nobody has given yet has a named blank in the artwork. It may be shown and drafted, and it must never reach a press unseen."""
import pytest

from boxes import box, fixed_limits, lay  # noqa: F401
from design_os_brand import blanks, gates, record as rec, validation
from fontmaker import ALL, make

BLANK = {"panel": "front", "kind": "text", "x": 25, "y": 60, "size_mm": 4, "font": "body", "colour": "ink", "lines": ["Số công bố [SỐ CÔNG BỐ]", "[ĐỊA CHỈ]"]}
MARK = {"panel": "front", "kind": "mark", "x": 25, "y": 20, "width": 30}


@pytest.fixture
def open_box(box):
    make(box / "fonts/body.ttf", letters=[*ALL, "[", "]"])
    result = lay(box, items=[MARK, BLANK, {**BLANK, "y": 80, "lines": ["[ĐỊA CHỈ]"]}])
    assert result["ok"], result["findings"]
    return box, result


def test_each_blank_is_listed_once(open_box):
    folder, result = open_box
    assert result["surfaces"][0]["blanks"] == ["[SỐ CÔNG BỐ]", "[ĐỊA CHỈ]"]
    assert validation.open_lines(folder) == ["tea-box: [SỐ CÔNG BỐ], [ĐỊA CHỈ]"]


def test_an_unknown_in_the_record_is_told(box):
    lay(box)
    data = rec.load(box)
    data["unknown"] = ["giá bán"]
    rec.save(box, data)
    assert rec.problems(data) == [] and validation.open_lines(box) == ["unknown: giá bán"]


def test_the_packaging_gate_waits_for_every_blank(open_box, monkeypatch):
    folder, result = open_box
    monkeypatch.setattr(gates, "CHECKS", {**{gate: [] for gate in gates.GATES}, "packaging": ["artwork"]})
    for gate in ("foundation", "taste", "mark", "system"):
        gates.approve(folder, gate, "Jang", "Duyệt")
    gates.write_receipt(folder, "artwork", True, [], result)
    with pytest.raises(gates.GateError, match=r"2 blank\(s\).*SỐ CÔNG BỐ"):
        gates.approve(folder, "packaging", "Jang", "Duyệt")
    gates.write_receipt(folder, "artwork", True, [], lay(folder))
    assert gates.approve(folder, "packaging", "Jang", "Duyệt")["gate"] == "packaging"


@pytest.mark.parametrize("text, found", [("[HẠN DÙNG]", 1), ("50 g", 0), ("a [b] và [c]", 2), ("[", 0)])
def test_what_counts_as_a_blank(text, found):
    assert len(blanks.BLANK.findall(text)) == found
