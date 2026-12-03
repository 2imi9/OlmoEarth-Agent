# SPDX-License-Identifier: LicenseRef-OlmoEarth-Artifact-License
# Copyright (c) 2026 OlmoEarth Agent contributors
"""Each catalog skill has a card that agrees with the code, served as a resource."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from olmoearth_agent.skills.cards import card_path, skill_resources
from olmoearth_agent.skills.registry import SKILLS, SkillSpec
from olmoearth_agent.tools.annotations import EFFECTS

REPO = Path(__file__).resolve().parents[2]
#: The fields every card gives, in order.
FIELDS = (
    "Owner",
    "License",
    "Purpose",
    "Tools",
    "Writes to Studio",
    "Network / credentials",
    "Outputs",
    "Risks",
    "Mitigations",
    "Tested by",
)
_FIELD = re.compile(
    r"^- \*\*(?P<key>[^*]+):\*\* (?P<value>.*?)(?=^- \*\*|\Z)", re.M | re.S
)


def _fields(name: str) -> dict[str, str]:
    """One card's fields, each value on one line."""
    text = card_path(name).read_text(encoding="utf-8")
    return {m["key"]: " ".join(m["value"].split()) for m in _FIELD.finditer(text)}


@pytest.mark.parametrize("skill", SKILLS, ids=lambda s: s.name)
def test_every_catalog_skill_has_a_complete_card(skill: SkillSpec) -> None:
    assert card_path(skill.name).is_file()
    assert tuple(_fields(skill.name)) == FIELDS


@pytest.mark.parametrize("skill", SKILLS, ids=lambda s: s.name)
def test_a_cards_tools_and_studio_writes_agree_with_the_code(
    skill: SkillSpec,
) -> None:
    fields = _fields(skill.name)
    tools = [t.strip() for t in fields["Tools"].split(",")]
    assert sorted(tools) == sorted(skill.tools)
    writes = any(
        not EFFECTS[t].read_only and EFFECTS[t].open_world and not EFFECTS[t].idempotent
        for t in skill.tools
    )
    assert fields["Writes to Studio"] == ("yes" if writes else "no")


@pytest.mark.parametrize("skill", SKILLS, ids=lambda s: s.name)
def test_the_tests_a_card_names_exist(skill: SkillSpec) -> None:
    named = re.findall(r"tests/[\w/]+(?:\.py)?", _fields(skill.name)["Tested by"])
    assert named
    for path in named:
        assert (REPO / path).exists(), path


def test_cards_and_packages_are_resources_with_their_own_text(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("OLMOEARTH_SKILLS_DIR", raising=False)
    resources = {r.uri: r for r in skill_resources()}
    for skill in SKILLS:
        assert f"skill://{skill.name}/skill-card.md" in resources
    package = resources["skill://olmoearth-studio-job-config/SKILL.md"]
    assert package.text().startswith("---\nname: olmoearth-studio-job-config")
    assert all(uri.startswith("skill://") for uri in resources)
