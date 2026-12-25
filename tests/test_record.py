import json
import unicodedata

import pytest

from design_os_brand import record as rec
from design_os_brand.schema import SchemaError, unsupported_keywords
from conftest import NAME


def test_new_record_passes_the_schema_and_keeps_the_exact_name(tmp_path):
    data = rec.new_record(NAME, ["vi"], "Tea", "Loose tea", ["Jang"])
    rec.save(tmp_path, data)
    assert rec.problems(rec.load(tmp_path)) == []
    assert rec.load(tmp_path)["identity"]["name"] == NAME
    assert NAME in (tmp_path / "brand.json").read_text(encoding="utf-8")


def test_new_record_does_not_overwrite(tmp_path):
    rec.create(tmp_path, NAME, ["vi"], "Tea", "Loose tea", ["Jang"])
    with pytest.raises(rec.RecordError, match="already"):
        rec.create(tmp_path, "Other", ["vi"], "Tea", "Loose tea", ["Jang"])
    assert rec.load(tmp_path)["identity"]["name"] == NAME


def test_complete_record_passes(brand):
    assert rec.problems(rec.load(brand)) == []


@pytest.mark.parametrize("change, field", [
    (lambda d: d["identity"].pop("offer"), "/identity/offer"),
    (lambda d: d["identity"].update(name="  "), "/identity/name"),
    (lambda d: d["colours"][1].update(srgb=[255, 0, 0]), "/colours/1/srgb/0"),
    (lambda d: d["colours"][0].update(hex="#112233"), "/colours/0/hex"),
    (lambda d: d["surfaces"][0].update(material="paper"), "/surfaces/0/material"),
    (lambda d: d["surfaces"][0].pop("process"), "/surfaces/0/process"),
    (lambda d: d["surfaces"][0].update(process="riso"), "/surfaces/0/process"),
    (lambda d: d["mark"].update(master="/etc/hosts"), "/mark/master"),
    (lambda d: d["mark"].update(master="../secret.svg"), "/mark/master"),
    (lambda d: d["mark"].update(min_width_px=True), "/mark/min_width_px"),
    (lambda d: d["rules"][0].update(basis="maybe"), "/rules/0/basis"),
    (lambda d: d["surfaces"][0].update(printer_limits=[{"limit": "bleed-coated-board", "value": 5, "evidence": "mail"}]),
     "/surfaces/0/printer_limits/0/limit"),
    (lambda d: d["surfaces"][0].update(label={"market": "VN", "goods": "food", "net_amount": 50, "net_unit": "g", "nutrition": "shown",
                                              "units": {"count": 2.5, "each": 20}}), "/surfaces/0/label/units/count"),
])
def test_broken_record_names_the_field(brand, edit, change, field):
    edit(brand, change)
    assert any(p.startswith(field + ":") for p in rec.problems(rec.load(brand))), rec.problems(rec.load(brand))


@pytest.mark.parametrize("change, words", [
    (lambda d: d["pairs"][0].update(front="gold"), "no colour has the role 'gold'"),
    (lambda d: d["colours"].append(dict(d["colours"][0])), "role 'ink' is used twice"),
    (lambda d: d["surfaces"].append(dict(d["surfaces"][0])), "id 'tea-box' is used twice"),
    (lambda d: d["type"][0].update(languages=["en"]), "no font covers 'vi'"),
    (lambda d: d["rules"][0].update(basis="source"), "needs evidence"),
    (lambda d: d["colours"][0].update(screen_only=True, spot="Gold"), "a colour that is never printed has no ink"),
    (lambda d: d["surfaces"][0].update(printer_limits=[{"limit": "bleed", "value": v, "evidence": "mail"} for v in (3, 5)]), "limit 'bleed' is used twice"),
])
def test_parts_must_agree_with_each_other(brand, edit, change, words):
    edit(brand, change)
    assert any(words in p for p in rec.problems(rec.load(brand))), rec.problems(rec.load(brand))


def test_split_accents_are_refused(brand, edit):
    edit(brand, lambda d: d["identity"].update(name=unicodedata.normalize("NFD", NAME)))
    assert any(p.startswith("/identity/name: accents are stored apart") for p in rec.problems(rec.load(brand)))


def test_unreadable_record_says_what_to_do(tmp_path):
    with pytest.raises(rec.RecordError, match="design-os-brand init"):
        rec.load(tmp_path)
    (tmp_path / "brand.json").write_text("{", encoding="utf-8")
    with pytest.raises(rec.RecordError, match="line 1"):
        rec.load(tmp_path)


def test_repeated_key_is_refused(tmp_path):
    (tmp_path / "brand.json").write_text('{"format": "a", "format": "b"}', encoding="utf-8")
    with pytest.raises(rec.RecordError, match="'format' appears twice"):
        rec.load(tmp_path)


def test_schema_uses_only_keywords_the_checker_knows():
    assert unsupported_keywords(rec.schema()) == []
    assert unsupported_keywords({"type": "object", "oneOf": []}) == ["oneOf"]
    assert unsupported_keywords({"items": {"type": "null"}}) == ["type null"]
    with pytest.raises(SchemaError):
        rec.check_against({"oneOf": []}, {})


def test_link_out_of_the_folder_is_refused(brand, tmp_path):
    outside = tmp_path / "outside.svg"
    outside.write_text("x", encoding="utf-8")
    (brand / "mark/master.svg").unlink()
    (brand / "mark/master.svg").symlink_to(outside)
    with pytest.raises(rec.RecordError, match="outside the brand folder"):
        rec.inside(brand, "mark/master.svg")


def test_saved_file_is_readable_json(brand):
    text = (brand / "brand.json").read_text(encoding="utf-8")
    assert json.loads(text) and text.endswith("}\n") and "\\u" not in text


def test_a_file_is_found_however_the_disk_stores_its_accents(tmp_path):
    (tmp_path / unicodedata.normalize("NFD", "trà.svg")).write_text("x", encoding="utf-8")
    assert rec.inside(tmp_path, unicodedata.normalize("NFC", "trà.svg")).read_text(encoding="utf-8") == "x"
