"""The server lists and reads the skill cards and packages as skill:// resources."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

mcp = pytest.importorskip("mcp")
from mcp import types  # noqa: E402

from olmoearth_agent.mcp_app import auth, server  # noqa: E402
from olmoearth_agent.skills.cards import card_path  # noqa: E402

BASE = "http://mock-studio/api/v1"


@pytest.fixture(autouse=True)
def root(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    out = tmp_path / "outputs"
    out.mkdir()
    monkeypatch.setenv("OLMOEARTH_OUTPUT_ROOT", str(out))
    monkeypatch.delenv(auth.KEY_ENV, raising=False)
    monkeypatch.setenv(auth.KEY_FILE_ENV, str(tmp_path / "cfg" / "studio.env"))
    monkeypatch.delenv("OLMOEARTH_SKILLS_DIR", raising=False)


@pytest.mark.asyncio
async def test_skill_files_are_listed_and_read_as_markdown() -> None:
    srv: Any = server.build_server(
        server.AppServer(None, keys=auth.KeyStore(), base_url=BASE)
    )
    listed = await srv.request_handlers[types.ListResourcesRequest](
        types.ListResourcesRequest(method="resources/list")
    )
    skills = {
        str(r.uri): r
        for r in listed.root.resources
        if str(r.uri).startswith("skill://")
    }
    card = "skill://olmoearth-review-set/skill-card.md"
    assert card in skills and "skill://olmoearth-studio-job-config/SKILL.md" in skills
    assert {r.mimeType for r in skills.values()} == {"text/markdown"}
    read = await srv.request_handlers[types.ReadResourceRequest](
        types.ReadResourceRequest(
            method="resources/read", params=types.ReadResourceRequestParams(uri=card)
        )
    )
    content = read.root.contents[0]
    assert content.mimeType == "text/markdown"
    assert content.text == card_path("olmoearth-review-set").read_text(encoding="utf-8")
