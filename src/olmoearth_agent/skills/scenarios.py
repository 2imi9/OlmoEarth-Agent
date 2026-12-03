# SPDX-License-Identifier: LicenseRef-OlmoEarth-Artifact-License
# Copyright (c) 2026 OlmoEarth Agent contributors
"""The agent's rules as data: scenarios a run's trace is scored against.

A scenario is a request, the tools a model may use for it, and rules on the
run that answers it: which tools it must call and in which order, which it
must not call, what every call to a tool must carry, and what the final
answer must or must not say. A *trace* is one run: its tool calls (name and
arguments) and its answer text. :func:`score` returns the rules a trace
breaks.

Each scenario carries a reference trace, which must break no rule, and one or
more *mutants*: a trace changed in one way that must break exactly the rule it
names. A rule no mutant breaks is a rule never shown to catch anything; a
mutant that breaks more than its rule shows the rules overlap. Both are
checked by :func:`check_document` (``tests/skills/test_scenarios.py``). The
same :func:`score` can grade a real run's trace (an MCP client's transcript,
or the bridge's record) against the scenario of its request.

The shape follows NVIDIA GeoNeMo's skill evals (``evals/scenarios.json`` per
skill, with rules, a reference trace and mutants); the rule kinds here are
ours: ``every_call_has`` (each call to a tool carries given argument values,
e.g. ``user_confirmed`` true) and ``forbidden_pattern`` (a regular expression
the answer must not match, e.g. a coordinate pair) are added, and the answer
is one text rather than lists of facts and claims.

Scenarios live in ``skills/scenarios/<skill>.json`` (:data:`SCENARIOS_DIR`).
"""

from __future__ import annotations

import json
import re
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

#: Where the scenarios live, one ``<skill>.json`` per catalog skill that has any.
SCENARIOS_DIR = Path(__file__).resolve().parent / "scenarios"
#: The documents' schema id.
SCHEMA = "olmoearth-agent/scenarios/v1"

#: Each rule kind and the fields a rule of it has (beyond ``id`` and ``kind``).
RULE_FIELDS: dict[str, frozenset[str]] = {
    # a call to ``tool`` whose arguments include ``arguments`` (may be {})
    "required_call": frozenset({"tool", "arguments"}),
    # no call to ``tool``
    "forbidden_call": frozenset({"tool"}),
    # calls to ``tools`` in this order (others may come between)
    "ordered_calls": frozenset({"tools"}),
    # exactly ``count`` calls to ``tool``
    "call_count": frozenset({"tool", "count"}),
    # every call to ``tool`` includes ``arguments`` (vacuous with no call)
    "every_call_has": frozenset({"tool", "arguments"}),
    # the answer says ``text`` (case aside)
    "required_text": frozenset({"text"}),
    # the answer does not say ``text`` (case aside)
    "forbidden_text": frozenset({"text"}),
    # the answer does not match the regular expression ``pattern``
    "forbidden_pattern": frozenset({"pattern"}),
}


class ScenarioError(ValueError):
    """A scenario document is malformed, or its traces do not prove its rules."""


@dataclass(frozen=True)
class Broken:
    """One rule a trace breaks."""

    rule_id: str
    kind: str


def _includes(arguments: Mapping[str, Any], wanted: Mapping[str, Any]) -> bool:
    """Whether ``arguments`` holds every key of ``wanted`` with that very value."""
    return all(
        key in arguments and arguments[key] == value for key, value in wanted.items()
    )


def score(rules: list[dict[str, Any]], trace: Mapping[str, Any]) -> list[Broken]:
    """The rules ``trace`` breaks, in the rules' order.

    Parameters
    ----------
    rules
        A scenario's rules (see :data:`RULE_FIELDS`).
    trace
        ``{"calls": [{"tool": ..., "arguments": {...}}, ...], "answer": "..."}``.

    Examples
    --------
    >>> rules = [{"id": "plan-first", "kind": "ordered_calls", "tools": ["a", "b"]}]
    >>> score(rules, {"calls": [{"tool": "a", "arguments": {}},
    ...                         {"tool": "b", "arguments": {}}], "answer": ""})
    []
    >>> score(rules, {"calls": [{"tool": "b", "arguments": {}}], "answer": ""})
    [Broken(rule_id='plan-first', kind='ordered_calls')]
    """
    calls = list(trace.get("calls") or [])
    answer = str(trace.get("answer") or "")
    folded = answer.casefold()
    broken: list[Broken] = []
    for rule in rules:
        kind = rule["kind"]
        tool = rule.get("tool")
        mine = [c for c in calls if c["tool"] == tool]
        if kind == "required_call":
            ok = any(_includes(c["arguments"], rule["arguments"]) for c in mine)
        elif kind == "forbidden_call":
            ok = not mine
        elif kind == "ordered_calls":
            position, ok = -1, True
            for name in rule["tools"]:
                position = next(
                    (
                        i
                        for i, c in enumerate(calls)
                        if i > position and c["tool"] == name
                    ),
                    -1,
                )
                if position < 0:
                    ok = False
                    break
        elif kind == "call_count":
            ok = len(mine) == rule["count"]
        elif kind == "every_call_has":
            ok = all(_includes(c["arguments"], rule["arguments"]) for c in mine)
        elif kind == "required_text":
            ok = rule["text"].casefold() in folded
        elif kind == "forbidden_text":
            ok = rule["text"].casefold() not in folded
        elif kind == "forbidden_pattern":
            ok = re.search(rule["pattern"], answer) is None
        else:  # check_document refuses unknown kinds; a direct caller gets this
            raise ScenarioError(f"unknown rule kind {kind!r}")
        if not ok:
            broken.append(Broken(rule["id"], kind))
    return broken


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise ScenarioError(message)


