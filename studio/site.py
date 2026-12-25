#!/usr/bin/env python3
"""One page for a brand, made from one table. One file beside the table, the brand's own files by relative path; no network and no build step.

    python studio/site.py BRAND [page/page.json] [--check]

The page is read from top to bottom as one story. `--check` writes nothing and exits with 1 when the page is old.

    top        `says` one sentence, `button` {"words", "to": the id of a chapter}, `show` one thing
    chapters   each has `id`, `says` a short heading, `words` none to two short paragraphs, `layout`, `show` and, after the first, `then`: "but" or "so".
               `lead` {"still": DRAWING, "moves": [DRAWING ...], "shows"} stands before the chapter and carries the reader to it
    end        `says` one sentence, `lead` if wanted. It has the same button
    style      the brand's own css, added after the css of the tool

A shown thing names one of `picture`, `drawing`, `film` (with `poster` and `play`, the two words of its button), `goods` or `surface` (an id of the record,
with `file` for a picture of it) or `"mark": true`. Each needs `alt`. It may have `note`, a short line under it, `shows`, more parts of the kit that are in it,
and `enter`: true, so that it comes in the way the record says. Paths are from the brand folder. A `drawing` that the record lists as a pattern fills its room
with tiles; `tile` is the width of one as a share of the room, 0.25 without it.

layout: full (one thing from edge to edge), beside (words next to it), pair (two that differ in size), join (side by side with no gap, one drawing across them),
row (a strip that scrolls by itself), steps (each one higher than the last), drop (lying where they fell).
"""
import argparse
import html
import json
import os
import sys
from pathlib import Path
from urllib.parse import quote

from page import hex_of, rec

from design_os_brand import kit, own_files

from site_table import SiteError, Table, read

MADE = "<!-- made by studio/site.py from the table beside this file; change the table, not this file -->"
CSS = Path(__file__).with_name("site.css")
SCRIPT = """(function(){var d=document,still=matchMedia('(prefers-reduced-motion: reduce)').matches;
var moving=d.querySelectorAll('.enter');
if(!still&&'IntersectionObserver'in window){d.documentElement.classList.add('js');var see=new IntersectionObserver(function(all){all.forEach(function(one){if(one.isIntersecting){one.target.querySelectorAll('.enter').forEach(function(e){e.classList.add('in')});if(one.target.classList.contains('enter'))one.target.classList.add('in');see.unobserve(one.target)}})},{rootMargin:'0px 0px -12% 0px'});
moving.forEach(function(e){see.observe(e.closest('.lead')||e.closest('figure')||e)})}
d.querySelectorAll('video[data-play]').forEach(function(v){var b=d.createElement('button'),w=JSON.parse(v.dataset.play);b.type='button';b.className='go play';b.textContent=w[0];v.controls=false;v.after(b);
b.onclick=function(){v.paused?v.play():v.pause()};v.onplay=function(){b.textContent=w[1]};v.onpause=function(){b.textContent=w[0]}})})();"""


def esc(words):
    return html.escape(str(words), quote=True)


