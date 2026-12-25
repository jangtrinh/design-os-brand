"""What a brand beyond the pack hands over: the print files of its clothes and things, the launch pictures with their posts, what moves, and its page.

`pack.py` calls `fill`. A brand without these parts gets none of these folders.
"""
import re
import shutil
from pathlib import Path

from design_os_brand import kit, launch, named
from page import rec

NAMES = {
    "vi": {"goods": "do-dung", "maker": "GUI-XUONG.md", "launch": "ra-mat", "posts": "LICH-DANG.md", "motion": "chuyen-dong", "web": "trang",
           "rows": {"goods": "File in của áo và đồ dùng, kèm trang ghi cỡ, chỗ in, mực cho xưởng", "launch": "Ảnh ra mắt và lời từng bài đăng", "motion": "Logo chuyển động và phim", "web": "Trang web: mở `{0}`"},
           "title": "{0}: gửi xưởng áo và đồ dùng", "note": "Số liệu lấy từ hồ sơ thương hiệu. Chưa đặt món nào khi chủ thương hiệu chưa đồng ý.", "colour": "Màu món đồ", "size": "Cỡ",
           "print": "{0}: rộng {1:g} mm, in {2}, {3}, mực {4}", "area": "vùng in xưởng cho: {0:g} x {1:g} mm", "none": "Xưởng cho biết vùng in lớn nhất", "ask": "Hỏi xưởng",
           "ways": {"screen-print": "lụa", "sublimation": "chuyển nhiệt", "embroidery": "thêu", "engraving": "khắc", "direct-to-garment": "phun thẳng lên vải", "transfer": "ép chuyển"},
           "sizes": {"chest": "ngực", "long": "dài", "wide": "rộng", "high": "cao", "handle": "quai", "strap": "bản quai", "round": "vòng", "front": "mặt trước", "sleeve": "tay"},
           "calendar": "{0}: lịch đăng", "rule": "Không bài nào tự đăng. Chỗ trong ngoặc vuông là thông tin chưa ai cho.", "day": "Ngày {0:+d}", "zero": "Ngày mở bán", "needs": "Phải xong trước", "who": "Người đăng"},
    "en": {"goods": "goods", "maker": "FOR-THE-MAKER.md", "launch": "launch", "posts": "POSTS.md", "motion": "motion", "web": "page",
           "rows": {"goods": "Print files of the clothes and things, and a page with sizes, places and inks for the maker", "launch": "The launch pictures and the words of each post", "motion": "The mark in motion, and the film", "web": "The web page: open `{0}`"},
           "title": "{0}: for the maker of clothes and things", "note": "The numbers come from the brand record. Nothing is ordered before the owner agrees.", "colour": "Colour of the thing", "size": "Size",
           "print": "{0}: {1:g} mm wide, {2}, {3}, ink {4}", "area": "print area the maker gave: {0:g} x {1:g} mm", "none": "The maker says how large a print may be", "ask": "Ask the maker",
           "ways": {}, "sizes": {}, "calendar": "{0}: the posts", "rule": "Nothing here posts by itself. A place in square brackets is a fact nobody has given yet.", "day": "Day {0:+d}", "zero": "Launch day",
           "needs": "Must be true first", "who": "Posted by"},
}


def _goods(pack, words):
    data, room = pack.data, pack.room("goods")
    known = {row["role"]: row["name"] for row in data["colours"]}
    rows = [f"# {words['title'].format(data['identity']['name'])}", "", words["note"], ""]
    for thing in data["goods"]:
        size = ", ".join(f"{words['sizes'].get(key, key)} {value:g} mm" for key, value in thing.get("size", {}).items() if not isinstance(value, str))
        rows += [f"## {thing['object']}", "", f"- {words['colour']}: {known[thing['colour']]}", *([f"- {words['size']}: {size}"] if size else [])]
        for one in thing["prints"]:
            name = f"{thing['id']}-{one['id']}{Path(one['file']).suffix}"
            pack.copy(one["file"], room, name)
            area = words["area"].format(*one["area_mm"]["size"]) if "area_mm" in one else words["none"]
            rows.append(f"- `{name}` " + words["print"].format(one["where"], one["width_mm"], words["ways"].get(one["process"], one["process"]), area, ", ".join(known[role] for role in one["colours"])))
        rows += [f"- {words['ask']}: {line}" for line in thing.get("ask_the_maker", [])] + [""]
    (room / words["maker"]).write_text("\n".join(rows).rstrip() + "\n", encoding="utf-8")


