# SPDX-License-Identifier: LicenseRef-OlmoEarth-Artifact-License
# Copyright (c) 2026 OlmoEarth Agent contributors
"""A graded sheet's result as a finding: a small Markdown record kept beside it.

When an estimate grades a plan's label sheet and its result card offers the
export of the labels, the server also writes ``<stem>_finding.md`` next to the
sheet (:func:`write_finding`), and the export hands it over with the CSV and
the GeoJSON. The record says what was found, from what, and within which
limits, so the number can be traced after the chat is gone:

- YAML front matter: the record's format, an id, the Studio result and field
  the plan sampled, the design and its seed, the labels counted, the error
  rate and each interval as the estimate named them, the files it rests on
  (names only), the tools' versions, when it was written, and the SHA-256 of
  the rest of the record (:func:`verify`);
- three sections: Finding, Evidence, Limitations.

Every number is the estimate's own; nothing is computed here. The record holds
ids and numbers only: never a place, a coordinate or a person's id, and file
names without their folders.

The shape follows NVIDIA GeoNeMo's knowledge-base artifacts (front matter,
then Finding / Evidence / Limitations, with a content hash).
"""

from __future__ import annotations

import hashlib
import importlib.metadata
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from olmoearth_agent import __version__
from olmoearth_agent.tools.statistical_rules import percent

#: The record's suffix after the sheet's stem.
FINDING_SUFFIX = "_finding.md"
#: The record's format id.
FORMAT = "olmoearth-agent/finding@1"
#: The front matter line that holds the hash; it is left out of what is hashed.
_HASH_KEY = "content_sha256"


def _scalar(value: Any) -> str:
    """One YAML scalar: JSON's spelling, which YAML reads the same."""
    return json.dumps(value, ensure_ascii=False)


def _version(dist: str) -> str | None:
    try:
        return importlib.metadata.version(dist)
    except importlib.metadata.PackageNotFoundError:
        return None


def _hash(text: str) -> str:
    """SHA-256 of a record with its hash line taken out."""
    kept = "".join(
        line
        for line in text.splitlines(keepends=True)
        if not line.startswith(f"{_HASH_KEY}:")
    )
    return hashlib.sha256(kept.encode("utf-8")).hexdigest()


