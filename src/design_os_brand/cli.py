"""The command line. Exit code 0: fine. 1: something must be fixed. 2: the command cannot run."""
import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

from design_os_brand import (blanks, checks, compose, dieline, early, fold, gates, kit, launch, limits, mark, motion, pictures, poses, printfile, profiles, proof, rebuild,
                             record as rec, svg, tokens, typeface, validation)

ERRORS = (rec.RecordError, gates.GateError, compose.LayoutError, dieline.DielineError, limits.LimitError, mark.MarkError,
          fold.FoldError, kit.KitError, launch.LaunchError, motion.MotionError, pictures.LookError, poses.PoseError, printfile.PrintError, svg.SvgError, tokens.TokenError, typeface.FontError,
          OSError, UnicodeDecodeError, subprocess.SubprocessError)


def why(error):
    """What stopped a command, in one line that a person can act on."""
    if isinstance(error, OSError) and error.filename:
        return f"{error.filename}: {error.strerror}"
    if isinstance(error, UnicodeDecodeError):
        return "a text file of the brand is not saved as UTF-8; save it again as UTF-8"
    if isinstance(error, (subprocess.CalledProcessError, subprocess.TimeoutExpired)):
        return f"{Path(error.cmd[0]).name} did not finish its work; run it again, or look whether the file that it reads is whole"
    return str(error)


def _line(finding):
    skip = ("kind", "advice", "limits")
    facts = ", ".join(f"{k} {'/'.join(map(str, v)) if isinstance(v, list) else v}" for k, v in finding.items() if k not in skip)
    return f"  {finding['kind']}: {facts}\n    {finding.get('advice', '')}".rstrip()


def _told(name, result):
    """One check in words: pass or fix, what it could not judge, and every finding."""
    why = "; ".join(f"{r['surface']}, {r['why']}" for r in result.get("surfaces", []) if r.get("why"))
    return [f"{name}: {'pass' if result['ok'] else 'fix'}", *([f"  not verified: {why}"] if why else []), *map(_line, checks.findings(result)), *(f"  {line}" for line in result.get("told", []))]


def _check(args):
    data = checks.load(args.brand)
    names = [args.command] if args.command in checks.RUN else checks.ready(data)
    results = {name: checks.run_check(args.brand, name) for name in names}
    lines = [line for name, result in results.items() for line in _told(name, result)]
    skipped = [n for n in checks.RUN if n not in names] if args.command == "check" else []
    lines += [f"{name}: not run, the record has nothing for it yet" for name in skipped]
    return results, "\n".join(lines), 0 if results and all(r["ok"] for r in results.values()) else 1


def _status(args):
    rows = gates.status(args.brand)
    lines = [f"{row['gate']:<11} {row['state']:<9} {row['why']}".rstrip() for row in rows]
    waiting = next((row["gate"] for row in rows if row["state"] != "approved"), None)
    empty = gates.empty(checks.load(args.brand), waiting) if waiting else []
    unsaid = blanks.in_record(gates.view(checks.load(args.brand), gates.SECTIONS[waiting], waiting)) if waiting else []
    if empty:
        lines += ["", f"next: write this into {rec.FILE} first", *(f"  {line}" for line in empty)]
    elif unsaid:
        lines += ["", f"next: ask the owner, and write the answer into {rec.FILE} in place of {', '.join(unsaid)}"]
    elif waiting:
        first = " ".join(f"`design-os-brand {name}`" for name in gates.checks_of(rec.load(args.brand), waiting))
        lines += ["", f"next: {'run ' + first + ', then ' if first else ''}show the owner the {waiting} work and record their own words with",
                  f'  design-os-brand approve {waiting} --who NAME --words "..."']
    left = validation.open_lines(args.brand)
    return rows, "\n".join(lines + (["", "still open:", *(f"  {line}" for line in left)] if left else [])), 0


def _surfaces(args, part):
    data = checks.load(args.brand)
    rows = [s for s in data.get("surfaces", []) if part in s and args.surface in (None, s["id"])]
    if not rows:
        raise rec.RecordError(f"no surface{' ' + args.surface if args.surface else ''} has `{part}` in {rec.FILE}")
    return rows


