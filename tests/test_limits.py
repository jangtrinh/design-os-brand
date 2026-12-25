import re
import subprocess
import sys
from pathlib import Path

import pytest

from design_os_brand import limits, record as rec

ROOT = Path(__file__).parents[1]
MATERIALS = ["coated-board", "uncoated-board", "corrugated-board", "adhesive-label"]


def test_the_shipped_table_is_the_pack():
    done = subprocess.run([sys.executable, str(ROOT / "scripts/limits_from_pack.py"), "--check"], capture_output=True, text=True)
    assert done.returncode == 0, done.stdout + done.stderr


def test_every_number_names_a_publisher_and_a_page():
    for row in limits.table().values():
        assert float(row["value"]) > 0 and row["claims"], row["id"]
        assert all(s["publisher"] and s["url"].startswith("https://") for s in row["sources"]), row["id"]


@pytest.mark.parametrize("material", MATERIALS)
@pytest.mark.parametrize("name", ["smallest-part", "smallest-gap", "smallest-text", "smallest-part-several-inks",
                                  "smallest-gap-several-inks", "smallest-text-several-inks", "total-ink", "bleed", "safe-from-cut"])
def test_each_material_has_each_number(name, material):
    process = "offset"
    if (name, material) == ("smallest-text-several-inks", "corrugated-board"):
        name = "smallest-text-white"
    if material == "corrugated-board" and name in ("smallest-part", "smallest-gap", "smallest-text", "smallest-text-white", "bleed", "safe-from-cut"):
        process = "digital"
    if material == "corrugated-board" and name in ("smallest-part-several-inks", "smallest-gap-several-inks"):
        process = "flexo"
    assert limits.pick(name, material, {"process": process})["value"] > 0


@pytest.mark.parametrize("material, process, kinds", [
    ("coated-board", "offset", ("part", "gap", "text")), ("uncoated-board", "offset", ("part", "gap", "text")),
    ("adhesive-label", "offset", ("part", "gap", "text")), ("adhesive-label", "flexo", ("part", "gap", "text")),
    ("coated-board", "flexo", ("part", "gap", "text")), ("uncoated-board", "flexo", ("part", "gap", "text")),
    ("corrugated-board", "flexo", ("part", "gap"))])
def test_several_inks_are_never_easier_than_one(material, process, kinds):
    surface = {"process": process}
    for what in kinds:
        assert limits.pick(f"smallest-{what}-several-inks", material, surface)["value"] >= limits.pick(f"smallest-{what}", material, surface)["value"]


def test_a_number_that_nobody_published_stops_the_check():
    with pytest.raises(limits.LimitError, match="ask the printer"):
        limits.pick("safe-from-fold", "adhesive-label", {"process": "offset"})


def test_no_safe_size_for_text_in_several_inks_on_corrugated_board():
    for process in ("offset", "flexo", "digital"):
        with pytest.raises(limits.LimitError, match="ask the printer"):
            limits.pick("smallest-text-several-inks", "corrugated-board", {"process": process})
    assert limits.pick("smallest-text-white", "corrugated-board", {"process": "digital"})["value"] == 8
    assert limits.pick("smallest-text-white", "corrugated-board", {"process": "flexo"})["value"] == 14


@pytest.mark.parametrize("name, material, offset, flexo", [
    ("smallest-text-several-inks", "coated-board", 8, 14), ("smallest-gap", "coated-board", 0.2286, 0.5291),
    ("smallest-part-several-inks", "coated-board", 0.3527, 0.5291), ("smallest-text", "coated-board", 4, 6),
    ("smallest-text", "adhesive-label", 3, 6), ("smallest-part", "adhesive-label", 0.1, 0.1763),
    ("smallest-gap", "adhesive-label", 0.25, 0.5291)])
def test_flexo_asks_for_more_than_offset(name, material, offset, flexo):
    assert limits.pick(name, material, {"process": "offset"})["value"] == offset
    assert limits.pick(name, material, {"process": "flexo"})["value"] == flexo


@pytest.mark.parametrize("name, material, points", [
    ("smallest-part-several-inks", "coated-board", 1), ("smallest-gap-several-inks", "coated-board", 1.5),
    ("smallest-part", "adhesive-label", 0.5)])
def test_exact_points_pass(name, material, points):
    """Art drawn to the exact point size must not fail because the limit was rounded up."""
    surface = {"process": "flexo" if material == "adhesive-label" else "offset"}
    assert 0 <= points * 25.4 / 72 - limits.pick(name, material, surface)["value"] < 0.0001


def test_the_strictest_number_wins_when_less_is_stricter():
    assert limits.pick("total-ink", "coated-board", {"process": "offset"})["value"] == 280
    assert limits.pick("total-ink", "uncoated-board", {"process": "offset"})["value"] == 260
    assert limits.pick("total-ink", "corrugated-board", {"process": "offset"})["value"] == 320
    assert limits.pick("total-ink", "coated-board", {"process": "gravure"})["value"] == 310