class Html:
    def __init__(self, brand, data, table, folder):
        self.brand, self.record, self.table, self.folder = Path(brand).resolve(), data, table, folder
        roles = [face["role"] for face in data.get("type", [])]
        if not roles:
            raise SiteError("the record has no `type`; give the brand its fonts first")
        self.faces = {"display": roles.index("display") if "display" in roles else 0}
        self.faces["text"] = next((roles.index(r) for r in ("text", "label") if r in roles), len(roles) - 1)
        self.faces["label"] = roles.index("label") if "label" in roles else self.faces["text"]

    def path(self, name):
        """The address of a file from the page. A `#` or a `%` in a name would end it or change it, so it is written as an address writes it."""
        return esc(quote(Path(os.path.relpath(rec.inside(self.brand, name), self.folder)).as_posix()))

    def face(self, use):
        return f"type/{self.record['type'][self.faces[use]]['role']}"

    def parts(self, *names):
        held = " ".join(dict.fromkeys(name for name in names if name))
        return f' data-part="{esc(held)}"' if held else ""

    def img(self, name, size, alt, first=False, extra=""):
        lazy = ' fetchpriority="high"' if first else ' loading="lazy"'
        return f'<img src="{self.path(name)}" width="{size[0]}" height="{size[1]}" alt="{esc(alt)}" decoding="async"{lazy}{extra}>'

    def thing(self, one, first=False):
        kind, classes = one["kind"], ["shot", f"is-{one['kind']}"]
        enter = ' class="enter"' if one["enter"] else ""
        if kind == "film":
            seen = (f'<video{enter} src="{self.path(one["src"])}" poster="{self.path(one["poster"])}" width="{one["size"][0]}" height="{one["size"][1]}" muted playsinline controls preload="none" '
                    f'aria-label="{esc(one["alt"])}" data-play="{esc(json.dumps(one["play"], ensure_ascii=False))}"></video>')
        elif "tile" in one:
            seen = (f'<div class="tiles{" enter" if one["enter"] else ""}" role="img" aria-label="{esc(one["alt"])}" '
                    f'style="background-image:url({self.path(one["src"])});background-size:max({one["tile"]:.1%},6rem) auto"></div>')
        else:
            seen = self.img(one["src"], one["size"], one["alt"], first, enter)
            if one.get("ground"):
                seen = f'<span class="on" style="background:var(--c-{esc(one["ground"])})">{seen}</span>'
        under = "".join(f"<span>{esc(words)}</span>" for words in (one.get("note"), one.get("label")) if words)
        caption = f'<figcaption{self.parts(self.face("label"))}>{under}</figcaption>' if under else ""
        moving = "motion" if one["enter"] and "motion" in self.record else None
        return f'<figure class="{" ".join(classes)}"{self.parts(*one["shows"], moving)}>{seen}{caption}</figure>'

    def lead(self, lead):
        if not lead:
            return ""
        layers = [self.img(lead["still"], lead["size"], "", extra=' class="still"')] if lead["still"] else []
        layers += [self.img(name, lead["size"], "", extra=f' class="moves enter" style="--n:{n}"') for n, name in enumerate(lead["moves"])]
        moving = "motion" if lead["moves"] and "motion" in self.record else None
        return f'<div class="lead" aria-hidden="true"{self.parts(moving, *lead["shows"])} style="aspect-ratio:{lead["size"][0]}/{lead["size"][1]}">{"".join(layers)}</div>\n'

    def button(self):
        return f'<a class="go" href="#{esc(self.table["to"])}">{esc(self.table["button"])}</a>'

    def chapter(self, one):
        words = "".join(f'<p{self.parts(self.face("text"))}>{esc(w)}</p>' for w in one["words"])
        strip = f' tabindex="0" role="region" aria-label="{esc(one["says"])}"' if one["layout"] in ("row", "join") else ""
        shown = "".join(self.thing(item) for item in one["show"])
        return (f'{self.lead(one["lead"])}<section class="chapter is-{one["layout"]}" id="{one["id"]}">\n<div class="words"><h2{self.parts(self.face("display"))}>{esc(one["says"])}</h2>{words}</div>\n'
                f'<div class="shown"{strip}>{shown}</div>\n</section>\n')

    def style(self):
        record, out = self.record, []
        for number, face in enumerate(record["type"]):
            self.path(face["file"])
            if not rec.inside(self.brand, face["file"]).is_file():
                raise SiteError(f"type/{face['role']}: {face['file']} is not in the brand folder")
            out.append(f'@font-face{{font-family:"f{number}";src:url("{self.path(face["file"])}");font-display:swap}}')
        colours = {one["role"]: hex_of(one["srgb"]) for one in record["colours"]}
        pair = next((p for p in record.get("pairs", []) if p["use"] == "text" and p["back"] == "paper"), None) or next((p for p in record.get("pairs", []) if p["use"] == "text"), None)
        if not pair:
            raise SiteError("the record has no pair of colours for text; add one to `pairs`")
        rows = [f"--c-{role}:{value}" for role, value in colours.items()] + [f"--ground:{colours[pair['back']]}", f"--ink:{colours[pair['front']]}"]
        rows += [f'--{use}:"f{number}",system-ui,sans-serif' for use, number in self.faces.items()]
        self.ground = [f"colours/{pair['back']}", f"colours/{pair['front']}"]
        out.append(f':root{{{";".join(rows)}}}')
        out.append(CSS.read_text(encoding="utf-8"))
        out.append(self.motion())
        return "\n".join(out + [self.table["style"]])

    def motion(self):
        """Everything that moves, in the times, the ease and the direction of the record. A brand without `motion` stands still."""
        said = self.record.get("motion")
        if not said:
            return ""
        try:
            quick, slow, ease = said["times"]["small_ms"], said["times"]["large_ms"], [float(v) for v in said["ease"]]
            x, y = said.get("enter", {}).get("from", [0, 0])
            turn = said.get("enter", {}).get("turn", 0)
            move = f"translate:calc({float(x):g}*var(--travel)) calc({float(y):g}*var(--travel));rotate:{float(turn):g}deg"
        except (KeyError, TypeError, ValueError):
            raise SiteError("record motion: give `times` small_ms and large_ms, `ease` four numbers and `enter.from` two") from None
        if len(ease) != 4 or not (0 <= ease[1] <= 1 and 0 <= ease[3] <= 1):
            raise SiteError("record motion.ease would bounce; keep the second and fourth number between 0 and 1")
        return (f":root{{--quick:{quick:g}ms;--slow:{slow:g}ms;--ease:cubic-bezier({','.join(f'{v:g}' for v in ease)});--travel:14vmin}}\n"
                "@media (prefers-reduced-motion:no-preference){html{scroll-behavior:smooth}\n"
                f".js .enter{{{move}}}\n"
                ".js .enter.in{translate:0 0;rotate:0deg;transition:translate var(--slow) var(--ease) calc(var(--n,0)*var(--quick)),rotate var(--slow) var(--ease) calc(var(--n,0)*var(--quick))}}")

    def icon(self):
        name = self.record.get("mark", {}).get("master")
        return f'<link rel="icon" href="{self.path(name)}">\n' if name else ""

    def page(self):
        identity, told = self.record["identity"], self.table
        style = self.style()
        promise = self.record.get("foundation", {}).get("promise") or identity.get("offer", "")
        body = self.parts("voice" if "voice" in self.record else None, *self.ground)
        chapters = "".join(self.chapter(one) for one in told["chapters"])
        end = told["end"]
        return (f'<!doctype html>\n{MADE}\n<html lang="{esc(identity["languages"][0])}">\n<head>\n<meta charset="utf-8">\n'
                f'<meta name="viewport" content="width=device-width,initial-scale=1">\n<title>{esc(identity["name"])}: {esc(identity.get("offer", ""))}</title>\n'
                f'<meta name="description" content="{esc(promise)}">\n{self.icon()}<style>\n{style}\n</style>\n</head>\n<body>\n<main{body}>\n'
                f'<section class="top"><h1{self.parts(self.face("display"))}>{esc(told["says"])}</h1>{self.button()}{self.thing(told["show"], first=True)}</section>\n'
                f'{chapters}{self.lead(end["lead"])}<section class="end"><p{self.parts(self.face("display"))}>{esc(end["says"])}</p>{self.button()}</section>\n'
                f"</main>\n<script>{SCRIPT}</script>\n</body>\n</html>\n")


