"""Does a film flash? Every frame is measured against the flash limits of WCAG, for changes of light and for red.

The picture is measured in small squares, at the size at which WCAG describes it: 1024 by 768. A square flashes too often when it holds more than twice
`flash-count` changes inside one second. The film fails when such squares cover more than `flash-area` of a field of 341 by 256 pixels.
Red is measured on linear light, and black counts as a colour without hue. The rules assume a usual screen at a usual distance.
"""
import json
import subprocess
from shutil import which

import numpy as np

from design_os_brand import limits

SEEN, FIELD, SQUARE = (1024, 768), (341, 256), 8                # pixels; the first two are WCAG's, the square is the grain of this measurement
WHITE = (0.1978, 0.4683)                                        # u' v' of white, for a square without light


class FilmError(Exception):
    """The film cannot be read. The message says why."""


def ready():
    return bool(which("ffmpeg") and which("ffprobe"))


def _about(path):
    asked = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height,avg_frame_rate", "-of", "json", str(path)],
                           capture_output=True, text=True, timeout=60)
    try:
        one = json.loads(asked.stdout)["streams"][0]
        up, down = (int(v) for v in one["avg_frame_rate"].split("/"))
        return one["width"], one["height"], up / down
    except (ValueError, KeyError, IndexError, ZeroDivisionError):
        raise FilmError(f"{path} is no film that ffprobe can read") from None


def _frames(path):
    """Each frame as linear light in squares, with the frames in a second."""
    wide, high, rate = _about(path)
    k = min(SEEN[0] / wide, SEEN[1] / high) / SQUARE
    across, down = max(1, round(wide * k)), max(1, round(high * k))
    run = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-i", str(path), "-vf", f"scale={across}:{down}:flags=area", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                           stdout=subprocess.PIPE)
    value = np.arange(256) / 255
    linear = np.where(value <= 0.04045, value / 12.92, ((value + 0.055) / 1.055) ** 2.4)
    size = across * down * 3
    try:
        while len(raw := run.stdout.read(size)) == size:
            yield rate, linear[np.frombuffer(raw, np.uint8).reshape(down, across, 3)]
        if run.wait(timeout=60):
            raise FilmError(f"ffmpeg stopped before the end of {path}; make the film again")
    finally:
        run.stdout.close()
        run.wait(timeout=60)


class _Light:
    """Counts the changes of light: up and down by the least change, with the darker side dark enough."""

    def __init__(self, shape):
        self.low, self.high, self.way = np.full(shape, np.inf), np.full(shape, -np.inf), np.zeros(shape, int)
        self.step, self.dark = limits.pick("flash-light-change", "screen")["value"], limits.pick("flash-dark-side", "screen")["value"]

    def changed(self, light):
        self.low, self.high = np.minimum(self.low, light), np.maximum(self.high, light)
        up = (self.way <= 0) & (light - self.low >= self.step) & (self.low < self.dark)
        down = (self.way >= 0) & (self.high - light >= self.step) & (light < self.dark) & ~up
        self.way = np.where(up, 1, np.where(down, -1, self.way))
        self.low, self.high = np.where(up | down, light, self.low), np.where(up | down, light, self.high)
        return up | down


class _Red:
    """Counts the changes to or from a strong red."""

    def __init__(self):
        self.last = None
        self.share, self.step = limits.pick("flash-red-share", "screen")["value"], limits.pick("flash-red-change", "screen")["value"]

    def changed(self, rgb):
        whole = rgb.sum(-1)
        x, y, z = (rgb @ row for row in np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]]))
        under = x + 15 * y + 3 * z
        dim = under < 0.02
        safe = np.where(dim, 1, under)
        now = np.stack([np.where(dim, WHITE[0], 4 * x / safe), np.where(dim, WHITE[1], 9 * y / safe), np.where(dim, 0, rgb[..., 0] / np.where(whole > 0, whole, 1))])
        if self.last is None:
            self.last = now
        moved = np.hypot(now[0] - self.last[0], now[1] - self.last[1]) > self.step
        hit = moved & ((now[2] >= self.share) | (self.last[2] >= self.share))
        self.last = np.where(moved, now, self.last)
        return hit


def _fullest(marked):
    """The largest share of one field that is marked, wherever the field lies."""
    wide, high = (max(1, round(side / SQUARE)) for side in FIELD)
    whole = np.pad(marked.astype(int).cumsum(0).cumsum(1), ((1, 0), (1, 0)))
    a, b = min(high, marked.shape[0]), min(wide, marked.shape[1])
    return float((whole[a:, b:] - whole[:-a, b:] - whole[a:, :-b] + whole[:-a, :-b]).max()) / (wide * high)


def measure(path):
    """The worst second of the film for light and for red: the share of a field that flashes too often, and when."""
    most, worst, past, length = limits.pick("flash-count", "screen")["value"] * 2, {"light": (0.0, 0.0), "red": (0.0, 0.0)}, {"light": [], "red": []}, 0
    for number, (rate, rgb) in enumerate(_frames(path)):
        if not number:
            seen, second = {"light": _Light(rgb.shape[:2]), "red": _Red()}, max(1, round(rate))
            count = {kind: np.zeros(rgb.shape[:2], int) for kind in seen}
        light = rgb @ np.array([0.2126, 0.7152, 0.0722])
        for kind, one in seen.items():
            hit = one.changed(light if kind == "light" else rgb)
            past[kind].append(hit)
            count[kind] += hit
            if len(past[kind]) > second:
                count[kind] -= past[kind].pop(0)
            if (count[kind] > most).any():
                worst[kind] = max(worst[kind], (_fullest(count[kind] > most), number / rate), key=lambda pair: pair[0])
        length = (number + 1) / rate
    if not length:
        raise FilmError(f"{path} holds no picture")
    return {"seconds": round(length, 2), **{kind: {"share": round(share, 3), "at": round(at, 2)} for kind, (share, at) in worst.items()}}
