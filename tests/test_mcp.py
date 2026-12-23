"""The local server: one folder, no approvals, and one bad request never ends the session."""
import io
import json

import pytest

from design_os_brand import gates, mcp
from shipped import LABEL, copy, surface_of


@pytest.fixture
def workspace(tmp_path):
    room = tmp_path / "work"
    copy(LABEL, room).rename(room / "brand")
    return room.resolve()


def talk(workspace, *messages):
    out = io.StringIO()
    mcp.serve(workspace, io.StringIO("".join((m if isinstance(m, str) else json.dumps(m)) + "\n" for m in messages)), out)
    return [json.loads(line) for line in out.getvalue().splitlines()]


def use(tool, **given):
    return {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": tool, "arguments": given}}


def said(reply):
    return reply["result"]["content"][0]["text"], reply["result"]["isError"]


def test_the_handshake_and_the_list(workspace):
    first, second = talk(workspace, {"id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18"}},
                         {"method": "notifications/initialized"}, {"id": 2, "method": "tools/list"})
    assert first["result"]["protocolVersion"] == "2025-06-18"
    assert {t["name"] for t in second["result"]["tools"]} == set(mcp.TOOLS)


def test_no_tool_can_approve(workspace):
    assert not [name for name in mcp.TOOLS if "approve" in name]
    assert not [words for words in mcp.WORDS.values() if "approve" in words]
    words, bad = said(talk(workspace, use("brand_approve", brand="brand", gate="foundation"))[0])
    assert bad and "unknown tool" in words
    for given in ({"brand": "brand", "surface": "--who"}, {"brand": "brand", "gate": "foundation"}, {"brand": ["brand"]}, {}):
        assert said(talk(workspace, use("brand_check", **given))[0])[1]
    assert all(row["state"] != "approved" for row in gates.status(workspace / "brand"))


@pytest.mark.parametrize("place", ["..", "../..", "/etc", "brand/../../outside", "link"])
def test_a_path_outside_the_workspace_is_refused(workspace, place):
    outside = workspace.parent / "outside"
    outside.mkdir()
    (workspace / "link").symlink_to(outside)
    for tool in ("brand_status", "brand_compose", "brand_validate"):
        words, bad = said(talk(workspace, use(tool, brand=place))[0])
        assert bad and "inside the workspace" in words
    assert list(outside.iterdir()) == []


def test_a_tool_does_the_same_as_the_command(workspace):
    words, bad = said(talk(workspace, use("brand_compose", brand="brand"))[0])
    assert not bad and surface_of(workspace / "brand")["artwork"] in words
    words, bad = said(talk(workspace, use("brand_limits", word="bleed"))[0])
    assert not bad and "bleed-" in words


def test_a_bad_request_gets_an_answer_and_the_next_one_still_works(workspace, monkeypatch):
    monkeypatch.setitem(mcp.WORDS, "brand_check", None)
    replies = talk(workspace, "not json", "[1]", {"id": 2, "method": "tools/call", "params": [1]}, {"id": 3, "method": "no/such"},
                   use("brand_check", brand="brand"), "x" * (mcp.LONGEST + 1), {"id": 9, "method": "ping"})
    assert [r["error"]["code"] for r in replies[:-1]] == [-32600, -32600, -32600, -32601, -32603, -32600]
    assert replies[-1] == {"jsonrpc": "2.0", "id": 9, "result": {}}


def test_a_workspace_that_does_not_exist_stops_the_server(tmp_path):
    assert mcp.main(["--workspace", str(tmp_path / "none")]) == 2
