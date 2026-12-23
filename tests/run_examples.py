"""Build every example with the skill's own commands, then run validate and look on the result. For CI and for a last look by hand.

Usage: python3 tests/run_examples.py --out FOLDER
FOLDER gets one brand folder and one look sheet for each example. Exit code 1 when any command fails.
"""
import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

from shipped import FOLDERS, ROOT, coated, copy

from design_os_brand import assemble

SKILL = ROOT / "skills/es-brand-identity"


def run(command, *words):
    print(f"$ {command} {' '.join(str(w) for w in words)}", flush=True)
    code = subprocess.run([sys.executable, str(SKILL / command), "--repo-root", str(ROOT), *map(str, words)]).returncode
    print(f"exit {code}", flush=True)
    return code


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", type=Path, required=True, help="a new folder")
    out = parser.parse_args().out
    out.mkdir(parents=True)
    if not coated():
        print("no FOGRA39 profile on this machine, so no colour can be measured")
        return 1
    print(f"press profile: {coated()['name']}, {coated()['sha256']}")
    codes = []
    with tempfile.TemporaryDirectory() as room:
        for folder in FOLDERS:
            source, spec, made = copy(folder, room), Path(room) / f"{folder.name}.json", out / folder.name
            spec.write_text(json.dumps(assemble.spec_of(source, "unused"), ensure_ascii=False), encoding="utf-8")
            codes.append(run("build.py", "--spec", spec, "--drawings", source, "--output-dir", made))
            codes += [run("validate.py", made), run("look.py", made, "--out", out / "look" / folder.name)] if made.is_dir() else []
    return 1 if any(codes) else 0


if __name__ == "__main__":
    raise SystemExit(main())
