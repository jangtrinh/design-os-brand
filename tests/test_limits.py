import re
import subprocess
import sys
from pathlib import Path

import pytest

from design_os_brand import limits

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
    if (name, material) == ("smallest-text-several-inks", "corrugated-board"):
        name = "smallest-text-white"
    assert limits.pick(name, material)["value"] > 0


def test_several_inks_are_never_easier_than_one():
    for material in MATERIALS:
        for what in ("part", "gap") + (() if material == "corrugated-board" else ("text",)):
            assert limits.pick(f"smallest-{what}-several-inks", material)["value"] >= limits.pick(f"smallest-{what}", material)["value"]


def test_a_number_that_nobody_published_stops_the_check():
    with pytest.raises(limits.LimitError, match="ask the printer"):
        limits.pick("safe-from-fold", "adhesive-label")


def test_no_safe_size_for_text_in_several_inks_on_corrugated_board():
    with pytest.raises(limits.LimitError):
        limits.pick("smallest-text-several-inks", "corrugated-board")
    assert limits.pick("smallest-text-white", "corrugated-board", {"process": "offset"})["value"] == 8
    assert limits.pick("smallest-text-white", "corrugated-board", {"process": "flexo"})["value"] == 14


@pytest.mark.parametrize("name, material, offset, flexo", [
    ("smallest-text-several-inks", "coated-board", 8, 14), ("smallest-gap", "coated-board", 0.2286, 0.5291),
    ("smallest-part-several-inks", "coated-board", 0.3527, 0.5291), ("smallest-text", "coated-board", 4, 6),
    ("smallest-text", "adhesive-label", 3, 6), ("smallest-part", "corrugated-board", 0.1763, 0.3527),
    ("smallest-gap", "corrugated-board", 0.2645, 1.5875), ("smallest-text", "corrugated-board", 6, 12)])
def test_flexo_asks_for_more_than_offset(name, material, offset, flexo):
    assert limits.pick(name, material, {"process": "offset"})["value"] == offset
    assert limits.pick(name, material, {"process": "flexo"})["value"] == flexo


@pytest.mark.parametrize("name, material, points", [
    ("smallest-part-several-inks", "coated-board", 1), ("smallest-gap-several-inks", "coated-board", 1.5),
    ("smallest-part", "adhesive-label", 0.5), ("smallest-gap", "adhesive-label", 0.75)])
def test_exact_points_pass(name, material, points):
    """Art drawn to the exact point size must not fail because the limit was rounded up."""
    assert 0 <= points * 25.4 / 72 - limits.pick(name, material)["value"] < 0.0001


def test_the_strictest_number_wins_when_less_is_stricter():
    assert limits.pick("total-ink", "coated-board", {"process": "gravure"})["value"] == 280
    assert limits.pick("total-ink", "corrugated-board", {"process": "gravure"})["value"] == 310
    assert limits.pick("total-ink", "corrugated-board")["value"] == 320


def test_exact_inches_pass():
    """Art drawn to exactly 1/8 inch must not fail because the limit was rounded up."""
    assert limits.pick("bleed", "coated-board")["value"] == 25.4 / 8


def test_the_printer_comes_first():
    surface = {"printer_limits": [{"limit": "bleed", "value": 5, "evidence": "mail 12 Dec"}]}
    assert limits.pick("bleed", "coated-board", surface) == {"id": "bleed", "value": 5, "basis": "printer", "evidence": "mail 12 Dec"}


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
