"""A small tea box with a layout, shared by the artwork tests."""
import json
import shutil
from pathlib import Path

import pytest

import fontmaker
from design_os_brand import artwork, compose, limits, record as rec

LIMITS = {"bleed": 3, "safe-from-cut": 3, "safe-from-fold": 2, "glue-ink-overlap": 2, "smallest-text": 5,
          "smallest-text-several-inks": 8, "smallest-part": 0.1, "smallest-gap": 0.2, "smallest-part-several-inks": 0.4,
          "smallest-gap-several-inks": 0.5, "contrast-text": 4.5, "print-contrast-text": 4.5, "print-contrast-large-text": 3, "small-pack-letter-height": 0.9,
          "net-quantity-height-50": 2, "net-quantity-height-200": 3}
MASTER = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 50"><rect width="60" height="50" fill="#1a3326"/>'
          '<circle cx="85" cy="25" r="15" fill="#dd9933"/></svg>')
BODY = ["left", "front", "right", "back"]


@pytest.fixture(autouse=True)
def fixed_limits(monkeypatch):
    rows = {k: {"id": k, "value": str(v), "compare": "at-least", "basis": "standard", "claims": ["test"]} for k, v in LIMITS.items()}
    monkeypatch.setattr(limits, "table", lambda: rows)


@pytest.fixture
def box(brand):
    data = rec.load(brand)
    shutil.copy(Path(__file__).parent / "data/tuck-box-80x45x120.svg", brand / "box/dieline.svg")
    (brand / "mark/master.svg").write_text(MASTER, encoding="utf-8")
    fontmaker.make(brand / "fonts/body.ttf")
    data["colours"] = [{"role": "ink", "name": "Leaf", "srgb": [26 / 255, 51 / 255, 38 / 255], "cmyk": [0, 0, 0, 100]},
                       {"role": "sun", "name": "Sun", "srgb": [221 / 255, 153 / 255, 51 / 255], "spot": "Sun ink", "cmyk": [10, 45, 85, 0]},
                       {"role": "paper", "name": "Rice", "srgb": [1, 1, 1], "cmyk": [0, 0, 0, 0]},
                       {"role": "wash", "name": "Pale sun", "srgb": [1, 250 / 255, 215 / 255], "cmyk": [0, 0, 20, 0]}]
    data["surfaces"][0].update(mark_width_mm=30, layout="box/layout.json")
    data["surfaces"][0]["dieline"]["size_mm"] = {"width": 80, "depth": 45, "height": 120}
    rec.save(brand, data)
    return brand


WASH = [{"panels": BODY + ["lid", "lid-tuck", "base", "base-tuck"], "colour": "wash"}]


def lay(folder, **change):
    plan = {"floods": [{"panels": BODY + ["lid", "lid-tuck", "base", "base-tuck"], "colour": "paper"}],
            "items": [{"panel": "front", "kind": "mark", "x": 25, "y": 20, "width": 30},
                      {"panel": "front", "kind": "text", "x": 40, "y": 60, "size_mm": 4, "font": "body",
                       "colour": "ink", "align": "middle", "lines": ["Trà Mây", "Ngàn"], "leading": 1.4}]}
    plan.update(change)
    (folder / "box/layout.json").write_text(json.dumps(plan, ensure_ascii=False), encoding="utf-8")
    compose.write(folder, "tea-box")
    return artwork.check(folder)


def kinds(result):
    return [f["kind"] for f in result["findings"]]


def redraw(folder, old, new):
    path = folder / "box/artwork.svg"
    text = path.read_text(encoding="utf-8")
    assert old in text
    path.write_text(text.replace(old, new, 1), encoding="utf-8")