def render_finding(
    result: dict[str, Any],
    design: dict[str, Any] | None,
    *,
    sheet_name: str,
    version: str | None = None,
    created_at: datetime | None = None,
    part: str | None = None,
    part_hedge: str | None = None,
) -> str:
    """The finding of one ok estimate (``result``: the estimate tool's result).

    ``design`` is the plan's design (its ``population.source`` names the
    result sampled); ``sheet_name`` the sheet's file name; ``version`` the
    sheet version graded; ``part`` the part of its map the sheet is, as the
    result card names it, or ``None`` for a whole map; ``part_hedge`` the
    card's sentence when which part it is cannot be told (the record then
    says so too, and ``part_known: false``).

    With windows that could not be judged the estimate gives no single rate
    but a range (``estimate_range``: every one counted right, then wrong),
    and the record gives that range, as the result card does.

    Examples
    --------
    >>> text = render_finding(
    ...     {"n_labelled": 100, "plan_design": "random", "seed": 7,
    ...      "intervals": [{"interval": "valid", "estimate": 0.12, "low": 0.07,
    ...                     "high": 0.19, "method": "betting"}]},
    ...     None, sheet_name="plan_to_label.csv",
    ...     created_at=datetime(2026, 12, 2, tzinfo=UTC))
    >>> "is estimated to be wrong on 12.0% of" in text and verify(text)
    True
    """
    when = (created_at or datetime.now(UTC)).astimezone(UTC)
    source = ((design or {}).get("population") or {}).get("source") or {}
    if not isinstance(source, dict):
        source = {}
    intervals = [i for i in result.get("intervals") or [] if isinstance(i, dict)]
    valid = next((i for i in intervals if i.get("interval") == "valid"), None)
    if valid is None:
        valid = result.get("valid_interval") or {}
    n = result.get("n_labelled")
    unjudged = result.get("n_unjudged") or 0
    rate = valid.get("estimate")
    span = valid.get("estimate_range")
    if not (isinstance(span, list) and len(span) == 2 and None not in span):
        span = None
    # As the result card: with Cannot tell, or no point, the rate is a range.
    ranged = span is not None and (rate is None or bool(unjudged))
    if ranged:
        rate = None
    part = part if isinstance(part, str) and part else None
    if part is None:
        subject = "The map"
    elif part.lower().endswith(" part"):
        subject = f"The {part} of the map"
    else:
        subject = f"{part} of the map"
    stem = sheet_name.removesuffix("_to_label.csv")
    seed_text = f"{result.get('seed')}|{version}|{sheet_name}"
    finding_id = "f-" + hashlib.sha256(seed_text.encode("utf-8")).hexdigest()[:16]

    front: list[tuple[str, Any]] = [
        ("format", FORMAT),
        ("finding_id", finding_id),
        ("kind", "map-error-rate"),
        ("result_id", source.get("result_id")),
        ("property_name", source.get("property_name")),
        ("design", result.get("plan_design")),
        ("seed", result.get("seed")),
        ("n_labelled", n),
        ("n_unjudged", unjudged),
        ("part", part),
        ("part_known", False if part is None and part_hedge else None),
        ("error_rate", rate),
        ("error_rate_range", span if ranged else None),
    ]
    lines = ["---"]
    lines += [f"{key}: {_scalar(value)}" for key, value in front if value is not None]
    lines.append("intervals:")
    for entry in intervals:
        lines.append(f"  - interval: {_scalar(entry.get('interval'))}")
        for key in ("estimate", "estimate_range", "low", "high", "method"):
            if entry.get(key) is not None:
                lines.append(f"    {key}: {_scalar(entry.get(key))}")
    lines.append("evidence:")
    for name in (sheet_name, f"{stem}.json", f"{stem}_labels_export.csv"):
        lines.append(f"  - {_scalar(name)}")
    if version:
        lines.append(f"sheet_version: {_scalar(version)}")
    lines.append(f"olmoearth_agent: {_scalar(__version__)}")
    inferencex = _version("olmoearth-inferencex")
    if inferencex:
        lines.append(f"olmoearth_inferencex: {_scalar(inferencex)}")
    lines.append(f"created_at: {_scalar(when.isoformat().replace('+00:00', 'Z'))}")
    lines.append(f"{_HASH_KEY}: PENDING")
    lines.append("---")

    title = "the map" if part is None else subject[0].lower() + subject[1:]
    body = ["", f"# How wrong {title} is, from {n} labels", "", "## Finding", ""]
    drawn = f"by {n} labels on a sample drawn by the {result.get('plan_design') or 'plan'}'s design"
    if ranged and span is not None:
        if unjudged:
            body.append(
                f"{subject} is estimated to be wrong on {percent(span[0])} of its "
                f"windows, or {percent(span[1])} if the {unjudged} that could not "
                f"be judged were wrong, {drawn}."
            )
        else:
            body.append(
                f"{subject} is estimated to be wrong on between {percent(span[0])} "
                f"and {percent(span[1])} of its windows, {drawn}."
            )
    else:
        body.append(
            f"{subject} is estimated to be wrong on {percent(rate)} of its windows, "
            f"{drawn}."
        )
    if part is not None:
        body.append(
            f"This is the rate of {part} alone, one part of a map checked in parts."
        )
    elif part_hedge:
        body.append(part_hedge)
    for entry in intervals:
        which = (
            "valid at every sample size"
            if entry.get("interval") == "valid"
            else "the design's own interval"
        )
        body.append(
            f"- {which}: {percent(entry.get('low'))} to {percent(entry.get('high'))}"
            + (f" ({entry['method']})" if entry.get("method") else "")
        )
    body += ["", "## Evidence", ""]
    body.append(f"- The label sheet `{sheet_name}` and its plan `{stem}.json`.")
    body.append(f"- The exported labels `{stem}_labels_export.csv` and `.geojson`.")
    if result.get("seed") is not None:
        body.append(
            f"- The plan's seed {result['seed']}: the same plan draws the same windows."
        )
    if source.get("result_id"):
        body.append(f"- The Studio result `{source['result_id']}`.")
    body += ["", "## Limitations", ""]
    body.append(
        "- The rate holds for the windows the plan drew from, as the map was then."
    )
    body.append(
        "- The intervals take the labels as right; a wrong label is not counted."
    )
    if unjudged:
        body.append(
            f"- {unjudged} of {n} windows could not be judged: each interval counts them "
            "right at its lower end and wrong at its upper."
        )
    text = "\n".join(lines + body) + "\n"
    return text.replace(f"{_HASH_KEY}: PENDING", f"{_HASH_KEY}: {_hash(text)}")


def verify(text: str) -> bool:
    """Whether a finding's ``content_sha256`` matches the rest of its text."""
    for line in text.splitlines():
        if line.startswith(f"{_HASH_KEY}:"):
            return line.split(":", 1)[1].strip() == _hash(text)
    return False


def finding_path(real: Path, sheet_suffix: str) -> Path:
    """Where a resolved sheet's finding is: ``<stem>_finding.md`` beside it."""
    return real.with_name(real.name[: -len(sheet_suffix)] + FINDING_SUFFIX)
