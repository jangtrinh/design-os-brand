#!/usr/bin/env python3
"""Check a brand folder before a hand-over. Offline; it changes nothing.

Prints one line per problem, `<check>: <what to fix>`, or `ok` and the gates still waiting for an owner.
Checks, in stages. When a stage fails, the later ones are named as not judged yet:
  contract                              contract.md beside this file is the one this version of the tool makes
  record                                brand.json follows its schema and has no gap
  files                                 every file it names is in the folder
  approvals, mark, colour, type         approved work is unchanged; the mark, the colours and the fonts pass
  artwork-current, tokens               the artwork and the token file are what the sources make now
  artwork                               bleed, folds, glue, text, label and mark pass
  kit                                   each part of the kit has a place, patterns join, AI pictures are labelled, refused words are absent
  goods                                 each print on clothes and things keeps the limits of its process
  launch                                launch pictures have their size, readable words and numbers with a source
  motion                                no film flashes, a page that moves has a still version, the moving mark ends on the approved one
  proof-current, print-current          the proof sheet and the print file are what the sources make now
Exit code 0: ok. 1: something must be fixed. 2: cannot run.
"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
import tool  # noqa: E402


def main():
    parser = tool.arguments(__doc__)
    parser.add_argument("brand", type=Path, help="the brand folder")
    args = parser.parse_args()
    tool.connect(args.repo_root)
    from design_os_brand import contract, validation
    if not contract.current(Path(__file__).with_name("contract.md")):
        print("contract: contract.md was edited or belongs to another version; run `python3 scripts/skill_files.py`, or install the matching skill")
        print(f"not judged yet: {', '.join(validation.NAMES)}")
        return 1
    try:
        result = validation.judge(args.brand)
    except OSError as error:
        print(f"cannot run: {error.filename}: {error.strerror}", file=sys.stderr)
        return 2
    print(validation.words(result))
    return 1 if result["problems"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