def _init(args):
    target = Path(args.brand) / rec.FILE
    if target.exists():
        raise rec.RecordError(f"{target} already exists")
    data = rec.new_record(args.name, args.language, args.category, args.offer, args.owner)
    found = rec.problems(data)
    if found:
        raise rec.RecordError("; ".join(found))
    target.parent.mkdir(parents=True, exist_ok=True)
    rec.save(args.brand, data)
    return data, f"wrote {target}\nnext: fill in `foundation` with the owner, then `design-os-brand status`", 0


def _box(args):
    made = rebuild.boxes(args.brand, _surfaces(args, "dieline"))
    lines = []
    for path, ident, panels in made:
        lines += [f"wrote {path}" if path else f"{ident}: drawn by hand, nothing written", "  panel, width x height in mm"]
        lines += [f"  {name:<18} {wide:g} x {high:g}" for name, (wide, high, *_) in panels.items()]
    return [{"file": str(path) if path else None, "surface": ident, "panels": panels} for path, ident, panels in made], "\n".join(lines), 0


def _rebuild(args):
    done = rebuild.run(args.brand)
    lines = list(done["made"])
    if done["stopped"]:
        lines = lines[:-1] + _told(done["stopped"], done["result"]) + ["stopped here: fix the source, then run `design-os-brand rebuild` again"]
    elif done["waiting"]:
        lines += ["", "waiting for the owner:", *(f"  {line}" for line in done["waiting"])]
    return done, "\n".join(lines), 1 if done["stopped"] else 0


def _outline(args):
    path = rec.inside(args.brand, args.out)
    if path.exists():
        raise rec.RecordError(f"{args.out} already exists")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(typeface.drawing(rec.inside(args.brand, args.font), args.text, args.weight, args.spacing), encoding="utf-8")
    return str(path), f"wrote {path}\nThis is the start of a drawing, not a mark yet.", 0


def _each(maker, part):
    def run(args):
        made = [str(maker(args.brand, surface["id"])) for surface in _surfaces(args, part)]
        return made, "\n".join(f"wrote {p}" for p in made), 0
    return run


def _print(args):
    made = [str(printfile.write(args.brand, s["id"], draft=args.draft)) for s in _surfaces(args, "artwork")]
    return made, "\n".join(f"wrote {p}" for p in made) + "\nThis is not a PDF/X file. Ask the printer for a contract proof.", 0


def _validate(args):
    result = validation.judge(args.brand)
    return result, validation.words(result), 1 if result["problems"] else 0


def _look(args):
    if args.idea:
        files = [str(path) for path in early.ideas(args.brand, args.idea, args.out)]
        return files, "\n".join([*(f"wrote {path}" for path in files), "send each stranger one picture that ends in -strangers.png, and no word with it"]), 0
    if not args.surface and not any("artwork" in s for s in checks.load(args.brand).get("surfaces", [])):
        files = [str(path) for path in early.look(args.brand, args.out)]
        return files, "\n".join([*(f"wrote {path}" for path in files), "nothing is measured here; run `design-os-brand check`"]), 0
    made, lines, good = {}, [], True
    for surface in _surfaces(args, "artwork"):
        sheet = Path(args.out) / f"{surface['id']}-look.png"
        made[surface["id"]] = rows = pictures.look(args.brand, surface["id"], sheet)
        good &= all(ok for _, ok, _ in rows)
        lines += [f"{item} {'pass' if ok else 'fix'}: {words}" for item, ok, words in rows] + [f"wrote {sheet}", f"wrote {sheet.with_name(surface['id'] + '-strangers.png')}"]
    beside = None if args.surface else early.packs(args.brand, args.out)
    return made, "\n".join(lines + ([f"wrote {beside}"] if beside else [])), 0 if good else 1


def _approve(args):
    entry = gates.approve(args.brand, args.gate, args.who, args.words, args.file)
    return entry, f"{args.gate} approved by {args.who}, bound to {len(entry['files'])} file(s)", 0


def _profiles(args):
    rows = profiles.find()
    text = "\n".join(f"{row['sha256']}  {row['name']}" for row in rows) or "no CMYK profile found; name a folder in DESIGN_OS_BRAND_PROFILES"
    return rows, text, 0 if rows else 1


