"""The way from a brief to a hand-over, step by step: one source, a page for the agent, a page in Vietnamese, and a map.

The source is `docs/workflow.json`. `scripts/skill_files.py` writes the pages.
"""
import json
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "docs/workflow.json"
HOME = "https://github.com/jangtrinh/"
INK, QUIET, LINE, GREEN, PALE, GATE = "#1f2a24", "#5d6a63", "#dfe4df", "#2f6b4c", "#f3f6f2", "#c4472b"

WORDS = {
    "en": {"title": "From a brief to a launch, step by step", "say": "Say this", "do": "The agent", "makes": "You get", "done": "Done when",
           "you": "You decide", "with": "Helped by", "gate": "Approval", "used": "In this kit", "next": "Can go on from here, not tried with this kit yet",
           "fix": "When the result is not right", "repos": "Which DESIGN:OS repository does what", "steps": "Steps", "repo": "Repository",
           "does": "What it does here", "waits": "you approve"},
    "vi": {"title": "Từ ý tưởng tới ra mắt, từng bước", "say": "Bạn nói", "do": "AI làm", "makes": "Bạn nhận", "done": "Xong khi",
           "you": "Bạn quyết", "with": "Repo lo việc này", "gate": "Cửa duyệt", "used": "Đang dùng trong bộ này", "next": "Có thể đi tiếp, chưa thử với bộ này",
           "fix": "Khi kết quả chưa đúng ý", "repos": "Repo DESIGN:OS nào lo khâu nào", "steps": "Bước", "repo": "Repo",
           "does": "Việc nó làm ở đây", "waits": "bạn duyệt"}}
GATES_VI = {"foundation": "nền tảng", "taste": "gu", "mark": "logo", "system": "màu và chữ", "packaging": "bao bì", "release": "phát hành", "launch": "ra mắt"}


def load():
    return json.loads(SOURCE.read_text(encoding="utf-8"))


def _repos(data, words, lang):
    at = {repo["id"]: [n for n, step in enumerate(data["steps"], 1) if repo["id"] in step["with"]] for repo in data["repos"]}
    rows = []
    for state in ("used", "next"):
        rows += [f"**{words[state]}**", "", f"| {words['repo']} | {words['does']} | {words['steps']} |", "| --- | --- | --- |"]
        for repo in (r for r in data["repos"] if r["state"] == state):
            numbers = at[repo["id"]] or [repo["step"]]
            shown = f"1-{len(numbers)}" if len(numbers) == len(data["steps"]) else ", ".join(map(str, numbers))
            rows.append(f"| [{repo['name']}]({HOME}{repo['name']}) | {repo['does'][lang]} | {shown} |")
        rows.append("")
    return rows


def _steps(data, words, lang, prompts):
    names, phase, rows = {r["id"]: r["name"] for r in data["repos"]}, None, []
    for n, step in enumerate(data["steps"], 1):
        if step["phase"] != phase:
            phase = step["phase"]
            rows += [f"## {data['phases'][phase][lang]}", ""]
            rows += [data["phases"][phase]["note"][lang], ""] if "note" in data["phases"][phase] else []
        rows += [f"### {n}. {step['title'][lang]}", "", f"**{words['say']}**", ""]
        for each in prompts:
            rows += ["```text", step["say"][each], "```", ""]
        rows += [f"- **{words[key]}**: {step[key][lang]}" for key in ("do", "makes", "done", "you")]
        if "gate" in step:
            said = f"{GATES_VI[step['gate']]} (`{step['gate']}`)" if lang == "vi" else f"`{step['gate']}`"
            rows.append(f"- **{words['gate']}**: {said}")
        rows += [f"- **{words['with']}**: {', '.join(names[r] for r in step['with'])}", ""]
    rows += [f"## {words['fix']}", ""]
    for row in data["corrections"]:
        rows += [f"**{row['when'][lang]}**", ""]
        for each in prompts:
            rows += ["```text", row["say"][each], "```", ""]
    return rows


def agent_page(data):
    """English for the agent, and each prompt in both languages, because people ask in both."""
    words = WORDS["en"]
    head = ["<!-- Made by scripts/skill_files.py from docs/workflow.json. Do not edit. -->", f"# {words['title']}", "",
            "A person says the words in the grey boxes, in either language. Fill in the square brackets. Do one step, show the result, say what comes next.",
            "Skip a step only when its result is already there. Stop at each approval: only the owner opens it, in their own words.",
            "BRAND is the folder of the brand. The `studio/` commands and `examples/` need a checkout of design-os-brand.", "",
            "To run all of it:", "", "```text", data["start"]["en"], "```", "", "```text", data["start"]["vi"], "```", ""]
    return "\n".join(head + _steps(data, words, "en", ("vi", "en")) + [f"## {words['repos']}", ""] + _repos(data, words, "en")).rstrip() + "\n"