def build(brand, table="page/page.json"):
    """(where the page goes, its text, the chain of chapters as lines)."""
    brand = Path(brand).resolve()
    data = rec.load(brand)
    wrong = rec.problems(data)
    if wrong:
        raise SiteError(f"{rec.FILE} has a problem at {wrong[0]}; correct it first")
    path = rec.inside(brand, table)
    checked = Table(brand, data, read(path)).checked()
    text = Html(brand, data, checked, path.parent).page()
    chain = [f"{n}. {one['then'] + ': ' if one['then'] else ''}{one['says']}" for n, one in enumerate(checked["chapters"], 1)]
    return path.parent / "index.html", text, chain


def main(argv=None):
    ask = argparse.ArgumentParser(prog="site.py", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ask.add_argument("brand")
    ask.add_argument("table", nargs="?", default="page/page.json")
    ask.add_argument("--check", action="store_true", help="write nothing; exit 1 when the page is old")
    args = ask.parse_args(argv)
    try:
        out, text, chain = build(args.brand, args.table)
        old = out.read_text(encoding="utf-8") if out.is_file() else None
        if args.check:
            print("current" if old == text else f"{out.name} is old; run studio/site.py without --check")
            return 0 if old == text else 1
        if old is not None and MADE not in old:
            raise SiteError(f"{out.name} beside the table was not made by this tool; move it away first")
        if own_files.changed(args.brand, out):
            raise SiteError(f"{out.name} was changed after this tool made it, so it is kept; write the change into the table or the css, and move the page away")
        out.write_text(text, encoding="utf-8")
        own_files.remember(args.brand, out)
    except (SiteError, rec.RecordError, kit.KitError) as error:
        print(error, file=sys.stderr)
        return 1
    except Exception as error:                                    # one sentence, never a traceback
        print(f"the page was not made, because the record or the table has something this tool cannot read ({type(error).__name__}: {str(error)[:160]}); correct it", file=sys.stderr)
        return 1
    print("\n".join(chain))
    print(out.name, "written")
    for face in rec.load(args.brand)["type"]:
        if face.get("outlined_only"):
            print(f"not verified: {face['family']} is typed on this page and the record says `outlined_only`; look at its accents on a Windows computer")
    return 0


if __name__ == "__main__":
    sys.exit(main())
