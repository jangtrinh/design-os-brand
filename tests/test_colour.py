import pytest

from design_os_brand import colour, limits, profiles, record as rec

LIMITS = {"colour-difference": 5, "total-ink-coated-board": 330, "contrast-text": 4.5, "contrast-large-text": 3,
          "contrast-graphic": 3}

# Published CIEDE2000 test pairs: Sharma, Wu and Dalal, 2005, table 1.
PAIRS = [((50, 2.6772, -79.7751), (50, 0, -82.7485), 2.0425), ((50, 3.1571, -77.2803), (50, 0, -82.7485), 2.8615),
         ((50, -1.3802, -84.2814), (50, 0, -82.7485), 1.0000), ((50, 0, 0), (50, -1, 2), 2.3669),
         ((50, 2.5, 0), (50, 0, -2.5), 4.3065), ((50, 2.5, 0), (73, 25, -18), 27.1492),
         ((50, 2.5, 0), (58, 24, 15), 19.4535), ((60.2574, -34.0099, 36.2677), (60.4626, -34.1751, 39.4387), 1.2644),
         ((22.7233, 20.0904, -46.6940), (23.0331, 14.9730, -42.5619), 2.0373),
         ((2.0776, 0.0795, -1.1350), (0.9033, -0.0636, -0.5514), 0.9082)]


@pytest.fixture(autouse=True)
def fixed_limits(monkeypatch):
    rows = {k: {"id": k, "value": str(v), "compare": "at-least", "basis": "standard", "claims": ["test"]} for k, v in LIMITS.items()}
    monkeypatch.setattr(limits, "table", lambda: rows)


@pytest.fixture
def press():
    found = [p for p in profiles.find() if "FOGRA39" in p["name"]]
    if not found:
        pytest.skip("no FOGRA39 profile on this machine")
    return found[0]


def put(folder, press, **colours):
    data = rec.load(folder)
    data["colours"] = [{"role": role, "name": role, **value} for role, value in colours.items()]
    data["pairs"] = [{"front": "ink", "back": "paper", "use": "text"}]
    if press:
        data["surfaces"][0]["press"] = {"condition": "Coated offset", "profile_name": press["name"],
                                        "profile_sha256": press["sha256"]}
    rec.save(folder, data)


PAPER, LEAF = {"srgb": [1, 1, 1]}, {"srgb": [0.13, 0.27, 0.2]}


@pytest.mark.parametrize("one, two, expected", PAIRS)
def test_colour_difference_matches_the_published_pairs(one, two, expected):
    assert colour.difference(one, two) == pytest.approx(expected, abs=0.0001)
    assert colour.difference(two, one) == pytest.approx(expected, abs=0.0001)


def test_lab_of_known_colours():
    assert colour.lab_of((1, 1, 1)) == pytest.approx((100, 0, 0), abs=0.02)
    assert colour.lab_of((1, 0, 0)) == pytest.approx((54.29, 80.81, 69.89), abs=0.1)


def test_contrast_is_not_rounded_up():
    assert colour.contrast((0, 0, 0), (1, 1, 1)) == pytest.approx(21)
    grey = 119 / 255
    assert 4.47 < colour.contrast((grey,) * 3, (1, 1, 1)) < 4.5


def test_quiet_colour_prints_close(brand, press):
    put(brand, press, ink=LEAF, paper=PAPER)
    result = colour.proof(brand)
    row = result["surfaces"][0]["colours"][0]
    assert result["ok"] and result["verified"] and row["difference"] < 5
    assert row["cmyk"] != [77, 53, 66, 40] and all(isinstance(v, int) for v in row["cmyk"])
    assert result["surfaces"][0]["colours"][1]["cmyk"] == [0, 0, 0, 0]


def test_screen_blue_cannot_be_printed(brand, press):
    put(brand, press, ink={"srgb": [0, 0, 1]}, paper=PAPER)
    result = colour.proof(brand)
    finding, = result["findings"]
    assert not result["ok"] and finding["kind"] == "colour-difference" and finding["role"] == "ink"
    assert finding["measured"] > 15


def test_spot_ink_answers_a_colour_the_press_cannot_mix(brand, press):
    put(brand, press, ink={"srgb": [0, 0, 1], "spot": "PANTONE 2728 C"}, paper=PAPER)
    result = colour.proof(brand)
    assert result["ok"] and result["surfaces"][0]["colours"][0]["spot"] == "PANTONE 2728 C"


def test_too_much_ink(brand, press):
    put(brand, press, ink={"srgb": [0, 0, 0], "cmyk": [100, 90, 90, 100]}, paper=PAPER)
    finding = [f for f in colour.proof(brand)["findings"] if f["kind"] == "total-ink"][0]
    assert finding["measured"] == 380 and finding["limit"] == 330


def test_chosen_ink_build_is_measured_as_chosen(brand, press):
    put(brand, press, ink={"srgb": [0.13, 0.27, 0.2], "cmyk": [0, 100, 0, 0]}, paper=PAPER)
    row = colour.proof(brand)["surfaces"][0]["colours"][0]
    assert row["cmyk"] == [0, 100, 0, 0] and row["difference"] > 30


def test_weak_contrast(brand, press):
    put(brand, press, ink={"srgb": [0.6, 0.6, 0.6]}, paper=PAPER)
    finding = [f for f in colour.proof(brand)["findings"] if f["kind"] == "contrast"][0]
    assert finding["measured"] < 4.5 and finding["limit"] == 4.5 and finding["pair"] == "ink on paper"


def test_without_a_profile_nothing_is_verified(brand):
    put(brand, None, ink=LEAF, paper=PAPER)
    result = colour.proof(brand)
    assert result["verified"] is False and result["ok"] is False
    assert result["surfaces"][0]["state"] == "not verified" and result["surfaces"][0]["colours"] == []
    assert "print-safe" not in str(result).lower()


def test_unknown_profile_is_not_replaced_by_another(brand, press):
    put(brand, {"name": press["name"], "sha256": "0" * 64}, ink=LEAF, paper=PAPER)
    result = colour.proof(brand)
    assert result["ok"] is False and "not on this machine" in result["surfaces"][0]["why"]


def test_screen_only_brand_needs_no_profile(brand):
    put(brand, None, ink=LEAF, paper=PAPER)
    data = rec.load(brand)
    data["surfaces"][0]["material"] = "screen"
    rec.save(brand, data)
    result = colour.proof(brand)
    assert result["ok"] and result["surfaces"] == []


def test_profiles_are_listed_with_name_and_hash(press):
    assert len(press["sha256"]) == 64 and press["path"].endswith(".icc")
    assert profiles.by_hash(press["sha256"])["path"] == press["path"]
    assert all(p["space"] == "CMYK" for p in profiles.find())
