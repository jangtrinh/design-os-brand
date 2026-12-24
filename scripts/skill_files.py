#!/usr/bin/env python3
"""Make every generated file of the skill, or say which ones are old.

  contract.md      from the running source
  references/      from the guides in the knowledge pack, without the evidence lists, with the id of each claim
  examples/        one spec for each brand folder under examples/ that has a brand.json
  ATTRIBUTION.md   the page at the root, with every source of the pack and every font of the examples
  marked blocks    the lists of examples and references in SKILL.md, and the examples in README.md

Usage: python3 scripts/skill_files.py [--check]
Exit code 0: written, or all current. 1: --check found old files. 2: cannot run.
"""
import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts"), str(ROOT / "studio")]

import board  # noqa: E402
import flats  # noqa: E402
import gallery  # noqa: E402
import workflow  # noqa: E402
from design_os_brand import assemble, compose, contract, record as rec  # noqa: E402

SKILL = ROOT / "skills/es-brand-identity"
CLAIM = re.compile(r"\n?<!-- ease:claim id=([\w-]+) -->")
MADE = ("references", "examples")


def _front(text, key):
    found = re.search(rf'^{key}:(?:\n  - )? ?"(.*)"$', text, re.M)
    if not found:
        raise ValueError(f"a guide has no {key}")
    return found[1]


def guides():
    """File name, title, when to read it, and the shortened text of each guide."""
    for path in sorted(ROOT.glob("knowledge/*/*.md")):
        text = path.read_text(encoding="utf-8")
        if _front(text, "object_type") != "guide":
            continue
        body = CLAIM.sub(lambda m: f" [{m[1]}]", text.split("---\n", 2)[2]).strip()
        title, rest = body.split("\n", 1)
        pack = path.parent.relative_to(ROOT).as_posix()
        yield path.name, _front(text, "title"), _front(text, "when"), (
            f"<!-- Made by scripts/skill_files.py from {pack}/{path.name}. Do not edit. -->\n{title}\n\n"
            f"An id in square brackets is a claim in `{pack}/claims/`, with its quote, address and hash.\n{rest.rstrip()}\n")


def brands():
    """Every example brand in the checkout. The folders decide, not a list here."""
    return [path.parent for path in sorted(ROOT.glob("examples/*/brand.json"))]


def _lines(value, deep=0):
    """JSON with one line for each part, and one for each entry of a list of parts."""
    pad = " " * (deep + 1)
    if isinstance(value, dict) and (deep < 2 or len(json.dumps(value)) > 300):
        inside = [f"{pad}{json.dumps(k, ensure_ascii=False)}: {_lines(v, deep + 1)}" for k, v in value.items()]
        return "{\n" + ",\n".join(inside) + f"\n{' ' * deep}}}"
    if isinstance(value, list) and value and isinstance(value[0], dict):
        return "[\n" + ",\n".join(pad + json.dumps(v, ensure_ascii=False) for v in value) + f"\n{' ' * deep}]"
    return json.dumps(value, ensure_ascii=False)


def _about(folder, data):
    rows = []
    for one in (s for s in data["surfaces"] if s["material"] != "screen"):
        size = " x ".join(f"{one['dieline']['size_mm'][k]:g}" for k in ("width", "depth", "height") if k in one["dieline"]["size_mm"])
        art = rec.inside(folder, one["artwork"]).read_text(encoding="utf-8")
        spots = sum("spot" in c and compose.hex_of(c["srgb"]) in art for c in data["colours"])
        inks = f", {spots} spot ink{'s' if spots > 1 else ''}" if spots else ""
        rows.append(f"{one['dieline']['style']}, {size} mm, {one['process']} on {one['material']}{inks}")
    return "; ".join(rows)


def _posts(folder, name):
    posts = sorted(folder.glob("screen/post-*.png"))
    if not posts:
        return []
    return ["<p>", *(f'<img src="{post.relative_to(ROOT).as_posix()}" width="32%" alt="{name}, post {n} of {len(posts)}">' for n, post in enumerate(posts, 1)), "</p>", ""]


