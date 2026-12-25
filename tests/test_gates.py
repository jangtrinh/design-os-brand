import json

import pytest

from design_os_brand import gates, record as rec

ALL = ["foundation", "taste", "mark", "system", "packaging", "release"]


@pytest.fixture(autouse=True)
def no_checks(monkeypatch):
    """These tests are about approvals. Receipts have their own tests below."""
    monkeypatch.setattr(gates, "CHECKS", {name: [] for name in ALL})


def approve_all(folder, until="release"):
    for name in ALL[:ALL.index(until) + 1]:
        gates.approve(folder, name, "Jang", "Duyệt, đi tiếp")


def states(folder):
    return {row["gate"]: row["state"] for row in gates.status(folder)}


def test_nothing_is_approved_at_the_start(brand):
    assert states(brand) == {"foundation": "waiting", **{name: "blocked" for name in ALL[1:]}}


def test_approval_keeps_words_and_file_hashes(brand):
    approve_all(brand, "mark")
    last = rec.load(brand)["approvals"][-1]
    assert last["who"] == "Jang" and last["words"] == "Duyệt, đi tiếp"
    assert [f["path"] for f in last["files"]] == ["mark/master.svg"]
    assert last["files"][0]["sha256"] == rec.digest(brand / "mark/master.svg")
    assert states(brand)["mark"] == "approved" and states(brand)["system"] == "waiting"


def test_one_changed_byte_reopens_the_gate_and_all_later_gates(brand):
    approve_all(brand)
    assert set(states(brand).values()) == {"approved"}
    path = brand / "mark/master.svg"
    path.write_bytes(path.read_bytes()[:-1] + b"!")
    assert states(brand) == {"foundation": "approved", "taste": "approved", "mark": "changed",
                             "system": "blocked", "packaging": "blocked", "release": "blocked"}
    row = [r for r in gates.status(brand) if r["gate"] == "mark"][0]
    assert "mark/master.svg" in row["why"]


@pytest.fixture
def forms(brand, edit):
    """The mark has a second drawing, and the only surface uses the master."""
    (brand / "mark/small.svg").write_bytes((brand / "mark/master.svg").read_bytes())
    edit(brand, lambda d: d["mark"].update(forms=[{"id": "small", "file": "mark/small.svg", "use": "under 40 mm"}]))
    return brand


def test_the_mark_approval_covers_every_form_of_it(forms):
    approve_all(forms, "mark")
    assert [f["path"] for f in rec.load(forms)["approvals"][-1]["files"]] == ["mark/master.svg", "mark/small.svg"]
    path = forms / "mark/small.svg"
    path.write_bytes(path.read_bytes() + b"\n")
    assert states(forms)["mark"] == "changed"


def test_another_form_on_a_surface_reopens_the_mark(forms, edit):
    approve_all(forms, "mark")
    edit(forms, lambda d: d["surfaces"][0].update(mark_form="small"))
    assert states(forms)["mark"] == "changed"


def test_changed_value_in_the_record_reopens_its_gate(brand, edit):
    approve_all(brand)
    edit(brand, lambda d: d["colours"][0].update(srgb=[0.1, 0.2, 0.16]))
    assert states(brand)["mark"] == "approved" and states(brand)["system"] == "changed"


def test_later_stages_fill_a_surface_without_reopening_the_mark(brand, edit):
    approve_all(brand, "mark")
    press = {"condition": "Offset", "profile_name": "P", "profile_sha256": "0" * 64}
    edit(brand, lambda d: d["surfaces"][0].update(press=press, artwork="box/dieline.svg"))
    assert states(brand)["mark"] == "approved"
    gates.approve(brand, "system", "Jang", "ok")
    edit(brand, lambda d: d["surfaces"][0]["press"].update(condition="Digital"))
    assert states(brand)["system"] == "changed"
    edit(brand, lambda d: d["surfaces"][0].update(mark_width_mm=12))
    assert states(brand)["mark"] == "changed"


def test_missing_file_reopens(brand):
    approve_all(brand)
    (brand / "box/artwork.svg").unlink()
    row = [r for r in gates.status(brand) if r["gate"] == "packaging"][0]
    assert row["state"] == "changed" and "box/artwork.svg is missing" in row["why"]


