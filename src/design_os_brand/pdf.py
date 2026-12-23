"""A small PDF writer for print: exact ink values, named spot inks, overprint, layers, and the trim and bleed boxes."""
import zlib

MM = 72 / 25.4


def number(value):
    return f"{value:.4f}".rstrip("0").rstrip(".") or "0"


def words(text):
    """A PDF text string that can hold Vietnamese."""
    return "<" + ("\ufeff" + text).encode("utf-16-be").hex().upper() + ">"


def name(text):
    return "/" + "".join(c if c.isascii() and c.isalnum() or c in "-_." else "".join(f"#{b:02X}" for b in c.encode("utf-8")) for c in text)


class Page:
    """Drawing happens in millimetres with y pointing down, as in the artwork."""

    def __init__(self, width, height):
        self.width, self.height = width, height
        self.body, self.spots, self.layers = [], {}, []

    def _spot(self, ink, alternate):
        self.spots.setdefault(ink, alternate)
        return f"S{list(self.spots).index(ink)}"

    def paint(self, ink, stroke=False):
        """ink is four percentages, or (spot name, four percentages that stand in for it on screen)."""
        if isinstance(ink[0], str):
            space = self._spot(*ink)
            return f"/{space} CS 1 SCN" if stroke else f"/{space} cs 1 scn"
        return " ".join(number(v / 100) for v in ink) + (" K" if stroke else " k")

    def fill(self, contours, ink, even_odd=False, overprint=False):
        path = []
        for contour in contours:
            for command, *points in contour:
                path.append(" ".join(f"{number(x)} {number(y)}" for x, y in points) + f" {command}")
            path.append("h")
        self.body.append(f"/{'Over' if overprint else 'Knock'} gs {self.paint(ink)} {' '.join(path)} {'f*' if even_odd else 'f'}")

    def lines(self, rows, ink, width_mm, dash=""):
        path = " ".join(f"{number(a)} {number(b)} m {number(c)} {number(d)} l" for (a, b), (c, d) in rows)
        self.body.append(f"/Over gs {self.paint(ink, True)} {number(width_mm)} w [{dash}] 0 d {path} S")

    def layer(self, title):
        self.layers.append(title)
        self.body.append(f"/OC /L{len(self.layers) - 1} BDC")

    def end_layer(self):
        self.body.append("EMC")


def save(path, page, trim, bleed, title, note):
    """trim and bleed are (left, top, right, bottom) in millimetres from the top left corner."""
    height = page.height * MM

    def box(b):
        return f"[{number(b[0] * MM)} {number(height - b[3] * MM)} {number(b[2] * MM)} {number(height - b[1] * MM)}]"
    content = f"q {number(MM)} 0 0 {number(-MM)} 0 {number(height)} cm\n" + "\n".join(page.body) + "\nQ\n"
    packed = zlib.compress(content.encode("ascii"), 9)
    first = 6
    tint = first + len(page.spots)
    spots = " ".join(f"/S{i} {first + i} 0 R" for i in range(len(page.spots)))
    layers = " ".join(f"/L{i} {tint + i} 0 R" for i in range(len(page.layers)))
    refs = " ".join(f"{tint + i} 0 R" for i in range(len(page.layers)))
    objects = [
        f"<< /Type /Catalog /Pages 2 0 R /OCProperties << /OCGs [{refs}] /D << /ON [{refs}] /Order [{refs}] >> >> >>",
        "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {number(page.width * MM)} {number(height)}] /TrimBox {box(trim)} "
        f"/BleedBox {box(bleed)} /Contents 4 0 R /Resources << /ColorSpace << {spots} >> /Properties << {layers} >> /ExtGState "
        "<< /Over << /OP true /op true /OPM 1 >> /Knock << /OP false /op false >> >> >> >>",
        b"<< /Length %d /Filter /FlateDecode >>\nstream\n" % len(packed) + packed + b"\nendstream",
        f"<< /Title {words(title)} /Subject {words(note)} /Creator (design-os-brand) /Trapped /False >>",
        *(f"[/Separation {name(ink)} /DeviceCMYK << /FunctionType 2 /Domain [0 1] /C0 [0 0 0 0] "
          f"/C1 [{' '.join(number(v / 100) for v in mix)}] /N 1 >>]" for ink, mix in page.spots.items()),
        *(f"<< /Type /OCG /Name {words(layer)} >>" for layer in page.layers),
    ]
    out, places = bytearray(b"%PDF-1.6\n%\xe2\xe3\xcf\xd3\n"), []
    for index, item in enumerate(objects, 1):
        places.append(len(out))
        out += b"%d 0 obj\n" % index + (item if isinstance(item, bytes) else item.encode("ascii")) + b"\nendobj\n"
    start = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objects) + 1)
    out += b"".join(b"%010d 00000 n \n" % place for place in places)
    out += b"trailer\n<< /Size %d /Root 1 0 R /Info 5 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objects) + 1, start)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(bytes(out))
    return path
