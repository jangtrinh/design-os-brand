"""The page a printer reads first: for each file its size, board, inks, glue and blanks, and what the printer still has to confirm."""
import flats
from design_os_brand import artwork, blanks, colour, limits, printfile
from design_os_brand.compose import hex_of

WORDS = {
    "vi": {"title": "{0}: gửi xưởng in", "size": "Cỡ tờ phẳng", "board": "Vật liệu", "way": "Cách in", "inks": "Mực", "lines": "Đường bế", "glue": "Dán", "bleed": "Tràn màu", "blank": "Còn ô trống",
           "draft": "BẢN NHÁP, không đem in", "final": "Đã duyệt", "said": "mực riêng, không in ra: {0}", "none": "chưa chọn", "spot": "mực pha {0}, gần với {1}",
           "flap": "ở tai dán ({0})", "folded": "gấp xong {0}", "equal": "{0} tấm, mỗi tấm {1}", "sheet": "cả tờ {0}", "past": "{0} mm ra ngoài đường cắt", "borrowed": "chưa chọn; các phép kiểm dùng giới hạn của {0}",
           "ask": "Xưởng xác nhận giúp", "asks": ["Hồ sơ màu và tổng mực tối đa của máy in.", "Tràn màu ghi dưới đây có đủ không.",
                                                    "Loại giấy hoặc màng, độ dày, chiều thớ giấy.", "Keo dán và chỗ chừa mực ở tai dán.",
                                                    "Một bản in thử có màu chuẩn để ký, và một mẫu cắt gấp từ đúng vật liệu."],
           "note": "File không phải PDF/X. Số liệu lấy từ hồ sơ thương hiệu và chính file in.",
           "stuff": {"coated-board": "giấy tráng phủ", "uncoated-board": "giấy không tráng phủ", "corrugated-board": "giấy sóng", "adhesive-label": "nhãn dán"}},
    "en": {"title": "{0}: for the printer", "size": "Flat size", "board": "Material", "way": "Printing", "inks": "Inks", "lines": "Cutting form", "glue": "Glue", "bleed": "Bleed", "blank": "Blanks left",
           "draft": "DRAFT, not for print", "final": "Approved", "said": "separate inks that do not print: {0}", "none": "not chosen", "spot": "mixed ink {0}, near {1}",
           "flap": "on the glue flap ({0})", "folded": "{0} when folded", "equal": "{0} pieces, {1} each", "sheet": "whole sheet {0}", "past": "{0} mm past the cut line", "borrowed": "not chosen; checked with the limits of {0}",
           "ask": "Please confirm", "asks": ["The colour profile and the total ink limit of the press.", "Whether the bleed below is enough.",
                                             "The board or film, its thickness and its grain direction.", "The glue, and the area to keep free of ink on the glue flap.",
                                             "A colour proof to sign, and one sample cut and folded from the real material."],
           "note": "This is not a PDF/X file. The numbers come from the brand record and the print files themselves.",
           "stuff": {"coated-board": "coated board", "uncoated-board": "uncoated board", "corrugated-board": "corrugated board", "adhesive-label": "adhesive label"}},
}


def _mix(cmyk):
    return " ".join(f"{letter}{round(value)}" for letter, value in zip("CMYK", cmyk) if round(value)) or "0"


def _inks(data, surface, art, words):
    builds, used = printfile._builds(data, surface), {shape.fill for shape in art.drawing.shapes}
    rows = [(one["name"], builds[hex_of(one["srgb"])]) for one in colour.printed(data) if hex_of(one["srgb"]) in used]
    return "; ".join(f"{name}: {words['spot'].format(mix[0], _mix(mix[1])) if isinstance(mix, tuple) else _mix(mix)}" for name, mix in rows
                     if isinstance(mix, tuple) or any(mix))


def _one(brand, data, surface, name, state, words, comma):
    art = artwork.load(brand, surface)
    lines = [title for part, (title, _, _) in printfile.LINES.items() if not getattr(art.box, part).is_empty]
    way, press = surface.get("process", words["none"]), surface.get("press")
    press = [*([] if way in press["condition"] else [way]), press["condition"], press["profile_name"]] if press else [way]
    reach = f"{limits.pick('bleed', surface['material'], surface)['value']:g}"
    rows = {"size": flats.measured(words, surface["dieline"]["size_mm"], art.box.blank), "board": surface.get("stock") or words["borrowed"].format(words["stuff"][surface["material"]]),
            "way": ", ".join(dict.fromkeys(press)), "inks": _inks(data, surface, art, words), "lines": words["said"].format(", ".join(lines)),
            "bleed": words["past"].format(reach.replace(".", ",") if comma else reach)}
    rows |= {"glue": words["flap"].format(", ".join(art.box.glue))} if art.box.glue else {}
    left = blanks.of(art)
    rows |= {"blank": ", ".join(left)} if left else {}
    return [f"## {surface['object']}", "", f"`{name}`. {words[state]}.", "", *(f"- {words[key]}: {said}" for key, said in rows.items()), ""]


def page(brand, data, files, language):
    """`files` lists (surface, file name, draft or final)."""
    words = WORDS[language]
    rows = [f"# {words['title'].format(data['identity']['name'])}", "", words["note"], "", f"**{words['ask']}**", "", *(f"- {line}" for line in words["asks"]), ""]
    for surface, name, state in files:
        rows += _one(brand, data, surface, name, state, words, language == "vi")
    return "\n".join(rows).rstrip() + "\n"
