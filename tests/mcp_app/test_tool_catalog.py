"""The MCP tool catalog is a reviewed contract: contracts/mcp-tools-v1.json.

The file lists every tool the server can list (with panels): its name, who
may call it (the model, or a panel only), its annotations, and its arguments
by name and type. Descriptions are left out; they are reworded often and the
claim checks test them elsewhere.

Two checks, as in NVIDIA GeoNeMo's contracts (``contracts/mcp/tools-v1.json``
and the test that fails when a tool its skills rely on leaves or changes):

- the server's listing equals the file, so a tool added, removed, renamed or
  given a new argument shows up in review as a change to the file; after an
  intended change, rerun with ``OLMOEARTH_UPDATE_CONTRACTS=1`` and review the
  diff;
- every tool the agent's own words name (the skill catalog, the system
  prompt's soul, the MCP instructions) is in the file, so no text sends the
  model to a tool that is gone.
"""

from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any

import pytest

mcp = pytest.importorskip("mcp")
from mcp import types  # noqa: E402

from olmoearth_agent.mcp_app import auth, server  # noqa: E402
from olmoearth_agent.skills.registry import SKILLS  # noqa: E402

BASE = "http://mock-studio/api/v1"
CATALOG = Path(__file__).resolve().parents[2] / "contracts" / "mcp-tools-v1.json"
SOUL = Path(server.__file__).resolve().parents[1] / "harness" / "soul.md"
SCHEMA = "olmoearth-agent/mcp-tools/v1"
#: Words of the shape of a tool name that are not tools (packages).
NOT_TOOLS = frozenset({"olmoearth_agent", "olmoearth_pretrain", "olmoearth_inferencex"})
_TOOL_NAME = re.compile(r"\bolmoearth_[a-z][a-z_]*[a-z]\b")


@pytest.fixture(autouse=True)
def root(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """An output root of the test's own and no Studio key."""
    out = tmp_path / "outputs"
    out.mkdir()
    monkeypatch.setenv("OLMOEARTH_OUTPUT_ROOT", str(out))
    monkeypatch.delenv(auth.KEY_ENV, raising=False)
    monkeypatch.delenv("OLMOEARTH_READ_ONLY", raising=False)
    monkeypatch.setenv(auth.KEY_FILE_ENV, str(tmp_path / "cfg" / "studio.env"))


def _argument_type(schema: dict[str, Any]) -> str:
    """One argument's JSON type as the catalog writes it ("a|b" for a union)."""
    kind = schema.get("type")
    if isinstance(kind, list):
        return "|".join(sorted(str(k) for k in kind))
    if isinstance(kind, str):
        return kind
    options = schema.get("anyOf") or schema.get("oneOf") or []
    kinds = sorted(
        {str(o.get("type")) for o in options if isinstance(o, dict) and "type" in o}
    )
    return "|".join(kinds) if kinds else "any"


def _entry(tool: types.Tool) -> dict[str, Any]:
    """One tool's catalog entry."""
    schema = tool.inputSchema or {}
    properties = schema.get("properties") or {}
    meta = (tool.meta or {}).get("ui") or {}
    return {
        "name": tool.name,
        "visibility": list(meta.get("visibility") or ["model", "app"]),
        "annotations": (
            tool.annotations.model_dump(exclude_none=True) if tool.annotations else None
        ),
        "required": sorted(schema.get("required") or []),
        "arguments": {
            name: _argument_type(properties[name]) for name in sorted(properties)
        },
    }


async def _listing(monkeypatch: pytest.MonkeyPatch) -> tuple[Any, dict[str, Any]]:
    """The server (with panels) and its catalog as the file holds it."""
    monkeypatch.setattr(server, "client_renders_views", lambda _srv: True)
    app = server.AppServer(None, keys=auth.KeyStore(), base_url=BASE)
    srv: Any = server.build_server(app)
    result = await srv.request_handlers[types.ListToolsRequest](
        types.ListToolsRequest(method="tools/list")
    )
    tools = sorted((_entry(t) for t in result.root.tools), key=lambda e: e["name"])
    return srv, {"schema": SCHEMA, "tools": tools}


@pytest.mark.asyncio
async def test_the_listing_matches_the_reviewed_catalog(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _srv, listed = await _listing(monkeypatch)
    text = json.dumps(listed, indent=2, sort_keys=False) + "\n"
    if os.environ.get("OLMOEARTH_UPDATE_CONTRACTS") == "1":
        CATALOG.parent.mkdir(parents=True, exist_ok=True)
        CATALOG.write_text(text, encoding="utf-8")
    assert (
        CATALOG.is_file()
    ), "run once with OLMOEARTH_UPDATE_CONTRACTS=1 to write the catalog"
    reviewed = json.loads(CATALOG.read_text(encoding="utf-8"))
    assert reviewed == listed, (
        "the MCP tools changed; if intended, rerun with OLMOEARTH_UPDATE_CONTRACTS=1 "
        "and review the diff of contracts/mcp-tools-v1.json"
    )


@pytest.mark.asyncio
async def test_every_tool_the_agents_words_name_is_in_the_catalog(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    srv, listed = await _listing(monkeypatch)
    names = {entry["name"] for entry in listed["tools"]}
    sources = {
        "skill catalog": {tool for skill in SKILLS for tool in skill.tools},
        "soul.md": set(_TOOL_NAME.findall(SOUL.read_text(encoding="utf-8"))),
        "MCP instructions": set(_TOOL_NAME.findall(srv.instructions or "")),
    }
    for source, named in sources.items():
        assert named, f"{source} names no tool: the pattern no longer reads it"
        assert sorted(named - NOT_TOOLS - names) == [], source