def _limits(args):
    rows = {k: r for k, r in limits.table().items() if args.word in k}
    return rows, "\n".join(f"{k:<44} {r['value']:>6}  {', '.join(r['claims'])}" for k, r in rows.items()), 0 if rows else 1


def parser():
    top = argparse.ArgumentParser(prog="design-os-brand", description="One brand record, from brief to printed box.")
    top.add_argument("-C", "--brand", default=".", metavar="FOLDER", help="the brand folder (default: here)")
    top.add_argument("--json", action="store_true", help="print the full result as JSON")
    subs = top.add_subparsers(dest="command", required=True)

    def add(name, function, about):
        sub = subs.add_parser(name, help=about)
        sub.set_defaults(run=function)
        return sub
    start = add("init", _init, "start a brand record")
    for option, many in (("name", 0), ("language", 1), ("category", 0), ("offer", 0), ("owner", 1)):
        start.add_argument(f"--{option}", required=True, **({"action": "append"} if many else {}))
    add("status", _status, "show the gates and the next step")
    add("check", _check, "run every check the record is ready for")
    for name, about in (("mark", "thin parts and narrow gaps at the printed size"), ("colour", "ink, colour shift and contrast"),
                        ("type", "every letter of each language, in the font file"), ("artwork", "bleed, folds, glue, text, label and mark"),
                        ("tokens", "write the design tokens and check them"),
                        ("kit", "a place for each part of the kit, patterns that join, labels on AI pictures, and words the brand refuses"),
                        ("motion", "films that flash, a page without a still version, and a moving mark that ends on another mark"),
                        ("goods", "each print on clothes and things at its real size, against the limits of its process"),
                        ("launch", "every launch picture at its size, words that can be read, numbers with a source, and what each post waits for")):
        add(name, _check, about)
    for name, function, about in (("box", _box, "draw the dieline"), ("compose", _each(compose.write, "layout"), "build artwork from the layout"),
                                  ("proof", _each(proof.make, "artwork"), "make the sheet an owner approves from"),
                                  ("print", _print, "write the PDF for the printer")):
        add(name, function, about).add_argument("--surface", help="one surface only")
    subs.choices["print"].add_argument("--draft", action="store_true", help="before approval: writes a file marked as a draft")
    seen = add("look", _look, "draw everything an eye must judge, and compare the print file with the artwork; before there is artwork: the mark and the colours")
    seen.add_argument("--surface", help="one surface only")
    seen.add_argument("--idea", action="append", metavar="FILE", help="an SVG that may become the mark; repeat it to see several beside each other")
    seen.add_argument("--out", required=True, help="folder for the picture")
    add("rebuild", _rebuild, "after a change: dielines, artwork, checks, proof sheets, print files, in that order; stops at the first fault")
    letters = add("outline", _outline, "turn words into an SVG drawing without a font, to start a mark from")
    letters.add_argument("text")
    letters.add_argument("--font", required=True, help="font file in the brand folder")
    letters.add_argument("--out", required=True, help="new SVG file in the brand folder")
    letters.add_argument("--weight", type=float, help="for a font with a weight axis")
    letters.add_argument("--spacing", type=float, default=0, help="extra space between letters; 100 is the letter size")
    add("validate", _validate, "last check before a hand-over; changes nothing")
    yes = add("approve", _approve, "record an owner's approval in their own words")
    yes.add_argument("gate", choices=[*gates.GATES, gates.LAUNCH])
    yes.add_argument("--who", required=True)
    yes.add_argument("--words", required=True, help="what the owner really said")
    yes.add_argument("--file", action="append", default=[], help="another file this approval covers")
    add("profiles", _profiles, "list the press profiles on this machine")
    add("limits", _limits, "show the limits and the claims behind them").add_argument("word", nargs="?", default="")
    return top


def _say(words):
    """Print, and stop quietly when the reader has what it wanted, as `head` does."""
    try:
        print(words, flush=True)
    except BrokenPipeError:
        os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())


def main(argv=None):
    args = parser().parse_args(argv)
    try:
        result, text, code = args.run(args)
    except ERRORS as error:
        print(json.dumps({"error": why(error)}, ensure_ascii=False) if args.json else f"cannot run: {why(error)}", file=sys.stderr)
        return 2
    _say(json.dumps(result, ensure_ascii=False, indent=2, default=str) if args.json else text)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
