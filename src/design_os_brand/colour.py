"""Measure what a press does to each brand colour, through a named press profile, and check readable pairs."""
import math

from PIL import Image, ImageCms

from design_os_brand import limits, profiles, record as rec

WHITE = (0.96422, 1.0, 0.82521)
TO_XYZ = ((0.4360747, 0.3850649, 0.1430804), (0.2225045, 0.7168786, 0.0606169), (0.0139322, 0.0971045, 0.7141733))
TO_RGB = ((3.1338561, -1.6168667, -0.4906146), (-0.9787684, 1.9161415, 0.0334540), (0.0719453, -0.2289914, 1.4052427))
PAIR_LIMIT = {"text": "contrast-text", "large-text": "contrast-large-text", "graphic": "contrast-graphic"}


def _linear(v):
    return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4


def _curved(v):
    v = min(max(v, 0), 1)
    return 12.92 * v if v <= 0.0031308 else 1.055 * v ** (1 / 2.4) - 0.055


def lab_of(srgb):
    linear = [_linear(v) for v in srgb]
    xyz = [sum(m * v for m, v in zip(row, linear)) / w for row, w in zip(TO_XYZ, WHITE)]
    x, y, z = (v ** (1 / 3) if v > 216 / 24389 else (24389 / 27 * v + 16) / 116 for v in xyz)
    return 116 * y - 16, 500 * (x - y), 200 * (y - z)


def srgb_of(lab):
    """The nearest screen colour to a measured one, for showing the printed look."""
    y = (lab[0] + 16) / 116
    parts = (y + lab[1] / 500, y, y - lab[2] / 200)
    xyz = [(p ** 3 if p ** 3 > 216 / 24389 else (116 * p - 16) * 27 / 24389) * w for p, w in zip(parts, WHITE)]
    return tuple(round(_curved(sum(m * v for m, v in zip(row, xyz))), 4) for row in TO_RGB)


def dyed(ink, below):
    """What a dye without white makes of the colour below it: each of the three lights passes both."""
    return [_curved(_linear(a) * _linear(b)) for a, b in zip(ink, below)]


def luminance(srgb):
    return sum(k * _linear(v) for k, v in zip((0.2126, 0.7152, 0.0722), srgb))


def contrast(one, two):
    light, dark = sorted((luminance(one), luminance(two)), reverse=True)
    return (light + 0.05) / (dark + 0.05)


def difference(one, two):
    """CIEDE2000."""
    (l1, a1, b1), (l2, a2, b2) = one, two
    mean_c7 = ((math.hypot(a1, b1) + math.hypot(a2, b2)) / 2) ** 7
    g = 0.5 * (1 - math.sqrt(mean_c7 / (mean_c7 + 25 ** 7)))
    a1, a2 = a1 * (1 + g), a2 * (1 + g)
    c1, c2 = math.hypot(a1, b1), math.hypot(a2, b2)
    h1, h2 = (math.degrees(math.atan2(b, a)) % 360 if a or b else 0 for a, b in ((a1, b1), (a2, b2)))
    turn, total = h2 - h1, h1 + h2
    if c1 * c2 == 0:
        turn, middle = 0, total
    else:
        turn += 360 if turn < -180 else -360 if turn > 180 else 0
        middle = total / 2 if abs(h1 - h2) <= 180 else (total + 360) / 2 if total < 360 else (total - 360) / 2
    dl, dc = l2 - l1, c2 - c1
    dh = 2 * math.sqrt(c1 * c2) * math.sin(math.radians(turn / 2))
    ml, mc = (l1 + l2) / 2, (c1 + c2) / 2
    t = (1 - 0.17 * math.cos(math.radians(middle - 30)) + 0.24 * math.cos(math.radians(2 * middle))
         + 0.32 * math.cos(math.radians(3 * middle + 6)) - 0.20 * math.cos(math.radians(4 * middle - 63)))
    sl = 1 + 0.015 * (ml - 50) ** 2 / math.sqrt(20 + (ml - 50) ** 2)
    sc, sh = 1 + 0.045 * mc, 1 + 0.015 * mc * t
    rt = (-2 * math.sqrt(mc ** 7 / (mc ** 7 + 25 ** 7))
          * math.sin(math.radians(60 * math.exp(-((middle - 275) / 25) ** 2))))
    return math.sqrt((dl / sl) ** 2 + (dc / sc) ** 2 + (dh / sh) ** 2 + rt * dc / sc * dh / sh)