def _shown(folder, data, place):
    """One brand on the front page: its page and studio pictures, or its first proof sheet while it has none. The links are folded away."""
    crowd = lambda shot: len(json.loads(shot.with_suffix(".json").read_text(encoding="utf-8"))["items"])
    name, pictures = data["identity"]["name"], sorted(gallery.current(folder), key=crowd, reverse=True)
    sheets = [s for s in data["surfaces"] if (folder / f"proof/{s['id']}.svg").is_file()]
    press = list(dict.fromkeys(f"{s['process']} on {s['material']}" for s in data["surfaces"] if s["material"] != "screen"))
    links = ", ".join(f"[{flats.short(data, s)}]({place}/proof/{s['id']}.svg)" for s in sheets)
    rows = [f"### {name}", ""]
    more = ["<details>", f"<summary>{name}: the record, {len(sheets)} proof sheets and the posts</summary>", "", f"Printed by {'; '.join(press)}. [Record]({place}/brand.json). Proof sheets: {links}.", "", *_posts(folder, name), "</details>", ""]
    plan = board.plan_of(folder) if (folder / "board/board.json").is_file() else {}
    called = {one["scene"]: one["name"] for one in plan.get("objects", [])}
    said = lambda shot: called.get(shot.relative_to(folder).with_suffix(".json").as_posix(), "from its print file")
    page = board.current(folder) if plan else None
    if page:
        rows += [f'<img src="{page.relative_to(ROOT).as_posix()}" width="100%" alt="{name} on one page: the range, the mark, inks, letters, pattern and rules">', ""]
    if pictures:
        sizes = ['width="100%"' if n == 0 and crowd(shot) > 3 and not page else 'height="190"' for n, shot in enumerate(pictures)]
        return rows + ["<p>", *(f'<img src="{shot.relative_to(ROOT).as_posix()}" {size} alt="{name}, picture from the studio: {said(shot)}">'
                                for shot, size in zip(pictures, sizes)), "</p>", "", *more]
    return rows + [f"![{name}: flat artwork on its dieline, the folded pack and the measured numbers]({place}/proof/{s['id']}.svg)\n" for s in sheets[:1]] + more


def _fonts():
    for folder in brands():
        for face in rec.load(folder)["type"]:
            yield f"- {face['family']}, {face['licence']}, in `{folder.relative_to(ROOT).as_posix()}/fonts/`"
        for page in sorted(folder.glob("fonts/*OFL.txt")):
            yield f"  - {page.name}: {page.read_text(encoding='utf-8').splitlines()[0].rstrip(',')}"


def _sources():
    """Every page the pack quotes, by publisher."""
    found = {}
    for path in sorted(ROOT.glob("knowledge/*/sources/*.md")):
        text = path.read_text(encoding="utf-8")
        found.setdefault(_front(text, "publisher"), []).append(_front(text, "url"))
    return [f"- {who}: {', '.join(f'<{url}>' for url in urls)}" for who, urls in sorted(found.items(), key=lambda row: row[0].lower())]


def _block(text, name, lines):
    start, end = f"<!-- {name}:start -->", f"<!-- {name}:end -->"
    if text.count(start) != 1 or text.count(end) != 1:
        raise ValueError(f"the page needs one {start} and one {end}")
    return text[:text.index(start) + len(start)] + "\n" + "\n".join(lines) + "\n" + text[text.index(end):]


def expected():
    """Path and text of every generated file."""
    made, refs, specs, shown = {SKILL / "contract.md": contract.text()}, [], [], []
    for name, title, when, text in guides():
        made[SKILL / "references" / name] = text
        refs.append(f"- [{title}](references/{name}): {when}")
    for folder in brands():
        data, place = rec.load(folder), folder.relative_to(ROOT).as_posix()
        made[SKILL / "examples" / f"{folder.name}.json"] = _lines(assemble.spec_of(folder, place)) + "\n"
        specs.append(f"- [{data['identity']['name']}](examples/{folder.name}.json): {_about(folder, data)}")
        shown.append((-len(list(gallery.current(folder))), _shown(folder, data, place)))
    page, front, thanks = SKILL / "SKILL.md", ROOT / "README.md", ROOT / "ATTRIBUTION.md"
    text = _block(page.read_text(encoding="utf-8"), "examples", specs)
    made[page] = _block(text, "references", refs)
    made[front] = _block(front.read_text(encoding="utf-8"), "examples", [row for _, rows in sorted(shown) for row in rows])
    text = _block(thanks.read_text(encoding="utf-8"), "fonts", list(dict.fromkeys(_fonts())))
    made[thanks] = made[SKILL / thanks.name] = _block(text, "sources", _sources())
    return {**made, **workflow.made(SKILL)}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--check", action="store_true", help="write nothing; exit 1 when a file is old")
    args = parser.parse_args(argv)
    try:
        made = expected()
    except (OSError, ValueError, KeyError, rec.RecordError) as error:
        print(f"cannot run: {type(error).__name__} {error}", file=sys.stderr)
        return 2
    here = [path for name in MADE for path in sorted((SKILL / name).glob("*")) if path.is_file()]
    extra = [path for path in here if path not in made]
    old = [path for path, text in made.items() if not path.is_file() or path.read_text(encoding="utf-8") != text]
    if args.check:
        for path in old + extra:
            print(f"{'old' if path in made else 'no longer made'}: {path.relative_to(ROOT)}; run `python3 scripts/skill_files.py`")
        return 1 if old or extra else 0
    for path in old:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(made[path], encoding="utf-8")
        print(f"wrote {path.relative_to(ROOT)}")
    for path in extra:
        path.unlink()
        print(f"removed {path.relative_to(ROOT)}, its source is gone")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
