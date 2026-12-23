import pytest

from design_os_brand import limits, mark, record as rec

LIMITS = {"smallest-part-coated-board": 0.2, "smallest-gap-coated-board": 0.3,
          "smallest-part-uncoated-board": 0.4, "smallest-gap-uncoated-board": 0.6}


@pytest.fixture(autouse=True)
def fixed_limits(monkeypatch):
    rows = {k: {"id": k, "value": str(v), "compare": "at-least", "basis": "standard", "claims": ["test"]} for k, v in LIMITS.items()}
    monkeypatch.setattr(limits, "table", lambda: rows)


def put(folder, body, width_mm=30, material="coated-board"):
    text = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 50">{body}</svg>'
    (folder / "mark/master.svg").write_text(text, encoding="utf-8")
    data = rec.load(folder)
    data["surfaces"][0].update(mark_width_mm=width_mm, material=material)
    rec.save(folder, data)


SOLID = '<rect width="100" height="50" fill="#112233"/>'


def test_solid_mark_passes(brand):
    put(brand, SOLID)
    result = mark.audit(brand)
    row = result["surfaces"][0]
    assert result["ok"] and row["findings"] == [] and row["narrowest_gap_mm"] is None
    assert row["thinnest_part_mm"] == pytest.approx(15, abs=0.1)


def test_gap_below_the_limit_is_reported_in_millimetres(brand):
    put(brand, '<rect width="49.5" height="50" fill="#112233"/><rect x="50" width="50" height="50" fill="#112233"/>')
    result = mark.audit(brand)
    finding, = result["surfaces"][0]["findings"]
    assert not result["ok"] and finding["kind"] == "gap"
    assert finding["width_mm"] == pytest.approx(0.15, abs=0.01) and finding["limit_mm"] == 0.3
    assert finding["x_mm"] == pytest.approx(14.9, abs=0.1)
    assert result["surfaces"][0]["narrowest_gap_mm"] == pytest.approx(0.15, abs=0.01)


def test_same_mark_passes_when_it_is_printed_larger(brand):
    put(brand, '<rect width="49.5" height="50" fill="#112233"/><rect x="50" width="50" height="50" fill="#112233"/>', 90)
    assert mark.audit(brand)["surfaces"][0]["findings"] == []


def test_kraft_needs_more_than_coated_board(brand):
    body = '<rect width="48.7" height="50" fill="#112233"/><rect x="50" width="50" height="50" fill="#112233"/>'
    put(brand, body)
    assert mark.audit(brand)["surfaces"][0]["findings"] == []
    put(brand, body, material="uncoated-board")
    assert len(mark.audit(brand)["surfaces"][0]["findings"]) == 1


def test_light_line_on_a_dark_shape_is_a_thin_part(brand):
    put(brand, SOLID + '<rect x="10" y="20" width="80" height="0.5" fill="#ffffff"/>')
    finding, = mark.audit(brand)["surfaces"][0]["findings"]
    assert finding["kind"] == "part" and finding["colour"] == "#ffffff"


def test_covered_shape_does_not_count(brand):
    put(brand, '<rect x="10" y="20" width="80" height="0.5" fill="#ffffff"/>' + SOLID)
    assert mark.audit(brand)["surfaces"][0]["findings"] == []


def test_two_colours_side_by_side_leave_no_gap(brand):
    put(brand, '<rect width="50" height="50" fill="#112233"/><rect x="50" width="50" height="50" fill="#ddaa33"/>')
    assert mark.audit(brand)["ok"]


def test_smallest_screen_size_is_measured_but_not_judged(brand):
    put(brand, '<rect width="97" height="50" fill="#112233"/><rect x="99" width="1" height="50" fill="#112233"/>', 300)
    result = mark.audit(brand)
    assert result["ok"] and result["screen"]["width_px"] == 24
    assert result["screen"]["thinnest_part_px"] == pytest.approx(0.24, abs=0.01)
    assert result["screen"]["narrowest_gap_px"] == pytest.approx(0.48, abs=0.01)
    assert "by eye" in result["screen"]["note"]


def test_printers_own_number_wins_and_is_named(brand):
    put(brand, '<rect width="49.5" height="50" fill="#112233"/><rect x="50" width="50" height="50" fill="#112233"/>')
    data = rec.load(brand)
    data["surfaces"][0]["printer_limits"] = [{"limit": "smallest-gap", "value": 0.1, "evidence": "Printer sheet, page 2"}]
    rec.save(brand, data)
    row = mark.audit(brand)["surfaces"][0]
    assert row["findings"] == [] and row["limits"]["gap"]["evidence"] == "Printer sheet, page 2"


def test_missing_number_stops_the_check(brand, monkeypatch):
    put(brand, SOLID)
    monkeypatch.setattr(limits, "table", lambda: {})
    with pytest.raises(limits.LimitError, match="ask the printer"):
        mark.audit(brand)


def test_picture_marks_each_place(brand):
    put(brand, '<rect width="49.5" height="50" fill="#112233"/><rect x="50" width="50" height="50" fill="#112233"/>')
    picture = mark.picture(brand, mark.audit(brand))
    assert picture.count("<circle") == 1 and "gap 0.150 mm, needs 0.30 mm" in picture


def test_empty_mark_is_an_error(brand):
    put(brand, "")
    with pytest.raises(mark.MarkError, match="nothing"):
        mark.audit(brand)
