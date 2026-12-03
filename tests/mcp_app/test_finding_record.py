"""The finding record a graded sheet's result card writes beside the sheet.

Written only for a one-map result the card states (not a two-map grading, not
an estimate the package could not give), never fails the call, gives the
rate's range when some windows could not be judged, and names the part of a
map checked in parts, as the card does.
"""

from __future__ import annotations

import copy
from pathlib import Path
from typing import Any

import pytest

mcp = pytest.importorskip("mcp")

from olmoearth_agent.mcp_app import auth, finding, server, sheet  # noqa: E402

BASE = "http://mock-studio/api/v1"
ESTIMATE = "olmoearth_estimate_map_error"
VERSION = "v" + "c" * 16


@pytest.fixture(autouse=True)
def root(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """The output root, the read roots' own, and no key."""
    out = tmp_path / "outputs"
    out.mkdir()
    monkeypatch.setenv("OLMOEARTH_OUTPUT_ROOT", str(out))
    monkeypatch.delenv("OLMOEARTH_SCORES_ROOT", raising=False)
    monkeypatch.delenv(auth.KEY_ENV, raising=False)
    monkeypatch.setenv(auth.KEY_FILE_ENV, str(tmp_path / "cfg" / "studio.env"))
    return out.resolve()


def _inner(**extra: Any) -> dict[str, Any]:
    """An ok estimate's result: 80 labels on a random design, 12.5% wrong."""
    out: dict[str, Any] = {
        "available": True,
        "plan_design": "random",
        "seed": 3,
        "n_labelled": 80,
        "n_unjudged": 0,
        "nominal_coverage": 0.95,
        "valid_interval": {"estimate": 0.125, "low": 0.061, "high": 0.217},
    }
    out.update(extra)
    return out


async def _call(
    root: Path,
    monkeypatch: pytest.MonkeyPatch,
    inner: dict[str, Any],
    *,
    estimate: Any = "real",
) -> list[tuple[Any, ...]]:
    """The estimate through the tool's call, its export offered: the
    arguments of every finding write (none written to disk)."""
    sheet_path = root / "west_to_label.csv"
    sheet_path.write_text("order,window_index,wrong,reference_class\n", "utf-8")
    app = server.AppServer(None, keys=auth.KeyStore(), base_url=BASE)

    async def run(name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        """The agent's tool, stood in."""
        return {"ok": True, "result": copy.deepcopy(inner)}

    writes: list[tuple[Any, ...]] = []
    monkeypatch.setattr(app, "run_agent_tool", run)
    monkeypatch.setattr(sheet, "sheet_version", lambda p: VERSION, raising=False)
    monkeypatch.setattr(
        sheet, "record_grading", lambda p, v, design_path=None: {}, raising=False
    )
    monkeypatch.setattr(
        server,
        "_export_offer",
        lambda *a: {"labels_csv_path": str(sheet_path), "design_path": "d.json"},
    )
    monkeypatch.setattr(server, "_write_finding_safe", lambda *a: writes.append(a))
    if estimate is None:
        monkeypatch.setattr(server, "_estimate_result_safe", lambda *a, **k: None)
    elif estimate != "real":
        monkeypatch.setattr(server, "_estimate_result_safe", lambda *a, **k: estimate)
    args = {"design_path": str(root / "west.json"), "labels_path": str(sheet_path)}
    await app.call_agent_tool(ESTIMATE, args, views=True)
    await app.aclose()
    return writes


@pytest.mark.asyncio
async def test_an_estimate_the_package_could_not_give_writes_no_finding(
    root: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """``available`` false with an export offered: no crash, no record."""
    writes = await _call(root, monkeypatch, {"available": False, "reason": "no"})
    assert writes == []


@pytest.mark.asyncio
async def test_a_two_map_grading_writes_no_finding(
    root: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """No estimate card (a two-map grading): no one-map record."""
    writes = await _call(root, monkeypatch, _inner(which_map="A"), estimate=None)
    assert writes == []


@pytest.mark.asyncio
async def test_a_withdrawn_result_writes_no_finding(
    root: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    writes = await _call(
        root,
        monkeypatch,
        _inner(),
        estimate={"view": {"withdrawn": True}, "say_first": [], "notes": []},
    )
    assert writes == []


@pytest.mark.asyncio
async def test_a_stated_result_writes_its_finding(
    root: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    writes = await _call(
        root, monkeypatch, _inner(), estimate={"view": {}, "say_first": [], "notes": []}
    )
    assert len(writes) == 1
    path, result, _graded, unit = writes[0]
    assert path.endswith("west_to_label.csv") and result["n_labelled"] == 80
    assert unit == sheet.UNIT_SQUARE


def test_the_part_is_read_as_the_card_reads_it(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A named part; a whole map; a part that cannot be told (the card's hedge)."""
    contexts: list[Any] = [
        {"part": "West part", "n_parts": 2, "parts_known": True},
        {"part": "Whole", "n_parts": 1, "parts_known": True},
        None,
        {"part": "West part", "n_parts": 2, "parts_known": False},
    ]
    monkeypatch.setattr(server.check, "sheet_context", lambda p: contexts.pop(0))
    sq = sheet.UNIT_SQUARE
    assert server._finding_part("w_to_label.csv", sq) == ("West part", True)
    assert server._finding_part("w_to_label.csv", sq) == (None, True)
    assert server._finding_part("w_to_label.csv", sq) == (None, False)
    assert server._finding_part("w_to_label.csv", sq) == (None, False)
    assert server._finding_part("w_to_label.csv", sheet.UNIT_POINT) == (None, True)


def test_an_unknown_part_keeps_the_cards_hedge() -> None:
    text = finding.render_finding(
        _inner(),
        None,
        sheet_name="w_to_label.csv",
        part_hedge=server.SAY_PART_HEDGE,
    )
    assert server.SAY_PART_HEDGE in text
    assert "part_known: false" in text
    assert finding.verify(text)


def test_a_part_is_named_and_a_whole_map_is_not() -> None:
    text = finding.render_finding(
        _inner(), None, sheet_name="west_to_label.csv", part="West part"
    )
    assert "The West part of the map is estimated to be wrong on 12.5%" in text
    assert "This is the rate of West part alone" in text
    assert 'part: "West part"' in text
    assert finding.verify(text)
    whole = finding.render_finding(_inner(), None, sheet_name="w_to_label.csv")
    assert "The map is estimated to be wrong on 12.5%" in whole
    assert "part:" not in whole


def test_with_cannot_tell_the_rate_is_its_range() -> None:
    """``estimate`` None and ``estimate_range`` given: the range, never n/a."""
    inner = _inner(
        n_unjudged=4,
        valid_interval={
            "estimate": None,
            "estimate_range": [0.1, 0.15],
            "low": 0.05,
            "high": 0.24,
        },
    )
    text = finding.render_finding(inner, None, sheet_name="w_to_label.csv")
    assert "n/a" not in text
    assert "wrong on 10.0% of its windows, or 15.0% if the 4" in text
    assert "error_rate_range: [0.1, 0.15]" in text
    assert "error_rate:" not in text
    assert finding.verify(text)