def test_restoring_the_file_restores_the_approval(brand):
    approve_all(brand)
    path = brand / "mark/master.svg"
    before = path.read_bytes()
    path.write_bytes(b"other")
    path.write_bytes(before)
    assert set(states(brand).values()) == {"approved"}


@pytest.mark.parametrize("words", ["", "   ", "\n"])
def test_refuses_without_the_persons_words(brand, words):
    with pytest.raises(gates.GateError, match="own words"):
        gates.approve(brand, "foundation", "Jang", words)
    assert rec.load(brand)["approvals"] == []


def test_refuses_someone_who_is_not_an_owner(brand):
    with pytest.raises(gates.GateError, match="not an owner"):
        gates.approve(brand, "foundation", "Claude", "looks good")


def test_refuses_out_of_order(brand):
    with pytest.raises(gates.GateError, match="foundation"):
        gates.approve(brand, "mark", "Jang", "ok")


def test_refuses_a_missing_section_and_a_missing_file(brand, edit):
    edit(brand, lambda d: d.pop("taste"))
    approve_all(brand, "foundation")
    with pytest.raises(gates.GateError, match="taste"):
        gates.approve(brand, "taste", "Jang", "ok")
    with pytest.raises(gates.GateError, match="boards/none.png"):
        gates.approve(brand, "foundation", "Jang", "ok", extra_files=["boards/none.png"])


def test_packaging_needs_a_dieline_and_artwork(brand, edit):
    edit(brand, lambda d: d["surfaces"][0].pop("artwork"))
    approve_all(brand, "system")
    with pytest.raises(gates.GateError, match="tea-box has no artwork"):
        gates.approve(brand, "packaging", "Jang", "ok")


def test_release_refuses_an_unsettled_rule(brand, edit):
    edit(brand, lambda d: d["rules"][0].update(basis="proposed"))
    approve_all(brand, "packaging")
    with pytest.raises(gates.GateError, match="no-gradient is still proposed"):
        gates.approve(brand, "release", "Jang", "ok")


def test_extra_file_is_bound_too(brand):
    (brand / "boards").mkdir()
    (brand / "boards/a.png").write_bytes(b"picture")
    gates.approve(brand, "foundation", "Jang", "ok", extra_files=["boards/a.png"])
    (brand / "boards/a.png").write_bytes(b"other picture")
    assert states(brand)["foundation"] == "changed"


def test_hand_edited_approval_is_noticed(brand, edit):
    approve_all(brand, "taste")
    edit(brand, lambda d: d["approvals"][0].update(words="Yes to everything"))
    with pytest.raises(gates.GateError, match="edited by hand"):
        gates.status(brand)


def test_removed_approval_is_noticed(brand, edit):
    approve_all(brand, "mark")
    edit(brand, lambda d: d["approvals"].pop(0))
    with pytest.raises(gates.GateError, match="edited by hand"):
        gates.status(brand)


def test_second_approval_replaces_the_first_and_history_stays(brand):
    approve_all(brand, "mark")
    (brand / "mark/master.svg").write_text("second version", encoding="utf-8")
    gates.approve(brand, "mark", "Jang", "Bản hai đẹp hơn")
    assert states(brand)["mark"] == "approved"
    assert [a["gate"] for a in rec.load(brand)["approvals"]] == ["foundation", "taste", "mark", "mark"]


def test_going_back_to_an_earlier_approval_does_not_count(brand):
    approve_all(brand, "mark")
    first = (brand / "mark/master.svg").read_bytes()
    (brand / "mark/master.svg").write_text("second version", encoding="utf-8")
    gates.approve(brand, "mark", "Jang", "Bản hai")
    (brand / "mark/master.svg").write_bytes(first)
    assert states(brand)["mark"] == "changed"


def test_approving_an_earlier_gate_again_needs_the_later_ones_again(brand, edit):
    approve_all(brand)
    edit(brand, lambda d: d["foundation"].update(promise="Another promise"))
    gates.approve(brand, "foundation", "Jang", "Đổi lời hứa")
    after = states(brand)
    assert after["foundation"] == "approved" and after["taste"] == "waiting" and after["release"] == "blocked"


