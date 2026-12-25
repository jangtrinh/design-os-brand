import json
import shutil
import sys
from pathlib import Path

import pytest

from design_os_brand import record as rec

NAME = "TRÀ:Mây – Ngàn"
sys.path.append(str(Path(__file__).resolve().parents[1] / "scripts"))                 # a studio module adds it once, and a test that ends takes it away again


def share(items, part):
    """Every n-th test, so that a few machines can run the suite side by side. '2/4' is the second of four."""
    which, of = (int(v) for v in part.split("/"))
    if not 1 <= which <= of:
        raise pytest.UsageError(f"--part {part}: write it as 1/4, 2/4, 3/4 or 4/4")
    return items[which - 1::of]


def pytest_addoption(parser):
    parser.addoption("--part", default="1/1", help="run one share of the tests, such as 2/4")


def pytest_collection_modifyitems(config, items):
    items[:] = share(items, config.getoption("--part"))


def complete(folder):
    """A record with every section, and one small file behind each path."""
    data = rec.new_record(NAME, ["vi", "en"], "Packaged tea", "Loose tea in paper boxes", ["Jang"])
    for path in ["refs/hero.png", "mark/master.svg", "fonts/body.ttf", "box/dieline.svg", "box/artwork.svg"]:
        target = folder / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(f"first version of {path}", encoding="utf-8")
    data["foundation"] = {"audience": "People who brew at work", "promise": "Tea that needs no skill",
                          "proof": ["One leaf grade"], "character": ["calm"], "refuses": ["health claims"]}
    data["taste"] = {"heroes": [{"id": "hero-1", "file": "refs/hero.png", "why": "one solid shape"}],
                     "lane": {"name": "Solid shape", "why": "prints on kraft"}, "vetoes": ["hairlines"]}
    data["mark"] = {"kind": "combination", "master": "mark/master.svg",
                    "clear_space": {"share_of_height": 0.5}, "min_width_px": 24}
    data["colours"] = [{"role": "ink", "name": "Dark leaf", "srgb": [0.1, 0.2, 0.15]},
                       {"role": "paper", "name": "Rice", "srgb": [0.97, 0.95, 0.9]}]
    data["pairs"] = [{"front": "ink", "back": "paper", "use": "text"}]
    data["type"] = [{"role": "body", "family": "Test", "file": "fonts/body.ttf", "licence": "OFL-1.1",
                     "languages": ["vi", "en"]}]
    data["surfaces"] = [{"id": "tea-box", "object": "Box for 50 g", "material": "coated-board", "process": "offset", "mark_width_mm": 30,
                         "dieline": {"generator": "design-os-origami", "style": "tuck-box",
                                     "size_mm": {"width": 70, "depth": 40, "height": 110}, "svg": "box/dieline.svg"},
                         "artwork": "box/artwork.svg"}]
    data["rules"] = [{"id": "no-gradient", "statement": "The mark has no gradient", "basis": "decided",
                      "owner": "Jang"}]
    return data


@pytest.fixture
def brand(tmp_path):
    folder = tmp_path / "brand"
    folder.mkdir()
    rec.save(folder, complete(folder))
    return folder


@pytest.fixture
def edit():
    def change(folder, function):
        data = json.loads((folder / "brand.json").read_text(encoding="utf-8"))
        function(data)
        (folder / "brand.json").write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return change


@pytest.fixture
def has_rsvg():
    if not shutil.which("rsvg-convert"):
        pytest.skip("rsvg-convert is not installed")