def person_page(data):
    words = WORDS["vi"]
    head = ["<!-- Made by scripts/skill_files.py from docs/workflow.json. Do not edit. -->", f"# {words['title']}", "",
            "Chép câu trong khung xám, điền chỗ trong ngoặc vuông, gửi cho AI. Làm từng bước một. Ở mỗi cửa duyệt, AI phải dừng chờ bạn.",
            "BRAND là thư mục của thương hiệu. Bản tiếng Anh cho AI đọc: [workflow.md](../skills/es-brand-identity/workflow.md).", "",
            "Muốn chạy cả quy trình bằng một câu:", "", "```text", data["start"]["vi"], "```", "",
            f"![{words['repos']}](so-do-quy-trinh.svg)", ""]
    return "\n".join(head + _steps(data, words, "vi", ("vi",)) + [f"## {words['repos']}", ""] + _repos(data, words, "vi")).rstrip() + "\n"


def drawing(data, lang):
    """The map: one row for each step, one column for each repository, and a mark where the owner approves."""
    words, repos, steps = WORDS[lang], data["repos"], data["steps"]
    left, title, cell, high, top = 40, 330, 78, 40, 176
    first = left + title + 40
    wide = first + cell * len(repos) + 152
    tall = top + high * len(steps) + 96
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {wide} {tall}" font-family="Helvetica Neue, Arial, sans-serif" fill="{INK}">',
           f'<title>{escape(words["repos"])}</title><rect width="{wide}" height="{tall}" fill="#ffffff"/>']

    def say(x, y, size, text, colour=INK, weight=400, anchor="start", turn=0):
        spin = f' transform="rotate({turn} {x} {y})"' if turn else ""
        out.append(f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" fill="{colour}" text-anchor="{anchor}"{spin}>{escape(text)}</text>')
    used = sum(r["state"] == "used" for r in repos)
    say(left, 58, 26, words["title"], weight=700)
    out.append(f'<rect x="{first}" y="{top}" width="{cell * used}" height="{high * len(steps)}" fill="{PALE}"/>')
    for n, repo in enumerate(repos):
        short = repo["name"].removeprefix("design-os-") if repo["name"] != "design-os" else "design-os"
        say(first + cell * n + cell / 2 - 4, top - 14, 14, short, INK if repo["state"] == "used" else QUIET, 600 if repo["state"] == "used" else 400, turn=-32)
    phase = None
    for n, step in enumerate(steps):
        y = top + high * n
        new = step["phase"] != phase
        phase = step["phase"]
        out.append(f'<line x1="{left}" x2="{wide - left}" y1="{y}" y2="{y}" stroke="{INK if new else LINE}" stroke-width="{1.2 if new else 1}"/>')
        say(left + 22, y + 26, 15, str(n + 1), QUIET, anchor="end")
        say(left + 36, y + 26, 16, step["title"][lang], weight=600)
        for k, repo in enumerate(repos):
            x = first + cell * k + cell / 2
            if repo["id"] in step["with"]:
                out.append(f'<circle cx="{x}" cy="{y + high / 2}" r="8" fill="{GREEN}"/>')
            elif repo.get("step") == n + 1:
                out.append(f'<circle cx="{x}" cy="{y + high / 2}" r="7" fill="none" stroke="{QUIET}" stroke-width="1.6"/>')
        if "gate" in step:
            x = first + cell * len(repos) + 18
            out.append(f'<path d="M{x} {y + high / 2}l6 6 11 -13" fill="none" stroke="{GATE}" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>')
            say(x + 24, y + 25, 14, words["waits"], GATE)
    foot = top + high * len(steps)
    out.append(f'<line x1="{left}" x2="{wide - left}" y1="{foot}" y2="{foot}" stroke="{INK}" stroke-width="1.2"/>')
    out.append(f'<circle cx="{left + 14}" cy="{foot + 40}" r="8" fill="{GREEN}"/>')
    say(left + 32, foot + 45, 14, words["used"])
    out.append(f'<circle cx="{first + 8}" cy="{foot + 40}" r="7" fill="none" stroke="{QUIET}" stroke-width="1.6"/>')
    say(first + 26, foot + 45, 14, words["next"])
    return "\n".join([*out, "</svg>", ""])


def made(skill):
    """Path and text of each page made from the source."""
    data = load()
    return {skill / "workflow.md": agent_page(data), ROOT / "docs/quy-trinh-a-z.md": person_page(data),
            ROOT / "docs/workflow-map.svg": drawing(data, "en"), ROOT / "docs/so-do-quy-trinh.svg": drawing(data, "vi")}
