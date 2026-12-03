# SPDX-License-Identifier: LicenseRef-OlmoEarth-Artifact-License
# Copyright (c) 2026 OlmoEarth Agent contributors
"""Skill cards, and the skills as MCP resources.

A skill card says, for one row of the skill catalog
(:data:`~olmoearth_agent.skills.registry.SKILLS`), who owns it, what it does,
which tools it brings, whether it writes to Studio, what it needs, what can go
wrong and what guards against it, and which tests cover it. The cards live in
``skills/cards/<name>.md``; ``tests/skills/test_skill_cards.py`` checks each
card's tools against the catalog and its "Writes to Studio" line against the
tools' annotations (:mod:`~olmoearth_agent.tools.annotations`), so a card
cannot drift from the code.

The MCP server serves every card as ``skill://<name>/skill-card.md`` and every
instruction package as ``skill://<name>/SKILL.md``, so a client other than
this agent can read the skills too. Both follow NVIDIA GeoNeMo's skills
(``skill-card.md`` beside each skill; ``skill://<skill>/SKILL.md`` resources).
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from olmoearth_agent.skills.loader import SkillLoader
from olmoearth_agent.skills.registry import SKILLS

#: Where the cards live, one ``<name>.md`` per catalog row.
CARDS_DIR = Path(__file__).resolve().parent / "cards"
#: The resources' MIME type.
MARKDOWN = "text/markdown"
#: A skill name that is served as a resource (it becomes the URI's host).
_SKILL_NAME = re.compile(r"[a-z0-9][a-z0-9-]{0,62}")


@dataclass(frozen=True)
class SkillResource:
    """One skill file the MCP server serves."""

    uri: str
    name: str
    title: str
    path: Path

    def text(self) -> str:
        """The file's text."""
        return self.path.read_text(encoding="utf-8")


def card_path(name: str) -> Path:
    """The card of the catalog skill called ``name``."""
    return CARDS_DIR / f"{name}.md"


def skill_resources(loader: SkillLoader | None = None) -> list[SkillResource]:
    """Every skill card, then every instruction package's ``SKILL.md``, as resources.

    A card missing on disk is left out (the cards' test fails on it).

    Examples
    --------
    >>> uris = [r.uri for r in skill_resources()]
    >>> "skill://olmoearth-review-set/skill-card.md" in uris
    True
    """
    out = [
        SkillResource(
            uri=f"skill://{skill.name}/skill-card.md",
            name=f"{skill.name}-card",
            title=f"{skill.name} skill card",
            path=card_path(skill.name),
        )
        for skill in SKILLS
        if card_path(skill.name).is_file()
    ]
    out += [
        SkillResource(
            uri=f"skill://{package.name}/SKILL.md",
            name=package.name,
            title=f"{package.name} skill",
            path=package.path,
        )
        for package in (loader or SkillLoader()).discover()
        # A package from OLMOEARTH_SKILLS_DIR names itself: only a name that
        # makes a plain URI host (lower-case letters, digits, hyphens) is served.
        if _SKILL_NAME.fullmatch(package.name)
    ]
    return out