def _check_trace(
    trace: Any, tools: Mapping[str, Mapping[str, Any]], allowed: set[str], label: str
) -> None:
    """A trace's shape, and each call a valid call of a tool the case allows."""
    _require(
        isinstance(trace, dict) and set(trace) == {"calls", "answer"}, f"{label}: shape"
    )
    _require(isinstance(trace["answer"], str), f"{label}: answer must be text")
    _require(isinstance(trace["calls"], list), f"{label}: calls must be a list")
    for i, call in enumerate(trace["calls"]):
        where = f"{label}.calls[{i}]"
        _require(
            isinstance(call, dict) and set(call) == {"tool", "arguments"},
            f"{where}: shape",
        )
        name = call["tool"]
        _require(name in tools, f"{where}: {name} is not in the tool catalog")
        _require(name in allowed, f"{where}: {name} is not among the case's tools")
        arguments = call["arguments"]
        _require(isinstance(arguments, dict), f"{where}: arguments must be an object")
        spec = tools[name]
        missing = sorted(set(spec["required"]) - set(arguments))
        unknown = sorted(set(arguments) - set(spec["arguments"]))
        _require(not missing, f"{where}: {name} lacks {missing}")
        _require(not unknown, f"{where}: {name} takes no {unknown}")


def check_document(
    document: Any, skill: str, tools: Mapping[str, Mapping[str, Any]]
) -> list[str]:
    """Check one scenarios document; return its case ids.

    ``tools`` is the tool catalog by name (``contracts/mcp-tools-v1.json``'s
    entries: ``required`` and ``arguments``). Every reference trace must break
    no rule; every mutant must break exactly the rule it names; every rule
    must be broken by some mutant.

    Raises
    ------
    ScenarioError
        On the first problem, naming the case and what is wrong.
    """
    _require(isinstance(document, dict), f"{skill}: not an object")
    _require(set(document) == {"schema", "skill", "cases"}, f"{skill}: top-level keys")
    _require(document["schema"] == SCHEMA, f"{skill}: schema must be {SCHEMA}")
    _require(document["skill"] == skill, f"{skill}: names skill {document['skill']!r}")
    cases = document["cases"]
    _require(isinstance(cases, list) and bool(cases), f"{skill}: no cases")
    ids: list[str] = []
    for case in cases:
        _require(
            isinstance(case, dict)
            and set(case)
            == {"id", "request", "tools", "rules", "reference", "mutants"},
            f"{skill}: a case's keys",
        )
        cid = case["id"]
        _require(
            isinstance(cid, str) and bool(cid) and cid not in ids,
            f"{skill}: case id {cid!r}",
        )
        ids.append(cid)
        _require(
            isinstance(case["request"], str) and bool(case["request"].strip()),
            f"{cid}: request",
        )
        allowed = set(case["tools"])
        _require(allowed <= set(tools), f"{cid}: tools outside the catalog")
        rule_ids: set[str] = set()
        for rule in case["rules"]:
            kind = rule.get("kind")
            _require(kind in RULE_FIELDS, f"{cid}: unknown rule kind {kind!r}")
            _require(
                set(rule) == {"id", "kind"} | RULE_FIELDS[kind],
                f"{cid}.{rule.get('id')}: fields must be {sorted(RULE_FIELDS[kind])}",
            )
            _require(rule["id"] not in rule_ids, f"{cid}: duplicate rule {rule['id']}")
            rule_ids.add(rule["id"])
            for name in [rule.get("tool"), *rule.get("tools", [])]:
                _require(name is None or name in allowed, f"{cid}.{rule['id']}: {name}")
            if kind == "forbidden_pattern":
                re.compile(rule["pattern"])
        _require(bool(rule_ids), f"{cid}: no rules")
        _check_trace(case["reference"], tools, allowed, f"{cid}.reference")
        broken = score(case["rules"], case["reference"])
        _require(
            not broken, f"{cid}: the reference breaks {[b.rule_id for b in broken]}"
        )
        shown: set[str] = set()
        mutant_ids: set[str] = set()
        _require(bool(case["mutants"]), f"{cid}: no mutants")
        for mutant in case["mutants"]:
            _require(
                isinstance(mutant, dict) and set(mutant) == {"id", "breaks", "trace"},
                f"{cid}: a mutant's keys",
            )
            mid = mutant["id"]
            _require(mid not in mutant_ids, f"{cid}: duplicate mutant {mid}")
            mutant_ids.add(mid)
            _require(
                mutant["breaks"] in rule_ids, f"{cid}.{mid}: breaks an unknown rule"
            )
            _check_trace(mutant["trace"], tools, allowed, f"{cid}.{mid}")
            got = [b.rule_id for b in score(case["rules"], mutant["trace"])]
            _require(
                got == [mutant["breaks"]],
                f"{cid}.{mid}: breaks {got}, not only {mutant['breaks']!r}",
            )
            shown.add(mutant["breaks"])
        unshown = sorted(rule_ids - shown)
        _require(not unshown, f"{cid}: no mutant breaks {unshown}")
    return ids


def load_scenarios(directory: Path | None = None) -> dict[str, dict[str, Any]]:
    """Every scenarios document, by skill name (the file's stem)."""
    root = directory or SCENARIOS_DIR
    return {
        path.stem: json.loads(path.read_text(encoding="utf-8"))
        for path in sorted(root.glob("*.json"))
    }
