"""The look sheet: the examples pass, and a print file with a planted fault fails the item that must see it."""
import shutil
from types import SimpleNamespace

import pytest
from PIL import Image

from design_os_brand import artwork, pdf, pictures, printfile
from shipped import BOX, LABEL, copy, needs_press, surface_of

pytestmark = [needs_press, pytest.mark.skipif(any(not shutil.which(n) for n in pictures.NEEDS), reason="librsvg or Poppler is missing")]


@pytest.fixture(scope="module", params=[LABEL, BOX], ids=["label", "box"])
def brand(request, tmp_path_factory):
    return copy(request.param, tmp_path_factory.mktemp("look"))


@pytest.fixture
def fail(brand, tmp_path):
    def run():
        return {item for item, ok, _ in pictures.look(brand, surface_of(brand)["id"], tmp_path / "sheet.png") if not ok}
    return run


def writer(monkeypatch, page=pdf.Page, save=pdf.save):
    monkeypatch.setattr(printfile, "pdf", SimpleNamespace(Page=page, save=save))


def without(numbers):
    class Page(pdf.Page):
        drawn = 0

        def fill(self, *args, **options):
            if self.drawn not in numbers:
                super().fill(*args, **options)
            self.drawn += 1
    return Page


def test_an_example_passes_and_leaves_both_pictures(brand, fail, tmp_path):
    assert fail() == set()
    sheet, bare = Image.open(tmp_path / "sheet.png"), Image.open(tmp_path / f"{surface_of(brand)['id']}-strangers.png")
    assert sheet.width == bare.width and bare.height < sheet.height
    fifth = bare.width // len(pictures.TURNS)
    assert all(pictures._drawn(bare.convert("RGB").crop((n * fifth, 0, (n + 1) * fifth, bare.height))) for n in range(5))


def mark_shape(shapes):
    return next(n for n, s in enumerate(shapes) if s.groups[0] != "background" and "text" not in s.data)


def smallest_words(shapes):
    return min((n for n, s in enumerate(shapes) if "text" in s.data), key=lambda n: shapes[n].area.area)


def smallest_scene_shape(shapes):
    return min((n for n, s in enumerate(shapes) if s.groups[0] == "background" and s.fill != "#ffffff"), key=lambda n: shapes[n].area.area)


@pytest.mark.parametrize("which", [mark_shape, smallest_words, smallest_scene_shape])
def test_a_print_file_that_lost_one_shape_fails(brand, fail, monkeypatch, which):
    shapes = artwork.load(brand, surface_of(brand)).drawing.shapes
    writer(monkeypatch, without({which(shapes)}))
    assert fail() == {"L2"}


def test_a_shape_in_the_wrong_ink_fails(brand, fail, monkeypatch):
    class Page(pdf.Page):
        def fill(self, contours, ink, *args, **options):
            super().fill(contours, [0, 0, 0, 60] if ink != [0, 0, 0, 0] else ink, *args, **options)
    writer(monkeypatch, Page)
    assert "L2" in fail()


def test_an_empty_print_file_fails(fail, monkeypatch):
    class Page(pdf.Page):
        def fill(self, *args, **options):
            pass

        def lines(self, rows, ink, *args):
            super().lines(rows[:1], (ink[0], [0, 0, 0, 0]), *args)
    writer(monkeypatch, Page)
    assert "L1" in fail()


def test_a_wrong_cut_size_fails(fail, monkeypatch):
    writer(monkeypatch, save=lambda path, page, trim, *rest: pdf.save(path, page, (trim[0], trim[1], trim[2] - 0.5, trim[3]), *rest))
    assert fail() == {"L3"}


def test_a_live_font_fails(fail, monkeypatch):
    def save(*args):
        path = pdf.save(*args)
        font = b"/Font << /F1 << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> >> "
        path.write_bytes(path.read_bytes().replace(b"/Resources << ", b"/Resources << " + font))
        return path
    writer(monkeypatch, save=save)
    assert fail() == {"L4"}


def test_a_spot_ink_nobody_named_fails(fail, monkeypatch):
    class Page(pdf.Page):
        def paint(self, ink, stroke=False):
            return super().paint(("Mystery Ink", ink[1]) if ink[0] == "Dieline" else ink, stroke)
    writer(monkeypatch, Page)
    assert fail() == {"L5"}


def test_a_missing_program_is_named(brand, tmp_path, monkeypatch):
    monkeypatch.setattr(pictures, "NEEDS", ("no-such-program",))
    with pytest.raises(pictures.LookError, match="no-such-program"):
        pictures.look(brand, surface_of(brand)["id"], tmp_path / "sheet.png")
