"""Write src/design_os_brand/data/limits.json from the knowledge packs. Run with --check to only compare."""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACKS = ROOT / "knowledge"
OUT = ROOT / "src" / "design_os_brand" / "data" / "limits.json"


def front(path):
    return path.read_text(encoding="utf-8").split("\n---\n", 1)[0]


def field(text, name):
    found = re.search(rf'^{name}: (".*")$', text, re.M)
    if not found:
        raise SystemExit(f"{name} is missing")
    return json.loads(found.group(1))


def linked(text, kind):
    return re.findall(rf'link_type: "{kind}"\n\s+target_id: "([^"]+)"', text)


def row(path):
    pack, text = path.parents[1], front(path)
    claims = linked(text, "limit-from")
    if not claims:
        raise SystemExit(f"{path.name} rests on no claim")
    sources = {}
    for claim in claims:
        for source in linked(front(pack / "claims" / f"{claim}.md"), "supported-by"):
            page = front(pack / "sources" / f"{source}.md")
            sources[field(page, "url")] = field(page, "publisher")
    keep = ("id", "title", "value", "unit", "compare", "basis", "applies_to")
    return {**{name: field(text, name) for name in keep}, "claims": claims,
            "sources": [{"publisher": who, "url": url} for url, who in sources.items()]}


def build():
    rows = [row(path) for path in sorted(PACKS.glob("*/limits/*.md"))]
    twice = {one["id"] for one in rows if sum(other["id"] == one["id"] for other in rows) > 1}
    if twice:
        raise SystemExit(f"two limits have one id: {', '.join(sorted(twice))}")
    return json.dumps({"made_by": "scripts/limits_from_pack.py", "limits": rows}, ensure_ascii=False, indent=1) + "\n"


if __name__ == "__main__":
    text = build()
    if "--check" in sys.argv:
        same = OUT.exists() and OUT.read_text(encoding="utf-8") == text
        print("limits.json matches the pack" if same else "limits.json differs: run scripts/limits_from_pack.py")
        sys.exit(0 if same else 1)
    OUT.write_text(text, encoding="utf-8")
    print(f"{len(json.loads(text)['limits'])} limits written")
