import json

import pytest

import fontmaker
from design_os_brand import record as rec, tokens


@pytest.fixture
def ready(brand):
    fontmaker.make(brand / "fonts/body.ttf")
    return brand


def every(node, path=""):
    if isinstance(node, dict):
        if "$value" in node:
            yield path, node
        for key, value in node.items():
            if not key.startswith("$"):
                yield from every(value, f"{path}.{key}".strip("."))


def test_object_form_for_colour_and_dimension(ready):
    data = json.loads(tokens.write(ready).read_text(encoding="utf-8"))
    ink = data["colour"]["ink"]["$value"]
    assert ink == {"colorSpace": "srgb", "components": [0.1, 0.2, 0.15], "alpha": 1, "hex": "#1a3326"}
    assert data["mark"]["min-width"]["$value"] == {"value": 24, "unit": "px"}


def test_no_group_is_also_a_token_and_every_alias_leads_somewhere(ready):
    data = json.loads(tokens.text(ready))
    found = dict(every(data))
    for path, node in found.items():
        assert not [k for k in node if not k.startswith("$")], path
        if isinstance(node["$value"], str) and node["$value"].startswith("{"):
            assert node["$value"][1:-1] in found, path
    assert "pair.ink-on-paper.front" in found


def test_line_height_comes_from_the_font(ready):
    assert json.loads(tokens.text(ready))["font"]["line-height"]["body"]["$value"] == 1.35


def test_print_inks_travel_as_an_extension(ready):
    data = rec.load(ready)
    data["colours"][0]["cmyk"] = [70, 40, 60, 60]
    rec.save(ready, data)
    assert json.loads(tokens.text(ready))["colour"]["ink"]["$extensions"][tokens.OURS] == {"cmyk": [70, 40, 60, 60]}


def test_an_old_token_file_is_found(ready):
    assert not tokens.check(ready)["ok"]
    tokens.write(ready)
    assert tokens.check(ready)["ok"]
    data = rec.load(ready)
    data["colours"][0]["srgb"] = [0.1, 0.2, 0.16]
    rec.save(ready, data)
    assert tokens.check(ready)["findings"][0]["kind"] == "tokens"


def test_a_failing_font_gives_no_token_file(brand):
    fontmaker.make(brand / "fonts/body.ttf", empty=["ữ"])
    with pytest.raises(tokens.TokenError, match="check type"):
        tokens.write(brand)
