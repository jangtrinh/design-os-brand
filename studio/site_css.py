"""The brand's own css for its web page, held to the promises of the page: still for whoever switched motion off, the times of the record, and nothing from a network."""
import re

from design_os_brand.plays import CSS_REMARK

INLINE = re.compile(r"""url\(\s*(?:"data:[^"]*"|'data:[^']*'|data:[^)]*)\s*\)""", re.I)   # a file written into the css itself


class SiteError(Exception):
    """The page cannot be made. The message says what to change."""


def checked(path, name, brand):
    """The brand's own css. It may move things only for people who did not switch motion off, and in the times of the record."""
    css = path.read_text(encoding="utf-8")
    bare = CSS_REMARK.sub(lambda m: m[1] or " ", css)
    depth = 0
    for number, line in enumerate(re.sub(r"/\*.*?\*/", lambda m: "\n" * m[0].count("\n"), css, flags=re.S).split("\n"), 1):
        for sign in re.findall(r"[{}]", line):
            depth += 1 if sign == "{" else -1
            if depth < 0:
                raise SiteError(f"{name}, line {number}: this }} closes nothing, and a browser drops the rule after it; take it out")
    if depth:
        raise SiteError(f"{name} opens {depth} more {{ than it closes; a browser drops what follows")
    if re.search(r"</\s*style", css, re.I):                    # a browser ends the style there, also inside a comment
        raise SiteError(f"{name} holds a closing style tag; take it out")
    for found, why in ((r"@import", "@import"), (r"blur\s*\(", "a blur"), (r"\binfinite\b", "motion that never ends"),
                       (r"cubic-bezier|\blinear\s*\(", "an ease of its own (use var(--ease))"), (r"\\", "a backslash")):
        if re.search(found, bare, re.I):
            raise SiteError(f"{name} holds {why}; take it out")
    if any(re.search(r"""["']\s*(?:[a-z][a-z0-9+.-]*:)?//""", inside, re.I) for inside in _loaded(INLINE.sub(" ", bare))):
        raise SiteError(f"{name} loads something from a network; use a file of the brand")
    for target in re.findall(r"""url\(\s*["']?([^"')]*)""", bare, re.I):
        if target.startswith(("data:", "#")):
            continue
        if re.match(r"/|[a-z][a-z0-9+.-]*:", target, re.I):
            raise SiteError(f"{name}: url({target}) must be a path to a file of the brand, from the folder of the page")
        beside = (path.parent / target.split("?")[0].split("#")[0]).resolve()
        if not beside.is_file() or not beside.is_relative_to(brand):
            raise SiteError(f"{name}: url({target}) names no file in the brand folder")
    still, moving = outside_motion(bare)
    if re.search(r"(?<![-\w])(animation|transition)(-[a-z]+)?\s*:|@keyframes|scroll-behavior\s*:\s*smooth", still, re.I):
        raise SiteError(f"{name} moves something for everybody; put it inside @media (prefers-reduced-motion: no-preference)")
    if re.search(r"(?<![\w.-])\d*\.?\d+m?s\b", moving):
        raise SiteError(f"{name} has its own time; use var(--quick) or var(--slow), which come from the record")
    return css


def _loaded(css):
    """What stands inside url(), src() and image-set(). An address in a selector or in `content` loads nothing."""
    for start in re.finditer(r"(?<![\w-])(?:url|src|(?:-webkit-)?image-set)\(", css, re.I):
        depth, end = 1, len(css)
        for sign in re.compile(r"""\"[^"]*"|'[^']*'|[()]""").finditer(css, start.end()):
            depth += {"(": 1, ")": -1}.get(sign[0], 0)
            if not depth:
                end = sign.start()
                break
        yield css[start.end():end]


def outside_motion(css):
    """The css that everybody gets, and the css inside the blocks for people who allow motion."""
    still, moving, at = [], [], 0
    for found in re.finditer(r"@media\s*\(\s*prefers-reduced-motion\s*:\s*no-preference\s*\)\s*\{", css, re.I):
        if found.start() < at:
            continue
        depth, end = 1, found.end()
        while depth and end < len(css):
            depth += {"{": 1, "}": -1}.get(css[end], 0)
            end += 1
        still.append(css[at:found.start()])
        moving.append(css[found.end():end - 1])
        at = end
    still.append(css[at:])
    return " ".join(still), " ".join(moving)