class TestReceipts:
    @pytest.fixture(autouse=True)
    def one_check(self, monkeypatch):
        monkeypatch.setattr(gates, "CHECKS", {**{n: [] for n in ALL}, "mark": ["mark"]})

    def receipt(self, folder, ok=True):
        gates.write_receipt(folder, "mark", ok, ["mark/master.svg"], {"finding": "none"})

    def test_no_receipt(self, brand):
        approve_all(brand, "taste")
        with pytest.raises(gates.GateError, match="design-os-brand mark"):
            gates.approve(brand, "mark", "Jang", "ok")

    def test_failed_receipt(self, brand):
        approve_all(brand, "taste")
        self.receipt(brand, ok=False)
        with pytest.raises(gates.GateError, match="failed"):
            gates.approve(brand, "mark", "Jang", "ok")

    def test_old_receipt(self, brand):
        approve_all(brand, "taste")
        self.receipt(brand)
        (brand / "mark/master.svg").write_text("changed later", encoding="utf-8")
        with pytest.raises(gates.GateError, match="run it again"):
            gates.approve(brand, "mark", "Jang", "ok")

    def test_a_file_that_comes_later_makes_the_receipt_old(self, brand):
        approve_all(brand, "taste")
        body = (brand / "mark/master.svg").read_text(encoding="utf-8")
        (brand / "mark/master.svg").unlink()
        self.receipt(brand)
        (brand / "mark/master.svg").write_text(body, encoding="utf-8")
        with pytest.raises(gates.GateError, match="run it again"):
            gates.approve(brand, "mark", "Jang", "ok")

    @pytest.mark.parametrize("text", ["{", "[]", "{}", '{"sections_sha256": "", "files": [], "ok": true, "result": 3}'])
    def test_a_receipt_that_cannot_be_read_asks_for_the_check_again(self, brand, text):
        approve_all(brand, "taste")
        self.receipt(brand)
        (brand / "checks/mark.json").write_text(text, encoding="utf-8")
        with pytest.raises(gates.GateError, match="is damaged; run it again with `design-os-brand mark`"):
            gates.approve(brand, "mark", "Jang", "ok")

    def test_receipt_for_other_record_values(self, brand, edit):
        approve_all(brand, "taste")
        self.receipt(brand)
        edit(brand, lambda d: d["surfaces"][0].update(mark_width_mm=8))
        with pytest.raises(gates.GateError, match="run it again"):
            gates.approve(brand, "mark", "Jang", "ok")

    def test_good_receipt_is_bound_to_the_approval(self, brand):
        approve_all(brand, "taste")
        self.receipt(brand)
        gates.approve(brand, "mark", "Jang", "ok")
        assert "checks/mark.json" in [f["path"] for f in rec.load(brand)["approvals"][-1]["files"]]
        body = json.loads((brand / "checks/mark.json").read_text(encoding="utf-8"))
        assert body["ok"] is True and body["result"] == {"finding": "none"}


@pytest.mark.parametrize("name", ["mark", "colour", "system"])
def test_another_printing_process_makes_earlier_results_stale(brand, name):
    data = rec.load(brand)
    sections = gates.CHECK_SECTIONS.get(name) or gates.SECTIONS[name]
    before = gates.view(data, sections, name)
    data["surfaces"][0]["process"] = "flexo"
    assert gates.view(data, sections, name) != before


def test_taste_needs_a_picture_not_a_note_about_one(brand, edit):
    gates.approve(brand, "foundation", "Jang", "Đúng rồi")
    (brand / "refs/hero.md").write_text("a jar I like", encoding="utf-8")
    edit(brand, lambda d: d["taste"]["heroes"][0].update(file="refs/hero.md"))
    with pytest.raises(gates.GateError, match="keep a picture of it"):
        gates.approve(brand, "taste", "Jang", "Đúng gu tôi")


def test_an_empty_part_is_named_with_its_fields(brand, edit):
    edit(brand, lambda d: d.pop("foundation"))
    line, = gates.empty(rec.load(brand), "foundation")
    assert line == "`foundation`: audience, promise, proof, character, refuses"
    with pytest.raises(gates.GateError, match="audience, promise"):
        gates.approve(brand, "foundation", "Jang", "Đúng rồi")
