"""Find the design-os-brand package for the three commands beside this file: a checkout, or the installed package."""
import argparse
import os
import sys
from pathlib import Path


def arguments(about):
    parser = argparse.ArgumentParser(description=about, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--repo-root", type=Path, help="a checkout of design-os-brand (default: the one around this file, or the installed package)")
    return parser


def connect(given):
    """Make the package importable. Ends with exit code 2 and one line when that is not possible."""
    places = [given] if given else [p for p in Path(__file__).resolve().parents if (p / "src/design_os_brand").is_dir()][:1]
    for root in places:
        sys.path.insert(0, str(root.resolve() / "src"))
    try:
        import design_os_brand.cli
    except ImportError as error:
        print(f"cannot run: {error}. Install it with `python3 -m pip install -e PATH_TO_CHECKOUT`, or pass --repo-root", file=sys.stderr)
        raise SystemExit(2) from None
    os.environ.setdefault("PYTHONDONTWRITEBYTECODE", "1")
    return places[0].resolve() if places else None
