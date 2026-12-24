import pytest

from boxes import BODY, box, fixed_limits, kinds, lay  # noqa: F401
from design_os_brand import artwork, limits, record as rec

MARK = {"panel": "front", "kind": "mark", "x": 25, "y": 20, "width": 30}


def words(size, colour="ink", text="Trà"):
    return {"panel": "front", "kind": "text", "x": 25, "y": 60, "size_mm": size, "font": "body", "colour": colour, "lines": [text]}


def recolour(folder, role, **values):
    data = rec.load(folder)
    for colour in data["colours"]:
        if colour["role"] == role:
            colour.pop("spot", None), colour.pop("cmyk", None), colour.update(values)
    rec.save(folder, data)


def test_one_ink_may_be_smaller_than_a_mix(box):
    assert lay(box, items=[MARK, words(2)])["ok"]
    recolour(box, "ink", cmyk=[60, 20, 50, 60])
    finding, = [f for f in artwork.check(box)["findings"] if f["kind"] == "text-size"]
    assert finding["limit_pt"] == 8 and finding["measured_pt"] == pytest.approx(5.67, abs=0.01)


def test_unknown_ink_count_takes_the_stricter_number(box):
    recolour(box, "ink")
    assert "text-size" in kinds(lay(box, items=[MARK, words(2)]))


def test_white_text_needs_the_larger_size(box):
    dark = [{"panels": BODY, "colour": "ink"}]
    white = {**MARK, "recolour": {"ink": "paper"}}
    assert lay(box, floods=dark, items=[white, words(3, "paper")])["ok"]
    assert kinds(lay(box, floods=dark, items=[white, words(2, "paper")])) == ["text-size"]


def test_contrast_is_measured_on_the_real_background(box):
    finding, = lay(box, items=[MARK, words(3, "sun")])["findings"]
    assert finding["kind"] == "contrast" and finding["limit"] == 4.5 and 2 < finding["measured"] < 3
    assert "contrast" not in kinds(lay(box, floods=[{"panels": BODY, "colour": "ink"}],
                                       items=[{**MARK, "recolour": {"ink": "paper"}}, words(3, "sun")]))


THIN = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 50"><rect width="100" height="20" fill="#1a3326"/>'
        '<rect y="21" width="100" height="28" fill="#1a3326"/><rect y="49.5" width="100" height="0.5" fill="#1a3326"/></svg>')


def test_thin_parts_and_gaps_follow_the_ink(box):
    (box / "mark/master.svg").write_text(THIN, encoding="utf-8")
    assert [(f["kind"], f["measured_mm"]) for f in lay(box, items=[MARK])["findings"]] == [("narrow-gap", 0.15)]
    recolour(box, "ink", cmyk=[60, 20, 50, 60])
    found = {f["kind"]: f for f in artwork.check(box)["findings"]}
    assert found["thin-part"]["limit_mm"] == 0.4 and found["thin-part"]["measured_mm"] == pytest.approx(0.15, abs=0.01)
    assert found["narrow-gap"]["limit_mm"] == 0.5 and found["narrow-gap"]["places"] == 2


def test_text_in_several_inks_without_a_sourced_size_asks_for_one_ink(box, monkeypatch):
    rows = {k: v for k, v in limits.table().items() if k != "smallest-text-several-inks"}
    monkeypatch.setattr(limits, "table", lambda: rows)
    recolour(box, "ink", cmyk=[60, 20, 50, 60])
    finding, = [f for f in lay(box, items=[MARK, words(8)])["findings"] if f["kind"] == "text-inks"]
    assert "one ink" in finding["advice"]


def test_text_that_crosses_two_colours_is_judged_on_the_worse_one(box):
    """Its middle stands on the light one, so this used to pass."""
    def cross(at):
        (box / "box/band.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 20"><rect width="10" height="20" fill="#1a3326"/></svg>', encoding="utf-8")
        band = {"panels": ["front"], "file": "box/band.svg", "x": at, "y": 48, "width": 10}
        return lay(box, scenes=[band], items=[MARK, words(6, text="Trà Mây")])
    assert kinds(cross(60)) == []
    result = cross(39)
    finding, = result["findings"]
    assert finding["kind"] == "contrast" and finding["measured"] == 1
    assert result["surfaces"][0]["closest"]["contrast"] == 1
