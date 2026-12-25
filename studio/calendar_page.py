#!/usr/bin/env python3
"""The launch calendar as one page a person can post from: the words to copy, the pictures, what must be true first, and who posts.

    python studio/calendar_page.py BRAND OUT.html

It reads the same table as studio/launch.py. Pictures and fonts are links into the brand folder, so keep the page on the same computer.
It never posts, and it never says that a condition is met: a person writes `met` into the table, with their own words.
A post is marked as ready only when nothing waits, the `launch` check finds no fault in it or its pictures, and the owner has approved `launch`.
"""
import argparse
import html
import os
from pathlib import Path

from page import hex_of, rec

from design_os_brand import blanks, gates, launch, launch_check, own_files

WORDS = {
    "vi": {"title": "Lịch ra mắt", "wait": "Còn chờ", "ready": "Đăng được", "copy": "Chép chữ", "copied": "Đã chép", "by": "Người đăng", "watch": "Nhìn một số", "met": "xác nhận ngày",
           "day": "Ngày mở bán", "before": "{} ngày trước mở bán", "after": "{} ngày sau mở bán", "sum": "{0} bài, {1} bài còn chờ.", "fill": "Điền {}", "fault": "Sửa lỗi ở {0}: {1}", "gate": "Chủ thương hiệu duyệt ra mắt",
           "note": "Chỗ tô màu là thông tin chưa ai cho. Điền xong mới đăng."},
    "en": {"title": "Launch calendar", "wait": "Waiting for", "ready": "May go out", "copy": "Copy words", "copied": "Copied", "by": "Posted by", "watch": "Look at one number", "met": "confirmed on",
           "day": "Launch day", "before": "{} days before launch", "after": "{} days after launch", "sum": "{0} posts, {1} still waiting.", "fill": "Fill in {}", "fault": "Fix {0}: {1}", "gate": "The owner approves the launch",
           "note": "A coloured place is a fact nobody has given yet. Fill it in before you post."}}
STYLE = """
@font-face{font-family:Large;src:url("%(bold)s")}@font-face{font-family:Read;src:url("%(text)s")}
*{box-sizing:border-box}body{margin:0;background:%(paper)s;color:%(ink)s;font:400 17px/1.55 Read,sans-serif}
main{max-width:1080px;margin:0 auto;padding:64px 24px 96px}h1,h2{font-family:Large,sans-serif;font-weight:400;text-wrap:balance}h1{font-size:44px;line-height:1.1;margin:0 0 12px}
h2{font-size:24px;line-height:1.25;margin:0}p{margin:0}article{display:grid;grid-template-columns:minmax(0,1fr) 300px;gap:16px 48px;padding:40px 0;border-top:1px solid %(line)s;margin-top:40px}
article+article{margin-top:0}.when{grid-column:1/-1;display:flex;flex-wrap:wrap;gap:4px 24px;align-items:baseline}.words{white-space:pre-line;max-width:62ch}mark{background:%(accent)s;color:%(ink)s;padding:0 .2em}
aside{display:grid;gap:12px;align-content:start}aside img{max-width:100%%;max-height:340px;display:block}aside div{display:grid;grid-auto-flow:column;gap:8px;justify-content:start}ul{margin:0;padding-left:1.1em}li{margin:4px 0}
button{font:inherit;color:%(paper)s;background:%(ink)s;border:0;border-radius:6px;min-height:44px;padding:0 20px;cursor:pointer;justify-self:start}button:hover{opacity:.86}button:focus-visible{outline:3px solid %(accent)s;outline-offset:2px}
section{display:grid;gap:20px;align-content:start}b{font-family:Large,sans-serif;font-weight:400}@media(max-width:760px){article{grid-template-columns:minmax(0,1fr)}main{padding:40px 16px}}
"""
SCRIPT = """document.querySelectorAll("button").forEach(b=>b.onclick=async()=>{await navigator.clipboard.writeText(b.closest("section").querySelector(".words").textContent);
const was=b.textContent;b.textContent=b.dataset.done;setTimeout(()=>b.textContent=was,1600)})"""


