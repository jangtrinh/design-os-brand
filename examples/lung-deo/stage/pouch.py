"""The tea pouch that stands in the drive-up box: plain paper, a flat seal and one green line where it tears."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(studio.__file__).parent))  # noqa: F821  the studio puts itself here before it runs this file
import objects  # noqa: E402

WIDE, DEEP, HIGH, SEAL = 70, 36, 124, 13


def make(item, plan):
    paper = studio.material("pouch", colour="#f4f1e8", rough=0.75, grain=0.25)  # noqa: F821
    line = studio.material("tear line", colour=plan["colours"]["leaf"], rough=0.6)  # noqa: F821
    objects.pouch("pouch", (WIDE, DEEP, HIGH), paper, seal=SEAL)
    for face in (-1, 1):
        objects.strip(f"tear line {face}", [(-WIDE / 2 + 0.5, face * 0.2, HIGH + 4), (WIDE / 2 - 0.5, face * 0.2, HIGH + 4)], [0.12, 0.12], 0.8, line)
