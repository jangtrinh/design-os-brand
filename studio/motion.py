#!/usr/bin/env python3
"""The mark of a brand in motion: an SVG that plays once, and a film, both from the table that `motion.mark` names.

    python studio/motion.py BRAND              writes mark.svg and mark.mp4 beside the table
    python studio/motion.py BRAND --sheet OUT.png    also puts eight moments on one sheet, to look at

It needs rsvg-convert and ffmpeg. The film starts still, ends on the approved mark, and holds it for `hold` seconds.
It does not write over a file that the record names for another purpose, over one that it did not make, or over one that somebody changed since.
"""
import argparse
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from design_os_brand import motion, own_files, record as rec  # noqa: E402

NOTE = "design-os-brand, the mark in motion"                    # the comment in the film


def run(command, **more):
    """rsvg-convert or ffmpeg. Its own words go to the screen; the error says which of the two to look at."""
    try:
        subprocess.run(command, check=True, **more)
    except (OSError, subprocess.SubprocessError):
        raise motion.MotionError(f"{command[0]} stopped or is not installed; read its message above, or install it") from None


def draw(scene, second, out):
    """One moment as a PNG."""
    run(["rsvg-convert", "-o", str(out)], input=motion.picture(scene, second).encode(), timeout=60)
    return out


def film(scene, out):
    """Every frame drawn, then put together; frames after the last move are one picture."""
    plan = scene["plan"]
    moves, whole = round(plan["seconds"] * motion.FPS), round((plan["seconds"] + plan["hold"]) * motion.FPS)
    with tempfile.TemporaryDirectory() as room, ThreadPoolExecutor(6) as many, own_files.whole(out) as part:
        list(many.map(lambda n: draw(scene, n / motion.FPS, Path(room) / f"{n:05}.png"), range(moves + 1)))
        run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(motion.FPS), "-i", f"{room}/%05d.png",
                        "-vf", f"tpad=stop_mode=clone:stop_duration={max(0, whole - moves - 1) / motion.FPS:.4f},scale=out_color_matrix=bt709:out_range=tv,format=yuv420p",
                        "-c:v", "libx264", "-crf", "14", "-preset", "slow", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
                        "-metadata", f"comment={NOTE}", "-movflags", "+faststart", str(part)], timeout=600)


def sheet(scene, out):
    """Eight moments, evenly spaced over the move."""
    with tempfile.TemporaryDirectory() as room:
        shots = [Image.open(draw(scene, scene["plan"]["seconds"] * n / 7, Path(room) / f"{n}.png")).convert("RGB") for n in range(8)]
        wide, high = 480, round(480 * shots[0].height / shots[0].width)
        page = Image.new("RGB", (4 * wide + 50, 2 * high + 30), "white")
        for n, shot in enumerate(shots):
            page.paste(shot.resize((wide, high)), (10 + n % 4 * (wide + 10), 10 + n // 4 * (high + 10)))
        own_files.save_sheet(page, out)


def main():
    ask = argparse.ArgumentParser(description=f"{__doc__}\n{motion.__doc__}", formatter_class=argparse.RawDescriptionHelpFormatter)
    ask.add_argument("brand")
    ask.add_argument("--sheet")
    say = ask.parse_args()
    try:
        data = rec.load(say.brand)
        if "mark" not in data.get("motion", {}):
            raise motion.MotionError("the record names no table in motion.mark")
        scene, beside = motion.scene(say.brand, data), rec.inside(say.brand, data["motion"]["mark"])
        both = beside.with_suffix(".svg"), beside.with_suffix(".mp4")
        for why in [*(own_files.refused(say.brand, data, "motion.py", out) for out in both), own_files.sheet_refused(say.brand, data, say.sheet) if say.sheet else None]:
            if why:
                raise motion.MotionError(why)
        with own_files.whole(both[0]) as part:                                      # it moves into place only when the film is made too
            part.write_text(motion.animated(scene), encoding="utf-8")
            film(scene, both[1])
        own_files.remember(say.brand, "motion.py", *both)
        if say.sheet:
            sheet(scene, say.sheet)
    except (motion.MotionError, rec.RecordError) as error:
        sys.exit(str(error))
    except (OSError, ValueError) as error:
        sys.exit(f"cannot make the films: {error}")
    print(f"wrote {beside.with_suffix('.svg')} and {beside.with_suffix('.mp4')}")


if __name__ == "__main__":
    main()
