"""Every listed MCP tool carries annotations that say what it does to the world.

``olmoearth_agent.tools.annotations`` names each tool's effect; the server
puts it on the tool as MCP ``ToolAnnotations``. A tool the table does not
name would get the protocol's worst-case defaults, so the table must cover
every tool the server can list (with panels, and with a read-only key).
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

mcp = pytest.importorskip("mcp")
from mcp import types  # noqa: E402

from olmoearth_agent.mcp_app import auth, server  # noqa: E402
from olmoearth_agent.skills.registry import STUDIO_WRITE_TOOLS  # noqa: E402
from olmoearth_agent.tools.annotations import EFFECTS  # noqa: E402

BASE = "http://mock-studio/api/v1"


@pytest.fixture(autouse=True)
def root(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """An output root of the test's own and no Studio key."""
    out = tmp_path / "outputs"
    out.mkdir()
    monkeypatch.setenv("OLMOEARTH_OUTPUT_ROOT", str(out))
    monkeypatch.delenv(auth.KEY_ENV, raising=False)
    monkeypatch.setenv(auth.KEY_FILE_ENV, str(tmp_path / "cfg" / "studio.env"))


async def _tools(monkeypatch: pytest.MonkeyPatch) -> dict[str, types.Tool]:
    """Every tool a client with panels lists, by name."""
    monkeypatch.setattr(server, "client_renders_views", lambda _srv: True)
    app = server.AppServer(None, keys=auth.KeyStore(), base_url=BASE)
    srv: Any = server.build_server(app)
    result = await srv.request_handlers[types.ListToolsRequest](
        types.ListToolsRequest(method="tools/list")
    )
    return {tool.name: tool for tool in result.root.tools}


@pytest.mark.asyncio
async def test_every_listed_tool_is_annotated(monkeypatch: pytest.MonkeyPatch) -> None:
    """No tool is listed without its four hints, and the table names no stale tool."""
    tools = await _tools(monkeypatch)
    missing = sorted(name for name, tool in tools.items() if tool.annotations is None)
    assert missing == []
    for name, tool in tools.items():
        hints = tool.annotations.model_dump(exclude_none=True)
        assert hints == EFFECTS[name].hints(), name
    assert sorted(set(EFFECTS) - set(tools)) == []


@pytest.mark.asyncio
async def test_studio_writes_are_not_read_only(monkeypatch: pytest.MonkeyPatch) -> None:
    """The tools a read-only key leaves out are exactly the agent's non-idempotent Studio writes."""
    tools = await _tools(monkeypatch)
    for name in STUDIO_WRITE_TOOLS:
        hints = tools[name].annotations
        assert hints.readOnlyHint is False
        assert hints.idempotentHint is False
        assert hints.openWorldHint is True
    model_tools = {
        name
        for name in tools
        if not name.startswith("olmoearth_app_")
        and EFFECTS[name].open_world
        and not EFFECTS[name].read_only
        and not EFFECTS[name].idempotent
    }
    assert model_tools == set(STUDIO_WRITE_TOOLS)


@pytest.mark.asyncio
async def test_only_forgetting_tools_are_destructive(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Nothing in Studio is ever removed: the only destructive tools forget local state."""
    tools = await _tools(monkeypatch)
    destructive = {
        name for name, tool in tools.items() if tool.annotations.destructiveHint
    }
    assert destructive == {"olmoearth_app_sign_out", "olmoearth_new_task"}
    assert all(not EFFECTS[name].open_world for name in destructive)
