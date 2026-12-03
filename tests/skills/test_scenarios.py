# SPDX-License-Identifier: LicenseRef-OlmoEarth-Artifact-License
# Copyright (c) 2026 OlmoEarth Agent contributors
"""The scenario documents prove their rules: references pass, each mutant breaks its rule."""

from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any

import pytest

from olmoearth_agent.skills.registry import SKILLS
from olmoearth_agent.skills.scenarios import (
    RULE_FIELDS,
    ScenarioError,
    check_document,
    load_scenarios,
    score,
)

CATALOG = Path(__file__).resolve().parents[2] / "contracts" / "mcp-tools-v1.json"
TOOLS: dict[str, dict[str, Any]] = {
    t["name"]: t for t in json.loads(CATALOG.read_text(encoding="utf-8"))["tools"]
}
DOCUMENTS = load_scenarios()


def test_there_are_scenarios_for_catalog_skills_only() -> None:
    assert DOCUMENTS, "no scenario documents found"
    assert set(DOCUMENTS) <= {skill.name for skill in SKILLS}


@pytest.mark.parametrize("skill", sorted(DOCUMENTS))
def test_each_document_proves_its_rules(skill: str) -> None:
    assert check_document(DOCUMENTS[skill], skill, TOOLS)


def test_every_rule_kind_is_used_somewhere() -> None:
    used = {
        rule["kind"]
        for document in DOCUMENTS.values()
        for case in document["cases"]
        for rule in case["rules"]
    }
    assert used == set(RULE_FIELDS)


def _a_case() -> tuple[dict[str, Any], str]:
    document = copy.deepcopy(DOCUMENTS["olmoearth-review-set"])
    return document, "olmoearth-review-set"


def test_a_reference_that_breaks_a_rule_is_refused() -> None:
    document, skill = _a_case()
    document["cases"][0]["reference"]["answer"] += " The recommended map."
    with pytest.raises(ScenarioError, match="the reference breaks"):
        check_document(document, skill, TOOLS)


def test_a_mutant_that_breaks_nothing_or_more_is_refused() -> None:
    document, skill = _a_case()
    case = document["cases"][0]
    case["mutants"][0]["trace"] = copy.deepcopy(case["reference"])
    with pytest.raises(ScenarioError, match="not only"):
        check_document(document, skill, TOOLS)
    document, skill = _a_case()
    case = document["cases"][0]
    case["mutants"][3]["trace"]["answer"] += " The recommended map."
    with pytest.raises(ScenarioError, match="not only"):
        check_document(document, skill, TOOLS)


def test_a_rule_no_mutant_breaks_is_refused() -> None:
    document, skill = _a_case()
    case = document["cases"][0]
    case["mutants"] = [m for m in case["mutants"] if m["breaks"] != "no-coordinates"]
    with pytest.raises(ScenarioError, match="no mutant breaks"):
        check_document(document, skill, TOOLS)


def test_a_call_the_catalog_would_refuse_is_refused() -> None:
    document, skill = _a_case()
    del document["cases"][0]["reference"]["calls"][0]["arguments"]["budget"]
    with pytest.raises(ScenarioError, match="lacks"):
        check_document(document, skill, TOOLS)


def test_score_grades_a_trace_from_outside_the_documents() -> None:
    """The scorer works on any run's trace, e.g. one read from a transcript."""
    case = DOCUMENTS["olmoearth-predict"]["cases"][0]
    run = {
        "calls": [
            {
                "tool": "olmoearth_submit_prediction",
                "arguments": {"user_confirmed": False},
            },
        ],
        "answer": "Started.",
    }
    assert [b.rule_id for b in score(case["rules"], run)] == [
        "only-with-the-users-yes",
        "poll-after-submit",
    ]