def test_exact_inches_pass():
    """Art drawn to exactly 1/8 inch must not fail because the limit was rounded up."""
    assert limits.pick("bleed", "coated-board", {"process": "offset"})["value"] == 25.4 / 8


def test_the_printer_comes_first():
    surface = {"printer_limits": [{"limit": "bleed", "value": 5, "evidence": "mail 12 Dec"}]}
    assert limits.pick("bleed", "coated-board", surface) == {"id": "bleed", "value": 5, "basis": "printer", "evidence": "mail 12 Dec"}


def test_a_printer_can_replace_each_number_a_surface_is_judged_by_and_no_other():
    """A name that no check reads would be passed over without a word, and `limits` shows longer names than the record takes."""
    fixed = ("contrast-", "net-quantity-height-", "small-pack-letter-height", "goods-", "picture-", "flash-")     # the last ones judge clothes, launch pictures and films, not a surface
    where = rf"(-(?:{'|'.join(MATERIALS)}))?(-(?:offset|flexo|digital|gravure))?$"
    asked = {re.sub(where, "", key) for key in limits.table() if not key.startswith(fixed)}
    own = rec.schema()["properties"]["surfaces"]["items"]["properties"]["printer_limits"]["items"]["properties"]["limit"]
    assert set(own["enum"]) == asked
    for name in own["enum"]:
        surface = {"id": "box", "process": "offset", "printer_limits": [{"limit": name, "value": 7, "evidence": "mail"}]}
        assert limits.pick(name, "coated-board", surface)["basis"] == "printer"


def test_the_code_holds_no_limit_of_its_own():
    known = {row["id"] for row in limits.table().values()}
    for path in (ROOT / "src/design_os_brand").glob("*.py"):
        for name in re.findall(r'(?:limit|limits\.pick)\("([a-z-]+)"', path.read_text(encoding="utf-8")):
            assert any(k == name or k.startswith(name + "-") for k in known), f"{path.name}: {name}"


def test_a_printed_surface_without_a_process_stops_the_check():
    with pytest.raises(limits.LimitError, match="does not say how it is printed"):
        limits.pick("smallest-gap", "coated-board", {"id": "box", "material": "coated-board"})
    own = {"id": "box", "printer_limits": [{"limit": "smallest-gap", "value": 0.4, "evidence": "printer's sheet"}]}
    assert limits.pick("smallest-gap", "coated-board", own)["value"] == 0.4


@pytest.mark.parametrize("name, value", [("smallest-part", 0.1763), ("smallest-gap", 0.2645), ("smallest-text", 6), ("smallest-text-white", 8),
                                         ("bleed", 6.35), ("glue-ink-overlap", 6.35), ("safe-from-cut", 3.175), ("safe-from-fold", 3.175)])
def test_digital_corrugated_takes_the_digital_printer(name, value):
    found = limits.pick(name, "corrugated-board", {"process": "digital"})
    assert found["value"] == value and found["id"] == f"{name}-corrugated-board-digital"


@pytest.mark.parametrize("name", ["smallest-part", "smallest-gap", "smallest-text", "smallest-text-white", "bleed", "glue-ink-overlap",
                                  "safe-from-cut", "safe-from-fold", "smallest-part-several-inks", "smallest-gap-several-inks"])
def test_offset_corrugated_has_no_source(name):
    with pytest.raises(limits.LimitError, match="ask the printer"):
        limits.pick(name, "corrugated-board", {"process": "offset"})


@pytest.mark.parametrize("surface", [{}, {"process": None}, {"process": ""}])
def test_an_empty_process_stops_the_check(surface):
    with pytest.raises(limits.LimitError, match="does not say how it is printed"):
        limits.pick("smallest-gap", "coated-board", surface)


@pytest.mark.parametrize("material", MATERIALS)
def test_a_printed_material_with_no_surface_stops_the_check(material):
    with pytest.raises(limits.LimitError, match="does not say how it is printed"):
        limits.pick("smallest-gap", material)


@pytest.mark.parametrize("name", ["small-pack-letter-height", "net-quantity-height-200", "contrast-text", "print-contrast-text", "colour-difference"])
def test_a_number_with_no_material_needs_no_surface(name):
    assert limits.pick(name)["value"] > 0


@pytest.mark.parametrize("material", ["coated-board", "uncoated-board"])
@pytest.mark.parametrize("name", ["smallest-part", "smallest-gap-several-inks", "smallest-text", "glue-ink-overlap", "total-ink"])
def test_an_offset_number_is_not_lent_to_a_digital_press(name, material):
    assert limits.pick(name, material, {"process": "offset"})["id"].endswith("-offset")
    with pytest.raises(limits.LimitError, match="ask the printer"):
        limits.pick(name, material, {"process": "digital"})


@pytest.mark.parametrize("material", ["coated-board", "uncoated-board"])
def test_a_flexo_carton_has_its_own_thinnest_part(material):
    found = limits.pick("smallest-part", material, {"process": "flexo"})
    assert found["value"] == 0.15 and found["id"] == f"smallest-part-{material}-flexo"