def _launch(pack, words):
    table, room = launch.table(pack.brand, pack.data), pack.room("launch")
    for row in table["pictures"]:
        if not rec.inside(pack.brand, row["file"]).is_file():
            raise SystemExit(f"cannot pack: {row['file']} is not there; run `python studio/launch.py BRAND`")
    for post in table.get("posts", []):
        for name in post["pictures"]:
            if not rec.inside(pack.brand, name).is_file():
                raise SystemExit(f"cannot pack: post {post['id']} carries {name}, and the brand folder has no such file; put it there, or take it out of the post")
    handed = launch.handed([*(row["file"] for row in table["pictures"]), *(name for post in table.get("posts", []) for name in post["pictures"])])
    for name, to in handed.items():
        (room / to).parent.mkdir(parents=True, exist_ok=True)
        pack.copy(name, (room / to).parent)
    rows = [f"# {words['calendar'].format(pack.data['identity']['name'])}", "", words["rule"], ""]
    for post in sorted(table.get("posts", []), key=lambda one: one["day"]):
        rows += [f"## {words['day'].format(post['day']) if post['day'] else words['zero']}, {post['channel']}", "", post["words"], "", *(f"- `{handed[name]}`" for name in post["pictures"]),
                 *(f"- {words['needs']}: {need}" for need in post.get("needs", [])), f"- {words['who']}: {post['posted_by']}", ""]
    if table.get("posts"):
        (room / words["posts"]).write_text("\n".join(rows).rstrip() + "\n", encoding="utf-8")


def _motion(pack):
    said = pack.data["motion"]
    names = [re.sub(r"\.json$", end, said["mark"]) for end in (".svg", ".mp4") if "mark" in said]
    films = [one["file"] for one in said.get("films", [])]
    tall = [str(Path(name).with_stem(Path(name).stem + "-tall")) for name in films]
    for name in dict.fromkeys([*names, *films]):
        if not rec.inside(pack.brand, name).is_file():
            raise SystemExit(f"cannot pack: {name} is not there; run `python studio/{'motion' if name in names else 'film'}.py BRAND`")
    for name in dict.fromkeys([*names, *films, *(one for one in tall if rec.inside(pack.brand, one).is_file())]):
        pack.copy(name, pack.room("motion"))


def _pages(pack, words):
    """Each page with every file it loads, in the places it looks for them."""
    first = []
    for place in pack.data.get("places", {}).get("seen_in", []):
        if place["kind"] == "page":
            for name in [place["file"], *kit.needed(pack.brand, {"places": {"seen_in": [place]}})]:
                source, to = named.on_disk(pack.brand, name), pack.room("web") / name
                if not source.is_file():
                    raise SystemExit(f"cannot pack: {place['file']} loads {name}, and the brand folder has no such file")
                to.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(source, to)
            first.append(f"{words['web']}/{place['file']}")
    return first


def fill(pack):
    """Makes the folders that this brand has something for, and gives the line about each for the first page."""
    words = NAMES[pack.language]
    pack.names = {**pack.names, **{key: words[key] for key in ("goods", "launch", "motion", "web")}}
    rows = dict(words["rows"])
    if pack.data.get("goods"):
        _goods(pack, words)
    if pack.data.get("launch"):
        _launch(pack, words)
    if pack.data.get("motion"):
        _motion(pack)
    pages = _pages(pack, words)
    rows["web"] = rows["web"].format("`, `".join(pages))
    return {words[key]: said for key, said in rows.items() if (pack.out / words[key]).exists()}
