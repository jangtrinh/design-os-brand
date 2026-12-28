#!/usr/bin/env python3
"""Copy the skill into one bundle for each host, with that host's manifest, or say which copies are old.

Hosts: claude-code, codex, gemini, grok-build. The skill folder is the only source. Bundles are plain copies, never links.

Usage: python3 scripts/sync_host_bundles.py [--check]
Exit code 0: written, or all current. 1: --check found old, missing or extra files. 2: cannot run.
"""
import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = Path("skills/es-brand-identity")
NAME, MARKET = "design-os-brand", "design-os-brand-local"
HOSTS = ("claude-code", "codex", "gemini", "grok-build")
MANAGED = ("bundles", ".claude-plugin", ".grok-plugin", ".agents/plugins")
KINDS = {".md", ".py", ".json"}
ABOUT = "Brand identity from brief to printed box: a record, measured checks, proof sheets and print files."
REPO = "https://github.com/jangtrinh/design-os-brand"
SITE = "https://jangtrinh.github.io/design-os-brand/"
ICON_SOURCE = Path("docs/favicon.svg")
CODEX_ICON = "bundles/codex/assets/icon.svg"
# Codex directory metadata lives in the com.openai extension, because the portable plugin schema allows no other top-level fields.
CODEX_INTERFACE = {
    "displayName": "DESIGN:OS Brand",
    "shortDescription": ABOUT,
    "longDescription": "Take one brand record from a brief to a logo, a label and a folding box, with measured checks for print colour, "
                       "Vietnamese type and Vietnamese food labels, proof sheets, and print files a printer can make.",
    "developerName": "DESIGN:OS",
    "category": "Productivity",
    "capabilities": ["Read", "Write"],
    "websiteURL": SITE,
    "defaultPrompt": [
        "Use es-brand-identity to turn this brand brief into a brand record, then build the logo, the label and the box.",
        "Check this label for Vietnamese type and Vietnamese food label rules, and show me every finding.",
        "Make the proof sheets and the print files for this brand, and list what still needs the owner's approval.",
    ],
    "composerIcon": "./assets/icon.svg",
    "logo": "./assets/icon.svg",
}


def _project(field):
    """One value from pyproject.toml. Python 3.10 has no reader for it, so only plain strings are taken."""
    found = re.search(rf'^{field} = "([^"]+)"$', (ROOT / "pyproject.toml").read_text(encoding="utf-8"), re.M)
    if not found:
        raise ValueError(f"pyproject.toml has no plain {field}")
    return found[1]


def _json(value):
    return (json.dumps(value, indent=2, ensure_ascii=False) + "\n").encode("utf-8")


def _skill():
    found = {}
    for path in sorted((ROOT / SKILL).rglob("*")):
        if path.is_symlink():
            raise ValueError(f"{path.relative_to(ROOT)} is a link; the skill holds plain files only")
        if path.is_dir() or path.suffix == ".pyc" or path.name == ".DS_Store":
            continue
        if path.suffix not in KINDS:
            raise ValueError(f"{path.relative_to(ROOT)} does not belong in a skill")
        found[path.relative_to(ROOT)] = path.read_bytes()
    return found


def _manifests():
    base = {"name": NAME, "version": _project("version"), "description": ABOUT}
    full = {**base, "author": {"name": "DESIGN:OS"}, "license": _project("license")}
    page = (f"# DESIGN:OS Brand\n\nFor brand, logo, packaging, label and print work, load [es-brand-identity]({SKILL}/SKILL.md).\n"
            "The commands need the design-os-brand package or a checkout of it. This bundle holds only the skill.\n")
    owner = {"name": MARKET, "owner": {"name": "DESIGN:OS"}}
    return {
        "bundles/claude-code/.claude-plugin/plugin.json": _json(full),
        "bundles/codex/plugin.json": _json({**full, "repository": REPO, "homepage": SITE,
                                            "extensions": {"com.openai": {"interface": CODEX_INTERFACE}},
                                            "$schema": "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json"}),
        CODEX_ICON: (ROOT / ICON_SOURCE).read_bytes(),
        "bundles/grok-build/plugin.json": _json(full),
        "bundles/gemini/gemini-extension.json": _json({**base, "contextFileName": "GEMINI.md"}),
        "bundles/gemini/GEMINI.md": page.encode("utf-8"),
        ".claude-plugin/marketplace.json": _json({**owner, "description": ABOUT,
                                                  "plugins": [{"name": NAME, "source": "./bundles/claude-code"}]}),
        ".grok-plugin/marketplace.json": _json({**owner, "plugins": [{"name": NAME, "source": {
            "type": "local", "path": "./bundles/grok-build"}}]}),
        ".agents/plugins/marketplace.json": _json({"name": MARKET, "interface": {"displayName": "DESIGN:OS Brand"}, "plugins": [{
            "name": NAME, "source": {"source": "local", "path": "./bundles/codex"},
            "policy": {"installation": "AVAILABLE", "authentication": "ON_INSTALL"}, "category": "Productivity"}]}),
    }


def expected():
    made = {ROOT / name: data for name, data in _manifests().items()}
    for path, data in _skill().items():
        made.update({ROOT / "bundles" / host / path: data for host in HOSTS})
    return made


def _present():
    for name in MANAGED:
        for path in sorted((ROOT / name).rglob("*")):
            if path.is_symlink() or path.is_file():
                yield path


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--check", action="store_true", help="write nothing; exit 1 when a bundle is old")
    args = parser.parse_args(argv)
    try:
        made = expected()
    except (OSError, ValueError) as error:
        print(f"cannot run: {error}", file=sys.stderr)
        return 2
    extra = [path for path in _present() if path not in made or path.is_symlink()]
    old = [path for path, data in made.items() if path.is_symlink() or not path.is_file() or path.read_bytes() != data]
    if args.check:
        for path in sorted({*old, *extra}):
            print(f"{'old or missing' if path in made else 'extra'}: {path.relative_to(ROOT)}; run `python3 scripts/sync_host_bundles.py`")
        return 1 if old or extra else 0
    for path in extra:
        path.unlink()
        print(f"removed {path.relative_to(ROOT)}, the skill does not have it")
    for path in {*old, *(p for p in extra if p in made)}:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(made[path])
    print(f"{len(made)} files in {len(HOSTS)} bundles are current, {len(old)} written")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
