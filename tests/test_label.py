import pytest

from boxes import box, fixed_limits, kinds, lay  # noqa: F401
from design_os_brand import artwork, compose, dieline, record as rec

GOOD = {"product-name": (6, "Trà Mây"), "responsible": (1.8, "Công ty Mây, Hà Nội"), "origin": (1.8, "Sản xuất tại Việt Nam"),
        "net-quantity": (3.2, "Khối lượng tịnh 50 g"), "made-on": (1.8, "NSX 23/12/26"), "best-before": (1.8, "HSD 23/12/2028"),
        "ingredients": (1.8, "Lá trà"), "warnings": (1.8, "Không dùng khi mốc"), "storage": (1.8, "Để nơi khô")}
FACTS = {"market": "VN", "goods": "food", "net_amount": 50, "net_unit": "g", "nutrition": "exempt",
         "nutrition_reason": "Tea with nothing added"}


@pytest.fixture
def label(box):
    def run(change=(), facts=(), extra=()):
        data = rec.load(box)
        data["surfaces"][0]["label"] = {**FACTS, **dict(facts)}
        rec.save(box, data)
        rows = {k: v for k, v in {**GOOD, **dict(change)}.items() if v}
        items = [{"panel": "front", "kind": "mark", "x": 25, "y": 20, "width": 30}]
        items += [{"panel": "back", "kind": "text", "x": 5, "y": 12 + 8 * n, "size_mm": size, "font": "body", "colour": "ink",
                   "label": name, "lines": [text]} for n, (name, (size, text)) in enumerate(rows.items())]
        return lay(box, items=[*items, *extra])
    return run


def test_full_label_passes(label):
    result = label()
    assert result["ok"], result["findings"]


@pytest.mark.parametrize("field", list(GOOD))
def test_each_missing_field_is_named(label, field):
    found = [f for f in label({field: None})["findings"] if f["kind"] == "label-missing"]
    assert [f["field"] for f in found] == [field]


def test_nutrition_is_needed_unless_a_reason_is_written(label):
    assert "label-missing" in kinds(label(facts={"nutrition": "shown"}))
    data = {k: v for k, v in FACTS.items()}
    data["nutrition_reason"] = ""
    assert "label-missing" in kinds(label(facts=data))


def test_goods_name_must_be_the_largest(label):
    finding, = label({"product-name": (3, "Trà Mây")})["findings"]
    assert finding["kind"] == "label-name-size" and finding["field"] == "net-quantity"


def test_net_quantity_height(label):
    finding, = label({"net-quantity": (2.8, "Khối lượng tịnh 50 g")})["findings"]
    assert finding["kind"] == "label-quantity-height" and finding["measured_mm"] == pytest.approx(1.96) and finding["limit_mm"] == 2
    finding, = label({"net-quantity": (3.2, "Khối lượng tịnh 100 g")}, {"net_amount": 100})["findings"]
    assert finding["limit_mm"] == 3


def test_net_quantity_must_be_the_one_in_the_record(label):
    assert kinds(label({"net-quantity": (3.2, "Khối lượng tịnh 45 g")})) == ["label-quantity"]
    assert label({"net-quantity": (3.2, "Khối lượng tịnh 0,05 kg")})["ok"]


def test_vague_quantity_words(label):
    assert kinds(label({"net-quantity": (3.2, "Khối lượng tịnh khoảng 50 g")})) == ["label-quantity-words"]


@pytest.mark.parametrize("text, good", [("NSX 23/12/26", True), ("NSX 12/23/26", False), ("NSX 2026-12-23", False),
                                        ("NSX in dưới đáy hộp", True), ("NSX 1/2/26", False)])
def test_date_order(label, text, good):
    assert ("label-date" not in kinds(label({"made-on": (1.8, text)}))) is good


def test_other_language_may_not_be_larger(label):
    english = {"panel": "back", "kind": "text", "x": 5, "y": 90, "size_mm": 2.4, "font": "body", "colour": "ink",
               "label": "ingredients", "lang": "en", "lines": ["Tea leaves"]}
    assert kinds(label(extra=[english])) == ["label-language-size"]
    assert label(extra=[{**english, "size_mm": 1.8}])["ok"]


def test_letters_below_the_small_pack_height(label):
    assert "label-letter-height" in kinds(label({"storage": (1.2, "Để nơi khô")}))


def test_unknown_field_name(label):
    extra = {"panel": "back", "kind": "text", "x": 5, "y": 90, "size_mm": 1.8, "font": "body", "colour": "ink",
             "label": "ingredient", "lines": ["Trà"]}
    assert kinds(label(extra=[extra])) == ["label-unknown"]


def test_flat_label_without_a_glue_flap(box):
    data = rec.load(box)
    data["surfaces"][0].update(material="adhesive-label", mark_width_mm=20, dieline={
        "generator": "design-os-brand", "style": "flat-label", "size_mm": {"width": 60, "height": 40}, "svg": "box/dieline.svg"})
    rec.save(box, data)
    (box / "box/dieline.svg").write_text(dieline.generate("flat-label", {"width": 60, "height": 40}), encoding="utf-8")
    result = lay(box, floods=[{"panels": ["front"], "colour": "paper"}],
                 items=[{"panel": "front", "kind": "mark", "x": 20, "y": 10, "width": 20}])
    assert result["ok"], result["findings"]
    assert artwork.load(box, data["surfaces"][0]).background.bounds == pytest.approx((7, 7, 73, 53))
    with pytest.raises(compose.LayoutError, match="no panel back"):
        lay(box, floods=[{"panels": ["back"], "colour": "paper"}])