def tones(data):
    """Ink, paper and one accent of the brand: the darkest and the lightest colour, and the most coloured of the light ones."""
    known = sorted((one["srgb"] for one in data["colours"]), key=sum)
    light = [one for one in known if sum(one) > 1.6] or known[-1:]
    return hex_of(known[0]), hex_of(known[-1]), hex_of(max(light, key=lambda one: max(one) - min(one)))


def when(post, day, said):
    count = abs(post["day"])
    told = said["day"] if not post["day"] else said["before" if post["day"] < 0 else "after"].format(count)
    return f"{told}, {day}" if day[:1].isdigit() else told


def reasons(why, said):
    """Everything that still stands before a post, in the words of the page."""
    lines = [said["fill"].format(one.removeprefix("blank ")) if one.startswith("blank ") else one for one in why["waits"]]
    lines += [said["fault"].format(one["place"], f"{one['kind']} {one.get('text', '')}".strip()) for one in why["faults"]]
    return lines + ([said["gate"]] if why["gate"] else [])


def article(post, day, said, link, wait):
    text = blanks.BLANK.sub(lambda found: f"<mark>{found[0]}</mark>", html.escape(post["words"], quote=False))
    seen = "".join(f'<img src="{link(name)}" alt="">' for name in post["pictures"])
    state = f"<b>{said['wait']}</b><ul>" + "".join(f"<li>{html.escape(one)}</li>" for one in wait) + "</ul>" if wait else f"<b>{said['ready']}</b>"
    met = f"<p>{html.escape(post['met']['who'])}, {said['met']} {html.escape(post['met']['on'])}: {html.escape(post['met']['words'])}</p>" if "met" in post else ""
    watch = f"<p><b>{said['watch']}</b><br>{html.escape(post['watch'])}</p>" if "watch" in post else ""
    return (f'<article id="{post["id"]}"><div class="when"><h2>{when(post, day, said)}</h2><p>{html.escape(post["channel"])}</p></div>'
            f'<section><p class="words" lang="{said["lang"]}">{text}</p><button type="button" data-done="{said["copied"]}">{said["copy"]}</button></section>'
            f'<aside><div>{seen}</div><div style="display:block">{state}{met}</div>{watch}<p><b>{said["by"]}</b><br>{html.escape(post["posted_by"])}</p></aside></article>')


def page(brand, out):
    data = rec.load(brand)
    rows, language = launch.table(brand, data), "vi" if data["identity"]["languages"][0] == "vi" else "en"
    said, known, days = {**WORDS[language], "lang": language}, {face["role"]: face["file"] for face in data["type"]}, launch.days(rows)

    def link(name):
        return html.escape(os.path.relpath(rec.inside(brand, name), out.parent))
    faces = [face["file"] for face in data["type"]]
    ink, paper, accent = tones(data)
    style = STYLE % {"bold": link(known.get("display", faces[0])), "text": link(known.get("text", faces[-1])), "ink": ink, "paper": paper, "accent": accent, "line": ink + "33"}
    posts = sorted(rows.get("posts", []), key=lambda post: post["day"])
    open_ = {name: reasons(why, said) for name, why in launch_check.held(brand)}
    late = sum(map(bool, open_.values()))
    name = html.escape(data["identity"]["name"])
    return (f'<!doctype html><html lang="{language}"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>{name}: {said["title"]}</title><style>{style}</style>'
            f'<main><h1>{said["title"]} {name}</h1><p>{said["sum"].format(len(posts), late)} {said["note"]}</p>' + "".join(article(post, days[post["id"]], said, link, open_[post["id"]]) for post in posts)
            + f"</main><script>{SCRIPT}</script></html>\n")


def main():
    ask = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ask.add_argument("brand", type=Path)
    ask.add_argument("out", type=Path)
    args = ask.parse_args()
    own_files.guard("calendar_page.py", args.out)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(page(args.brand.resolve(), args.out.resolve()), encoding="utf-8")
    own_files.written("calendar_page.py", args.out)
    print("wrote", args.out)


if __name__ == "__main__":
    try:
        main()
    except KeyError as error:
        raise SystemExit(f"cannot run: the record has no {error}; fill it in first") from None
    except (launch.LaunchError, gates.GateError, rec.RecordError, OSError) as error:
        raise SystemExit(f"cannot run: {error}") from None
