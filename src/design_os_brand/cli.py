"""The command line. Exit code 0: fine. 1: something must be fixed. 2: the command cannot run."""
import argparse
import json
import sys
from pathlib import Path

from design_os_brand import (artwork, colour, compose, dieline, gates, limits, mark, printfile, profiles, proof, record as rec, svg,
                             tokens, typeface)

ERRORS = (rec.RecordError, gates.GateError, compose.LayoutError, dieline.DielineError, limits.LimitError, mark.MarkError,
          printfile.PrintError, svg.SvgError, tokens.TokenError, typeface.FontError)
NEEDS = {"mark": ("mark", "surfaces"), "colour": ("colours", "pairs", "surfaces"), "type": ("type",),
         "artwork": ("mark", "colours", "type", "surfaces"), "tokens": ("mark", "colours", "pairs", "type")}
RUN = {"mark": mark.audit, "colour": colour.proof, "type": typeface.check, "artwork": artwork.check, "tokens": tokens.check}


def _files(data, name):
    """Every file a check reads, so its receipt goes stale when one of them changes."""
    fonts, master = [f["file"] for f in data.get("type", [])], [data["mark"]["master"]] if "mark" in data else []
    boxes = [p for s in data.get("surfaces", []) if "artwork" in s for p in (s["dieline"]["svg"], s["artwork"])]
    found = {"mark": master, "colour": [], "type": fonts, "artwork": master + fonts + boxes, "tokens": [tokens.FILE] + fonts}[name]
    return list(dict.fromkeys(found))


def _findings(result):
    """All findings of one check, whatever level they are stored at."""
    return result.get("findings") or [{"surface": r["surface"], **f} for r in result.get("surfaces", []) for f in r.get("findings", [])]


def _load(folder):
    """The record, or an error that lists every problem in it."""
    data = rec.load(folder)
    found = rec.problems(data)
    if found:
        raise rec.RecordError(f"{rec.FILE} has problems:\n  " + "\n  ".join(found))
    return data


def run_check(folder, name):
    data = _load(folder)
    missing = [part for part in NEEDS[name] if not data.get(part)]
    if missing:
        raise rec.RecordError(f"the {name} check needs {', '.join(missing)} in {rec.FILE}")
    if name == "artwork" and not any("artwork" in s for s in data["surfaces"]):
        raise rec.RecordError("no surface has artwork yet; run `design-os-brand compose`")
    if name == "tokens":
        tokens.write(folder)
    result = RUN[name](folder)
    gates.write_receipt(folder, name, result["ok"], _files(data, name), result)
    if name == "mark":
        rec.inside(folder, "checks/mark.svg").write_text(mark.picture(folder, result), encoding="utf-8")
    return result


def _line(finding):
    skip = ("kind", "advice", "limits")
    facts = ", ".join(f"{k} {'/'.join(map(str, v)) if isinstance(v, list) else v}" for k, v in finding.items() if k not in skip)
    return f"  {finding['kind']}: {facts}\n    {finding.get('advice', '')}".rstrip()


def _check(args):
    data = _load(args.brand)
    names = [args.command] if args.command in RUN else [n for n in RUN if all(data.get(p) for p in NEEDS[n])
                                                        and (n != "artwork" or any("artwork" in s for s in data["surfaces"]))]
    results = {name: run_check(args.brand, name) for name in names}
    lines = []
    for name, result in results.items():
        why = "" if result["ok"] or _findings(result) else "  not verified: " + "; ".join(
            f"{r['surface']}, {r['why']}" for r in result.get("surfaces", []) if r.get("why"))
        lines += [f"{name}: {'pass' if result['ok'] else 'fix'}", *([why] if why else []), *map(_line, _findings(result))]
    skipped = [n for n in RUN if n not in names] if args.command == "check" else []
    lines += [f"{name}: not run, the record has nothing for it yet" for name in skipped]
    return results, "\n".join(lines), 0 if results and all(r["ok"] for r in results.values()) else 1


def _status(args):
    rows = gates.status(args.brand)
    lines = [f"{row['gate']:<11} {row['state']:<9} {row['why']}".rstrip() for row in rows]
    waiting = next((row["gate"] for row in rows if row["state"] != "approved"), None)
    if waiting:
        first = " ".join(f"`design-os-brand {name}`" for name in gates.CHECKS[waiting])
        lines += ["", f"next: {'run ' + first + ', then ' if first else ''}show the owner the {waiting} work and record their own words with",
                  f'  design-os-brand approve {waiting} --who NAME --words "..."']
    return rows, "\n".join(lines), 0


def _surfaces(args, part):
    data = _load(args.brand)
    rows = [s for s in data.get("surfaces", []) if part in s and args.surface in (None, s["id"])]
    if not rows:
        raise rec.RecordError(f"no surface{' ' + args.surface if args.surface else ''} with a {part} in {rec.FILE}")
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
    made = []
    for surface in _surfaces(args, "dieline"):
        cut = surface["dieline"]
        path = rec.inside(args.brand, cut["svg"])
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(dieline.generate(cut["style"], cut["size_mm"]), encoding="utf-8")
        made.append(str(path))
    return made, "\n".join(f"wrote {p}" for p in made), 0


def _each(maker, part):
    def run(args):
        made = [str(maker(args.brand, surface["id"])) for surface in _surfaces(args, part)]
        return made, "\n".join(f"wrote {p}" for p in made), 0
    return run


def _print(args):
    made = [str(printfile.write(args.brand, s["id"], draft=args.draft)) for s in _surfaces(args, "artwork")]
    return made, "\n".join(f"wrote {p}" for p in made) + "\nThis is not a PDF/X file. Ask the printer for a contract proof.", 0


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
    add("status", _status, "show the six gates and the next step")
    add("check", _check, "run every check the record is ready for")
    for name, about in (("mark", "thin parts and narrow gaps at the printed size"), ("colour", "ink, colour shift and contrast"),
                        ("type", "every letter of each language, in the font file"), ("artwork", "bleed, folds, glue, text, label and mark"),
                        ("tokens", "write the design tokens and check them")):
        add(name, _check, about)
    for name, function, about in (("box", _box, "draw the dieline"), ("compose", _each(compose.write, "layout"), "build artwork from the layout"),
                                  ("proof", _each(proof.make, "artwork"), "make the sheet an owner approves from"),
                                  ("print", _print, "write the PDF for the printer")):
        add(name, function, about).add_argument("--surface", help="one surface only")
    subs.choices["print"].add_argument("--draft", action="store_true", help="before approval: writes a file marked as a draft")
    yes = add("approve", _approve, "record an owner's approval in their own words")
    yes.add_argument("gate", choices=gates.GATES)
    yes.add_argument("--who", required=True)
    yes.add_argument("--words", required=True, help="what the owner really said")
    yes.add_argument("--file", action="append", default=[], help="another file this approval covers")
    add("profiles", _profiles, "list the press profiles on this machine")
    add("limits", _limits, "show the limits and the claims behind them").add_argument("word", nargs="?", default="")
    return top


def main(argv=None):
    args = parser().parse_args(argv)
    try:
        result, text, code = args.run(args)
    except ERRORS as error:
        print(json.dumps({"error": str(error)}, ensure_ascii=False) if args.json else f"cannot run: {error}", file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2, default=str) if args.json else text)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