class Press:
    """One press profile. Results are rounded to whole percent of ink, because that is what goes into the file."""

    def __init__(self, path):
        profile, way = ImageCms.getOpenProfile(path), ImageCms.Intent.RELATIVE_COLORIMETRIC
        self._mix = ImageCms.buildTransform(ImageCms.createProfile("sRGB"), profile, "RGB", "CMYK", way,
                                            ImageCms.Flags.BLACKPOINTCOMPENSATION)
        self._look = ImageCms.buildTransform(profile, ImageCms.createProfile("LAB"), "CMYK", "LAB", way)

    def ink(self, srgb):
        pixel = Image.new("RGB", (1, 1), tuple(round(v * 255) for v in srgb))
        return [round(v / 255 * 100) for v in ImageCms.applyTransform(pixel, self._mix).getpixel((0, 0))]

    def lab(self, cmyk):
        pixel = Image.new("CMYK", (1, 1), tuple(round(v / 100 * 255) for v in cmyk))
        level, a, b = ImageCms.applyTransform(pixel, self._look).getpixel((0, 0))
        return level / 255 * 100, a - 128, b - 128


def printed(data, surface=None):
    """The colours that may reach a press: all of them, or the ones that this surface names."""
    only = (surface or {}).get("colours")
    return [colour for colour in data["colours"] if "screen_only" not in colour and (not only or colour["role"] in only)]


def inks(data, surface):
    """How many inks print each colour on this surface. None when nobody can know yet."""
    known = profiles.by_hash(surface["press"]["profile_sha256"]) if "press" in surface else None
    press = Press(known["path"]) if known else None

    def count(colour):
        if "spot" in colour:
            return 1
        mix = colour.get("cmyk") or (press.ink(colour["srgb"]) if press else None)
        return None if mix is None else sum(1 for v in mix if v > 0)
    return {colour["role"]: count(colour) for colour in printed(data, surface)}


def _measure(colour, press):
    ink = colour.get("cmyk") or press.ink(colour["srgb"])
    printed = press.lab(ink)
    row = {"role": colour["role"], "name": colour["name"], "srgb": colour["srgb"], "cmyk": ink,
           "ink_chosen_by": "owner" if "cmyk" in colour else "profile", "total_ink": sum(ink),
           "printed_srgb": list(srgb_of(printed)), "difference": round(difference(lab_of(colour["srgb"]), printed), 2)}
    if "spot" in colour:
        row["spot"] = colour["spot"]
    return row


def _surface(data, surface):
    row = {"surface": surface["id"], "material": surface["material"], "colours": [], "state": "not verified"}
    if "press" not in surface:
        return {**row, "why": "no press profile is chosen; list them with `design-os-brand profiles`"}, []
    profile = profiles.by_hash(surface["press"]["profile_sha256"])
    if not profile:
        return {**row, "why": f"the profile {surface['press']['profile_name']} is not on this machine"}, []
    most_ink = limits.pick("total-ink", surface["material"], surface)
    apart = limits.pick("colour-difference", surface["material"], surface)
    press, findings = Press(profile["path"]), []
    for colour in printed(data, surface):
        found = _measure(colour, press)
        row["colours"].append(found)
        base = {"surface": surface["id"], "role": colour["role"]}
        if found["difference"] > apart["value"] and "spot" not in colour:
            findings.append({"kind": "colour-difference", **base, "measured": found["difference"], "limit": apart["value"],
                             "advice": "the press cannot mix this colour; `printed_srgb` in checks/colour.json is the nearest it can reach. Take that one, or name a spot ink"})
        # a spot ink is one plate; its CMYK build is only a preview and never reaches the press
        if found["total_ink"] > most_ink["value"] and "spot" not in colour:
            findings.append({"kind": "total-ink", **base, "measured": found["total_ink"], "limit": most_ink["value"],
                             "advice": "too much ink to dry; write a lighter build in `cmyk`"})
    row.update(state="measured", profile=profile["name"], condition=surface["press"]["condition"],
               limits={"colour_difference": apart, "total_ink": most_ink})
    return row, findings


def _pairs(data):
    values = {colour["role"]: colour["srgb"] for colour in data["colours"]}
    rows, findings = [], []
    for pair in data["pairs"]:
        limit = limits.pick(PAIR_LIMIT[pair["use"]])
        exact = contrast(values[pair["front"]], values[pair["back"]])
        name = f"{pair['front']} on {pair['back']}"
        rows.append({"pair": name, "use": pair["use"], "contrast": math.floor(exact * 100) / 100, "limit": limit})
        if exact < limit["value"]:
            findings.append({"kind": "contrast", "pair": name, "measured": math.floor(exact * 100) / 100,
                             "limit": limit["value"], "advice": "make one of the two darker or lighter"})
    return rows, findings


def proof(folder):
    data = rec.load(folder)
    pairs, findings = _pairs(data)
    rows = []
    for surface in data["surfaces"]:
        if surface["material"] != "screen":
            row, found = _surface(data, surface)
            rows.append(row)
            findings += found
    verified = all(row["state"] == "measured" for row in rows)
    return {"ok": verified and not findings, "verified": verified, "surfaces": rows, "pairs": pairs, "findings": findings,
            "note": "Measured through the profile with paper white as white. A press proof is still needed."}
