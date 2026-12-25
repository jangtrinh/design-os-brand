"""A local MCP server over standard input and output. It works inside one workspace folder and cannot record an approval."""
import argparse
import contextlib
import io
import json
import sys
from pathlib import Path

from design_os_brand import __version__, cli, validation

VERSIONS = ("2025-11-25", "2025-06-18", "2024-11-05")
LONGEST = 128 * 1024
BRAND = {"brand": {"type": "string", "description": "Brand folder, relative to the workspace"}}
SURFACE = {"surface": {"type": "string", "description": "One surface only"}}
TOOLS = {
    "brand_status": ("Show the approval gates and the next step: six, and a seventh for a brand that goes past its pack. Only a person can open a gate.", BRAND, ["brand"]),
    "brand_check": ("Run every check the record is ready for: mark, colour, type, artwork, tokens, kit, goods, launch, motion.", BRAND, ["brand"]),
    "brand_compose": ("Build the artwork from its layout.", {**BRAND, **SURFACE}, ["brand"]),
    "brand_proof": ("Make the sheet an owner looks at before approving.", {**BRAND, **SURFACE}, ["brand"]),
    "brand_print_draft": ("Write a print file marked as a draft.", {**BRAND, **SURFACE}, ["brand"]),
    "brand_validate": ("Final check: files are current, checks pass, approvals are intact.", BRAND, ["brand"]),
    "brand_limits": ("Look up limits and the claims behind them.", {"word": {"type": "string"}}, []),
}
WORDS = {"brand_status": ["status"], "brand_check": ["check"], "brand_compose": ["compose"], "brand_proof": ["proof"],
         "brand_print_draft": ["print", "--draft"]}


class Refused(Exception):
    """The request is not allowed or not complete."""


def _folder(workspace, name):
    path = (workspace / name).resolve()
    if path != workspace and workspace not in path.parents:
        raise Refused("the brand folder must be inside the workspace")
    return path


def call(workspace, name, given):
    """Run one tool. Returns its words and whether something must be fixed."""
    if name not in TOOLS:
        raise Refused(f"unknown tool {name}")
    _, fields, needed = TOOLS[name]
    if not isinstance(given, dict) or set(given) - set(fields) or set(needed) - set(given) or not all(
            isinstance(v, str) and v and not v.startswith("-") for v in given.values()):
        raise Refused(f"{name} takes {', '.join(fields)}")
    if name == "brand_limits":
        words = ["limits", *given.values()]
    else:
        folder = _folder(workspace, given["brand"])
        if name == "brand_validate":
            result = validation.judge(folder)
            return validation.words(result), bool(result["problems"])
        words = ["-C", str(folder), *WORDS[name], *(["--surface", given["surface"]] if "surface" in given else [])]
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
        code = cli.main(words)
    return out.getvalue().strip(), code != 0


def answer(workspace, message):
    """The reply to one message, or None when none is due."""
    method, given = message.get("method"), message.get("params") or {}
    if method == "initialize":
        asked = given.get("protocolVersion")
        return {"protocolVersion": asked if asked in VERSIONS else VERSIONS[0], "capabilities": {"tools": {}},
                "serverInfo": {"name": "design-os-brand", "version": __version__},
                "instructions": "Work from brand.json. Never claim an approval: an owner gives it in their own words at the command line."}
    if method == "ping":
        return {}
    if method == "tools/list":
        return {"tools": [{"name": name, "description": about, "inputSchema": {
            "type": "object", "properties": fields, "required": needed, "additionalProperties": False}}
            for name, (about, fields, needed) in TOOLS.items()]}
    if method == "tools/call":
        try:
            words, bad = call(workspace, given.get("name"), given.get("arguments") or {})
        except (Refused, *cli.ERRORS) as error:
            words, bad = cli.why(error), True
        return {"content": [{"type": "text", "text": words}], "isError": bad}
    return None


def _reply(workspace, line):
    """The answer to one line, or None for a message that asks for none."""
    try:
        message = json.loads(line) if len(line) <= LONGEST else None
    except ValueError:
        message = None
    if not isinstance(message, dict) or not isinstance(message.get("method"), str) or not isinstance(message.get("params") or {}, dict):
        return {"id": message.get("id") if isinstance(message, dict) else None, "error": {"code": -32600, "message": "not a readable request"}}
    if "id" not in message:
        return None
    try:
        result = answer(workspace, message)
    except Exception as error:  # one bad request must not end the session for every later one
        return {"id": message["id"], "error": {"code": -32603, "message": f"{type(error).__name__}: {error}"}}
    if result is None:
        return {"id": message["id"], "error": {"code": -32601, "message": "method not found"}}
    return {"id": message["id"], "result": result}


def serve(workspace, source, target):
    for line in source:
        reply = _reply(workspace, line)
        if reply:
            target.write(json.dumps({"jsonrpc": "2.0", **reply}) + "\n")  # plain ASCII, which every output can hold
            target.flush()


def main(argv=None):
    parser = argparse.ArgumentParser(prog="design-os-brand-mcp", description=__doc__)
    parser.add_argument("--workspace", required=True, type=Path, help="the only folder the tools may touch")
    workspace = parser.parse_args(argv).workspace.resolve()
    if not workspace.is_dir():
        print(f"cannot run: {workspace} is not a folder", file=sys.stderr)
        return 2
    serve(workspace, sys.stdin, sys.stdout)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
