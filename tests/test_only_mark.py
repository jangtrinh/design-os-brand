"""A stamp or a sign carries nothing but the mark. The brand can finish without a dieline, and nothing passes without a word about it."""
import pytest

from design_os_brand import checks, cli, gates, kit, mark, record as rec

MARK = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 50"><rect width="100" height="50" fill="#1a3326"/></svg>'
STAMP = {"id": "stamp", "object": "A rubber stamp", "material": "uncoated-board", "process": "flexo", "mark_width_mm": 40, "only_mark": "it stamps the bags at the stall"}


@pytest.fixture
def stall(brand, edit):
    """A brand that has a stamp and no pack."""
    (brand / "mark/master.svg").write_text(MARK, encoding="utf-8")
    edit(brand, lambda d: d.update(surfaces=[dict(STAMP)]))
    return brand


def test_a_stamp_needs_no_artwork_and_the_check_says_why(stall, capsys):
    assert cli.main(["-C", str(stall), "artwork"]) == 0
    said = capsys.readouterr().out
    assert "stamp: only the mark goes on it, it stamps the bags at the stall" in said and "not verified: nothing in the record has artwork of its own" in said
    assert "artwork" in checks.ready(rec.load(stall)) and gates.empty(rec.load(stall), "packaging") == []


def test_the_mark_on_a_stamp_is_still_measured(stall, edit):
    (stall / "mark/master.svg").write_text(MARK.replace("</svg>", '<rect x="10" y="20" width="60" height="0.1" fill="#ffffff"/></svg>'), encoding="utf-8")
    assert not mark.audit(stall)["ok"]


def test_a_box_beside_the_stamp_still_waits_for_its_artwork(stall, edit):
    edit(stall, lambda d: d["surfaces"].append({"id": "box", "object": "A box", "material": "coated-board", "process": "offset", "mark_width_mm": 40}))
    assert "artwork" not in checks.ready(rec.load(stall))
    with pytest.raises(rec.RecordError, match="artwork"):
        checks.run_check(stall, "artwork")
    assert gates.empty(rec.load(stall), "packaging")


@pytest.mark.parametrize("more", [{"artwork": "box/artwork.svg"}, {"layout": "box/layout.json"}])
def test_only_the_mark_and_artwork_of_its_own_exclude_each_other(stall, edit, more):
    edit(stall, lambda d: d["surfaces"][0].update(more))
    assert any("/surfaces/0/only_mark" in line for line in rec.problems(rec.load(stall)))


def test_a_brand_that_lives_on_screens_only_gets_an_answer_from_every_check(stall, edit, capsys):
    edit(stall, lambda d: d.update(surfaces=[{"id": "app", "object": "An app", "material": "screen", "mark_width_mm": 20}]))
    for name in ("mark", "artwork"):
        assert cli.main(["-C", str(stall), name]) == 0
        assert "not verified" in capsys.readouterr().out


def test_the_kit_tells_what_nobody_measured_about_a_drawing(stall, edit):
    (stall / "drawings").mkdir()
    (stall / "drawings/bean.svg").write_text(MARK, encoding="utf-8")
    edit(stall, lambda d: d.update(drawings=[{"id": "bean", "file": "drawings/bean.svg", "kind": "drawing", "job": "Shows what is inside", "used_on": ["stamp"]}]))
    assert any("whether drawings/bean can be seen where `used_on` says" in line for line in kit.check(stall)["told"])
