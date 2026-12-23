"""Drawings for the maker of the three boxes that move: climb, halfway and levels.

    python source/assembly.py            writes two sheets per box, assembly-1.svg and assembly-2.svg and lists them in board/board.json
    python source/assembly.py --prove    plants one fault for each check and shows that it is caught

Everything comes from the box scripts beside this file: their dielines, their poses and their own measurements. The box files are not written.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import assembly_climb  # noqa: E402
import assembly_halfway  # noqa: E402
import assembly_levels  # noqa: E402
from assembly_checks import faults, prove  # noqa: E402
from assembly_page import BRAND, HERE, number  # noqa: E402

# folder: (how it is drawn, the name of the box, its outside sizes in numbers.json, its board). The names live here only.
BOXES = {
    "climb": (assembly_climb, "Lái lên đèo", lambda n: [n["sleeve"][k]["value"] for k in ("width", "depth", "height")], "bìa 0,5 mm"),
    "halfway": (assembly_halfway, "Nửa đường", lambda n: [row["value"] for row in n["closed"]], "bìa 0,5 mm"),
    "levels": (assembly_levels, "Mười lăm tầng", lambda n: [n["outside"][k]["value"] for k in ("wide", "deep", "high")], "bìa 0,5 và 0,3 mm"),
}


def sheet_size(ident):
    size = next(s for s in BRAND["surfaces"] if s["id"] == ident)["dieline"]["size_mm"]
    return f"{number(size['width'], 1)} × {number(size['height'], 1)}"


def listed():
    rows = []
    for folder, (_, name, sizes, board) in BOXES.items():
        numbers = json.loads((HERE / folder / "numbers.json").read_text(encoding="utf-8"))
        rows += [{"file": f"{folder}/assembly-{k}.svg", "name": f"Ráp hộp {name}, tờ {k}/2", "size": f"{' × '.join(number(v) for v in sizes(numbers))} mm, {board}"}
                 for k in (1, 2)]
    return rows


def main(proving):
    bad = 0
    for folder, (module, name, *_) in BOXES.items():
        sizes_ = sheet_size(f"{folder}-box")
        sheet, facts = module.build(name, (sizes_, sheet_size("levels-strip")) if folder == "levels" else sizes_)
        fresh = module.measure()
        found = faults(sheet, facts, fresh)
        bad += len(found)
        print(f"{folder}: {len(found)} faults, {len(facts['sources'])} glue places, {len(sheet.plays)} play numbers")
        for fault in found:
            print(f"  {fault}")
        if proving:
            for title, caught in prove(sheet, facts, fresh):
                print(f"  planted: {title} -> {caught}")
        else:
            for k, page in enumerate(sheet.pages):
                (HERE / folder / f"assembly-{k + 1}.svg").write_text(page.svg(), encoding="utf-8")
    if not proving:
        file = HERE / "board/board.json"
        plan = json.loads(file.read_text(encoding="utf-8"))
        plan["drawings"] = listed()
        file.write_text(json.dumps(plan, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main("--prove" in sys.argv[1:]))
