"""Write the website: one English page and one Vietnamese page, with what search engines and agents read.

  site/page.html        the page, with a slot for each piece
  site/words.json       every word on it, in both languages
  docs/workflow.json    the steps and the repositories that help
  README.md             the install commands, so both say the same

Run: python3 scripts/site_pages.py. With --check it writes nothing and exits with 1 when a page is old.
"""
import hashlib
import json
import re
import sys
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import workflow  # noqa: E402

DOCS, HOME, REPO = ROOT / "docs", "https://jangtrinh.github.io/design-os-brand/", "https://github.com/jangtrinh/design-os-brand"
DATE, FILMED = "2026-12-26", "2026-12-24"
VERSION = re.search(r'^version = "(.+)"$', (ROOT / "pyproject.toml").read_text(encoding="utf-8"), re.M)[1]
SIZES = {"levels": (800, 1000)}
PAST = (("wide", "shirt", ("lung-deo", "goods"), (1600, 1000)), ("tall", "story", ("lung-deo", "launch"), (900, 1600)), ("third", "mug", ("lung-deo", "goods"), (1600, 1000)),
        ("third", "shirt", ("cham-pha", "goods"), (1600, 1200)), ("third", "bag", ("cham-pha", "goods"), (1600, 1200)),
        ("half", "page", ("lung-deo", "page"), (1440, 1080)), ("half", "page", ("cham-pha", "page"), (1440, 1080)))
CORNER, TRIM, PRESS = (118, 8.4, 46, 28), "#e4007f", "#17231c"


