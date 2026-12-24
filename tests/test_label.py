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
        return lay(box, items=[*extra, *items])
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


def test_the_largest_statement_of_the_amount_decides(label):
    small = {"panel": "front", "kind": "text", "x": 5, "y": 5, "size_mm": 2.8, "font": "body", "colour": "ink", "label": "net-quantity", "lines": ["50 g"]}
    result = label({}, {}, [small])
    assert result["ok"], result["findings"]


@pytest.mark.parametrize("text, wrong", [("2 gói x 25 g, 50 g", []), ("2x25g, 50 g", []), ("50 g", ["label-units"]), ("2 x 20 g, 50 g", ["label-units"]),
                                         ("5 gói x 25 g, 50 g", ["label-units"])])
def test_a_pack_of_several_units_states_each_and_the_total(label, text, wrong):
    assert kinds(label({"net-quantity": (3.2, text)}, {"units": {"count": 2, "each": 25}})) == wrong


def test_the_units_must_add_up_to_the_total(label):
    finding, = label({"net-quantity": (3.2, "15 gói x 3,3 g, 50 g")}, {"units": {"count": 15, "each": 3.3}})["findings"]
    assert finding["kind"] == "label-units-sum" and finding["measured"] == 49.5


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


OLD = {"panel": "right", "kind": "text", "x": 5, "y": 20, "size_mm": 3, "font": "body", "colour": "ink", "lines": ["200 g, trà xanh"]}


def test_an_old_amount_on_another_face_is_found(label):
    """After a change from 200 g to 250 g a face that is not the label kept the old number, and every check passed."""
    finding, = label(extra=[OLD])["findings"]
    assert (finding["kind"], finding["panel"], finding["text"]) == ("label-other-amount", "right", "200 g") and "50 g" in finding["advice"]


@pytest.mark.parametrize("words, facts", [("50 g", {}), ("0,05 kg", {}), ("150 ml nước", {}), ("3 g mỗi tách", {"other_amounts": ["3 g"]})])
def test_an_amount_that_is_right_or_explained_passes(label, words, facts):
    assert "label-other-amount" not in kinds(label(facts=facts, extra=[{**OLD, "lines": [words]}]))


def test_the_height_of_the_net_quantity_is_a_number_for_the_proof(label):
    near = label()["surfaces"][0]["closest"]
    assert near["net_limit_mm"] == 2 and 2 <= near["net_mm"] < 3.2
