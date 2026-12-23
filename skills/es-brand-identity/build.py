#!/usr/bin/env python3
"""Build a new brand folder from one spec file, run every check on it, and make its proof sheet and draft print file.

A spec holds the brand record, the layouts, and the name of the folder with the fonts and SVG drawings.
The output folder must not exist yet. Nothing here can record an approval.
Exit code 0: built, every check passed. 1: built, something must be fixed. 2: cannot build.
"""
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
import tool  # noqa: E402


def main():
    parser = tool.arguments(__doc__)
    parser.add_argument("--spec", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True, help="a new folder")
    parser.add_argument("--drawings", type=Path, help="folder with the fonts and SVG files (default: `drawings` in the spec, from the checkout)")
    args = parser.parse_args()
    root = tool.connect(args.repo_root)
    from design_os_brand import assemble, cli
    try:
        spec = json.loads(args.spec.read_text(encoding="utf-8"))
        named = spec.get("drawings") if isinstance(spec, dict) else None
        drawings = args.drawings or (root / named if root and named else None)
        if not drawings:
            raise assemble.SpecError("name the folder with the fonts and drawings with --drawings")
        lines, good = assemble.build(spec, drawings, args.output_dir)
    except (OSError, ValueError, assemble.SpecError, *cli.ERRORS) as error:
        print(f"cannot build: {error}", file=sys.stderr)
        return 2
    print("\n".join(lines))
    return 0 if good else 1


if __name__ == "__main__":
    raise SystemExit(main())