def ticks(text):
    """`file` in a sentence keeps its name; a page without a code font shows it as it is."""
    return re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", escape(text, quote=False)).replace("`", "")


def lines(text):
    """Every word on its own, so it can rise. A short sentence stays on one line."""
    said = [" ".join(f"<span><b>{w}</b></span>" for w in s.split()) for s in re.split(r"(?<=\.) ", text)]
    return " ".join(f"<u>{s}</u>" for s in said) if len(said) > 1 else said[0]


def gap_drawing(mark, words):
    """The letters ư and n, and the bar between the two points that come closest."""
    (ax, ay), (bx, by) = (47.732, 24.481), (46.081, 24.342)
    drawn = "".join(f'<path transform="translate({round(g["x"] - mark["box"][0], 3)} {mark_y(mark, g)})" d="{g["d"]}" fill="#235142"/>' for g in mark["glyphs"][:4])
    return (f'<svg viewBox="28 21.2 40 15.6" preserveAspectRatio="xMidYMin slice" role="img" aria-label="{escape(words["checks"][0][0])}: '
            f'{escape(words["checks"][0][1])}">{drawn}<path d="M{ax} {ay}L{bx} {by}" stroke="#54a44c" stroke-width=".26"/></svg>')


def mark_y(mark, glyph):
    """The letters are drawn on their own line; on the finished mark they climb."""
    return round(-mark["box"][1] - glyph["rise"], 3)


# words of two or three syllables that must not part at the end of a line
TOGETHER = ("công cụ", "bàn giao", "thương hiệu", "tiếng Việt", "bao bì", "xưởng in", "nhà in", "hồ sơ", "giấy phép", "dấu huyền", "tờ in", "ý tưởng", "câu hỏi",
            "hư cấu", "có thể", "được không", "thôi à", "dự án", "kiểm được", "người đi làm", "trà xanh", "Lưng Đèo", "Chấm Phá", "que tre", "miệng ly", "Claude Code",
            "Gemini CLI", "Grok Build", "Quang Laam", "Open Dieline Language", "PolyForm Shield", "MCP server", "command line", "print files", "full screen")


def bound(html):
    """A number keeps its unit and a name keeps its parts, in what people read. What they copy stays plain."""
    def one(text):
        text = re.sub(r"(?<=\d) (?=(?:mm|g|%|giây|bước|dự án|chữ|bộ|seconds|steps|public)\b)", "\u00a0", text)
        for words in TOGETHER:
            text = re.sub(re.escape(words), lambda m: m[0].replace(" ", "\u00a0"), text, flags=re.I)
        return text
    out, held = [], None
    for part in re.split(r"(<[^>]+>)", html):
        if part.startswith("<"):
            tag = re.match(r"</?(\w+)", part)
            if held is None and tag and (tag[1] in ("script", "title", "code") or 'id="say-' in part or 'id="start"' in part) and not part.startswith("</"):
                held = tag[1]
            elif held and part.startswith(f"</{held}"):
                held = None
            out.append(part)
        else:
            out.append(part if held else one(part))
    return "".join(out)


def everything_together(folder, root):
    """All pieces of one brand in one picture, cut closer for a phone."""
    name = f"{root}assets/img/{folder}-all"
    return f'<picture class="all"><source media="(max-width: 760px)" srcset="{name}-tall.webp" width="1200" height="900"><img src="{name}.webp" alt="" width="2112" height="992" loading="lazy"></picture>'


def corner_drawing(root, words):
    """One corner of the print sheet before it is cut: the colour, the cut, and the distance between them."""
    x, y, w, h = CORNER
    panels = {p["name"]: p["ring"] for p in json.loads((DOCS / "assets/box.json").read_text(encoding="utf-8"))["panels"]}
    tuck, lid, flap = panels["lid-tuck"], panels["lid"], panels["top-right"]

    def ring(points):
        return "M" + "L".join(f"{a} {b}" for a, b in points) + "Z"
    top = min(p[1] for p in tuck)
    return (f'<svg viewBox="{x} {y} {w} {h}" role="img" aria-label="{escape(words["checks"][1][0])} {escape(words["checks"][1][1])}">'
            f'<image href="{root}assets/img/corner.webp" x="{x}" y="{y}" width="{w}" height="{h}"/>'
            f'<path d="{ring(tuck)}{ring(lid)}{ring(flap)}" fill="none" stroke="{TRIM}" stroke-width=".16"/>'
            f'<path d="M134 {top}V{round(top - 3.175, 3)}" stroke="{PRESS}" stroke-width=".3"/></svg>')


def steps(data, words, lang):
    out, phase = [], None
    for n, step in enumerate(data["steps"], 1):
        if step["phase"] != phase:
            phase = step["phase"]
            out.append(f'<h3 class="phase">{escape(data["phases"][phase][lang])}</h3>')
        yes = f'<em>{words["approve"]}</em>' if "gate" in step else ""
        out.append(f'<details id="step-{n}"{" open" if n == 1 else ""}><summary><b>{n}</b><span>{escape(step["title"][lang])}</span>{yes}</summary><div class="step"><div>'
                   f'<p class="say-this" id="say-{n}">{escape(step["say"][lang], quote=False)}</p>'
                   f'<button class="copy" type="button" data-copy="say-{n}">{words["copy"]}</button></div>'
                   f'<dl><div><dt>{words["you_get"]}</dt><dd>{ticks(step["makes"][lang])}</dd></div>'
                   f'<div><dt>{words["you_decide"]}</dt><dd>{ticks(step["you"][lang])}</dd></div></dl></div></details>')
    return "\n  ".join(out)


def piece(shape, link, picture, size, line, root):
    return (f'<a class="{shape}" href="{link}"><img src="{root}assets/img/{picture}.webp" width="{size[0]}" height="{size[1]}" alt="" loading="lazy">'
            f'<span>{escape(line)}</span></a>')


def past(words, root):
    """What comes after the pack. Each picture leads to the folder that holds its files."""
    made = "".join(piece(shape, f"{REPO}/tree/main/examples/{'/'.join(at)}", f"{at[0]}-{name}", size, words["past"][f"{at[0]}-{name}"], root) for shape, name, at, size in PAST)
    return f'<div class="shelf">{made}</div>'


def brand(kind, folder, words, root):
    said, files = words[kind], f"{REPO}/tree/main/examples/{folder}"
    names = list(said["pictures"])
    shelf = []
    for n, name in enumerate(names):
        w, h = SIZES.get(name, (1500, 1000) if kind == "tea" else (1333, 1000))
        shape = ("wide", "tall", "third", "third", "third")[n] if kind == "tea" else "half"
        shelf.append(piece(shape, files, f"{folder}-{name}", (w, h), said["pictures"][name], root))
    ends = f'<a class="plain" href="{files}">{words["see_files"]}</a>'
    if kind == "salt":
        ends += f'<a class="plain" href="{REPO}/releases/tag/v{VERSION}">{words["download"]}</a>'
    clip, tall = f"{root}assets/film/{kind}-open", kind == "salt"
    small = f'<source media="(max-width: 760px)" srcset="{root}assets/img/{kind}-open-tall.webp" width="880" height="1100">' if tall else ""
    upright = f' data-tall="{clip}-tall.mp4"' if tall else ""
    return (f'<article class="brand {kind}"><div class="clip"><div class="wrap"><h3>{said["name"]}</h3><p>{said["line"]}</p></div>'
            f'<div class="screen"><picture>{small}<img src="{root}assets/img/{kind}-open.webp" alt="" width="1600" height="1000"></picture>'
            f'<video muted playsinline preload="none" aria-label="{escape(said["line"])}" data-src="{clip}.mp4"{upright}></video></div>'
            f'<p class="again wrap"><button type="button" hidden>{words["again"]}</button></p></div>'
            f'<div class="shelf">{"".join(shelf)}</div><div class="after wrap">{ends}</div></article>')


def film(words, lang, root):
    names = {k: escape(words[k]) for k in ("play", "pause", "resume", "mute", "unmute", "captions", "full", "seek")}
    whole = f'{words["film_length"] // 60}:{words["film_length"] % 60:02d}'
    return f'''
<section class="film wrap" aria-labelledby="film-title">
  <h2 id="film-title">{words["film_title"]}</h2>
  <div class="player" id="film">
    <video controls playsinline preload="none" poster="{root}assets/img/film-{lang}.webp" width="1280" height="720" aria-label="{escape(words["film_title"])}">
      <source src="{root}assets/film/film-{lang}.mp4" type="video/mp4">
      <track kind="captions" srclang="{lang}" label="{names["captions"]}" src="{root}assets/film/film-{lang}.vtt">
    </video>
    <button class="start" type="button"><span>{names["play"]}</span></button>
    <p class="cue" hidden></p>
    <div class="bar"><button type="button" data-do="play" data-on="{names["pause"]}" data-off="{names["resume"]}">{names["resume"]}</button>
      <div class="slide" role="slider" tabindex="0" aria-label="{names["seek"]}" aria-valuemin="0" aria-valuemax="{words["film_length"]}" aria-valuenow="0"><i></i></div>
      <output>0:00 / {whole}</output>
      <button type="button" data-do="mute" data-on="{names["unmute"]}" data-off="{names["mute"]}">{names["mute"]}</button>
      <button type="button" data-do="captions" aria-pressed="false">{names["captions"]}</button>
      <button type="button" data-do="full">{names["full"]}</button></div>
  </div>
  <p class="note">{words["film_note"]}</p>
</section>
'''


def installs():
    """The install commands, read from the README: the tool, then the skill for Claude Code from inside the checkout."""
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    skill = re.findall(r"`([^`]+)`", re.search(r"^\| Claude Code \|.+$", readme, re.M)[0])
    return re.findall(r"```bash\n(.+?)\n```", readme.split("## Install", 1)[1], re.S)[:2] + [" && ".join(["cd design-os-brand", *skill])]


def commands(words):
    said = [f'<div class="code"><code id="run-{n}">{escape(c, quote=False)}</code><button class="copy" type="button" data-copy="run-{n}">{words["copy"]}</button></div>'
            for n, c in enumerate(installs(), 1)]
    return "".join(said[:2]) + f'<h3>{words["skill_title"]}</h3>' + said[2]


def repos(data, lang, state):
    return "".join(f'<li><a href="{HOME.replace("design-os-brand", r["name"])}"><b>{r["name"]}</b><span>{escape(r["does"][lang])}</span></a></li>'
                   for r in data["repos"] if r["state"] == state and r["id"] != "brand")


def plain(text):
    return re.sub(r"<[^>]+>", "", text)


def described(words, lang, url, with_film):
    graph = [{"@type": "SoftwareSourceCode", "name": "design-os-brand", "description": words["description"], "codeRepository": REPO, "url": url,
              "programmingLanguage": "Python", "runtimePlatform": "Python 3.10", "version": VERSION, "inLanguage": lang,
              "license": f"{REPO}/blob/main/LICENSE", "author": {"@type": "Person", "name": "Jang Trinh", "url": "https://www.jang.work/"}},
             {"@type": "FAQPage", "inLanguage": lang, "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in words["faq"]]}]
    if with_film:
        graph.append({"@type": "VideoObject", "name": f'design-os-brand: {words["film_title"]}', "description": words["description"], "inLanguage": lang,
                      "duration": f'PT{words["film_length"] // 60}M{words["film_length"] % 60}S', "uploadDate": FILMED,
                      "thumbnailUrl": f"{HOME}assets/img/film-{lang}.webp", "contentUrl": f"{HOME}assets/film/film-{lang}.mp4"})
    return json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")


def page(lang, everything, data, mark, stamp):
    words, other = everything[lang], "vi" if lang == "en" else "en"
    root, url = ("", HOME) if lang == "en" else ("../", HOME + "vi/")
    slots = {k: v for k, v in words.items() if isinstance(v, str)}
    slots |= {
        "lang": lang, "url": url, "home": HOME, "root": root, "stamp": stamp, "other_lang": other, "other_page": "vi/" if lang == "en" else "../",
        "h1": " ".join(f"<span><b>{line}</b></span>" for line in words["h1"]),
        "watch_link": f'<a class="plain" href="#film">{words["watch"]}</a>' if everything["film"] else "",
        "beats": "".join(f"<li>{lines(b)}</li>" for b in words["beats"]),
        "gap_drawing": gap_drawing(mark, words), "corner_drawing": corner_drawing(root, words),
        "signs": "".join(f"<span>{escape(c)}</span>" for c in mark["letters"]), "steps": steps(data, words, lang),
        "tea_brand": brand("tea", "lung-deo", words, root), "salt_brand": brand("salt", "cham-pha", words, root),
        "past_shelf": past(words, root), "film_section": film(words, lang, root) if everything["film"] else "", "commands": commands(words), "start": data["start"][lang],
        "facts": "".join(f"<div><dt>{a}</dt><dd>{b}</dd></div>" for a, b in words["facts"]),
        "limits": "".join(f"<li>{x}</li>" for x in words["limits"]), "other_text": "".join(f"<p>{x}</p>" for x in words["other_text"]),
        "faq": "".join(f"<details{'' if n else ' open'}><summary>{q}</summary><p>{a}</p></details>" for n, (q, a) in enumerate(words["faq"])),
        "used": repos(data, lang, "used"),
        "next": ", ".join(f'<a href="{HOME.replace("design-os-brand", r["name"])}">{r["name"]}</a>' for r in data["repos"] if r["state"] == "next") + ".",
        "tea_all": everything_together("lung-deo", root), "salt_all": everything_together("cham-pha", root),
        "read": "".join(f'<li><a href="{b}"><b>{a}</b></a></li>' for a, b in words["read"]),
        "data": described(words, lang, url, everything["film"])}
    for name, at in (("gap", 0), ("cut", 1), ("signs", 2)):
        slots |= {f"{name}_{k}": v for k, v in zip(("num", "what", "why"), words["checks"][at])}
    text = (ROOT / "site/page.html").read_text(encoding="utf-8")
    return bound(re.sub(r"\{\{(\w+)\}\}", lambda m: slots[m[1]], text))


def made():
    everything, data = json.loads((ROOT / "site/words.json").read_text(encoding="utf-8").replace("{version}", VERSION)), workflow.load()
    mark = json.loads((DOCS / "assets/mark.json").read_text(encoding="utf-8"))
    parts = sorted(p for p in (DOCS / "assets").rglob("*") if p.is_file() and p.suffix in {".css", ".js", ".json"})
    stamp = hashlib.sha256(b"".join(p.read_bytes() for p in parts)).hexdigest()[:8]
    places = "".join(f"  <url><loc>{HOME}{p}</loc><lastmod>{DATE}</lastmod><changefreq>monthly</changefreq><priority>{r}</priority></url>\n" for p, r in (("", "1.0"), ("vi/", "0.9")))
    index = re.sub(r"\]\((?!https?:)([^)]+)\)", rf"]({REPO}/blob/main/\1)", (ROOT / "llms.txt").read_text(encoding="utf-8"))
    return {DOCS / "index.html": page("en", everything, data, mark, stamp), DOCS / "vi/index.html": page("vi", everything, data, mark, stamp),
            DOCS / "sitemap.xml": f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{places}</urlset>\n',
            DOCS / "robots.txt": f"User-agent: *\nAllow: /\n\nSitemap: {HOME}sitemap.xml\n", DOCS / "llms.txt": index}


def main(args):
    old = []
    for path, text in made().items():
        if not path.exists() or path.read_text(encoding="utf-8") != text:
            old.append(str(path.relative_to(ROOT)))
            if "--check" not in args:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(text, encoding="utf-8")
    print(("old: " if "--check" in args else "written: ") + ", ".join(old) if old else "ok")
    return 1 if old and "--check" in args else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
