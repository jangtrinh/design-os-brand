#!/usr/bin/env python3
"""Draw everything an eye must judge on one sheet, and measure what an eye cannot. The items are in look.md.

Needs rsvg-convert (librsvg) and pdftoppm, pdfinfo and pdffonts (Poppler). It never installs them.
For each surface it writes SURFACE-look.png, and SURFACE-strangers.png with the bare mark for someone who does not know the brand.
Exit code 0: L1 to L5 pass; the eye items are still yours. 1: a measured item fails. 2: cannot run.
"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
import tool  # noqa: E402


def main():
    parser = tool.arguments(__doc__)
    parser.add_argument("brand", type=Path, help="the brand folder")
    parser.add_argument("--out", type=Path, required=True, help="folder for the pictures")
    parser.add_argument("--surface", help="one surface only")
    args = parser.parse_args()
    tool.connect(args.repo_root)
    from design_os_brand import cli
    code = cli.main(["-C", str(args.brand), "look", "--out", str(args.out), *(["--surface", args.surface] if args.surface else [])])
    if code == 0:
        print("L1 to L5 are measured. Open the sheet and judge the numbered eye items in look.md yourself.")
    return code


if __name__ == "__main__":
    raise SystemExit(main())
