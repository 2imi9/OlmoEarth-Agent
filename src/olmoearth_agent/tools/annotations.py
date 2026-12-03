# SPDX-License-Identifier: LicenseRef-OlmoEarth-Artifact-License
# Copyright (c) 2026 OlmoEarth Agent contributors
"""What each MCP tool does to the world, as MCP tool annotations.

An MCP client reads a tool's annotations to decide how to treat a call: a
read-only tool can run without asking, a write is shown to the user first.
Without them, the protocol's defaults say the worst of every tool: it may
write, delete, repeat badly and reach outside the computer.

Each tool is one :class:`Effect`: whether it changes anything (Studio, or a
file on this computer), whether it removes something, whether the same call
twice is the same as once, and whether it reaches Studio or the network. A
tool with no entry gets no annotations (``tests/mcp_app/test_annotations.py``
fails on one, so a new tool must be named here).

A sheet tool writes even when it only shows the sheet: its first read leaves
a lock file and a secret beside the sheet (``mcp_app.sheet``). Two writes are
not counted as a tool's effect: a result too long for the chat, which the
server keeps in ``tool_results/`` whatever the tool, and what the user does
on a page a tool opened (the sign-in page checks a key with Studio and saves
it when the user submits it).

Borrowed from NVIDIA GeoNeMo's MCP server, which gives every tool one of a
few fixed annotation sets (``core/mcp/src/geonemo/mcp/server.py``).
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Effect:
    """One tool's effect on the world, in the four MCP annotation hints.

    Attributes
    ----------
    read_only
        The tool changes nothing: no Studio object, no file on this computer.
    destructive
        The tool removes or overwrites something the user had (meaningful only
        for a tool that is not read-only).
    idempotent
        The same call twice leaves the world as one call does.
    open_world
        The tool reaches Studio or the network (pictures, map links), not only
        files on this computer.
    """

    read_only: bool
    destructive: bool
    idempotent: bool
    open_world: bool

    def hints(self) -> dict[str, bool]:
        """The MCP ``ToolAnnotations`` fields, by their protocol names."""
        return {
            "readOnlyHint": self.read_only,
            "destructiveHint": self.destructive,
            "idempotentHint": self.idempotent,
            "openWorldHint": self.open_world,
        }


#: Reads Studio (or the network) and changes nothing.
READS_STUDIO = Effect(
    read_only=True, destructive=False, idempotent=True, open_world=True
)
#: Works on this computer only and changes nothing.
READS_LOCAL = Effect(
    read_only=True, destructive=False, idempotent=True, open_world=False
)
#: Creates an object in Studio; a second call creates a second one.
WRITES_STUDIO = Effect(
    read_only=False, destructive=False, idempotent=False, open_world=True
)
#: Writes its own files on this computer (a plan, labels, scores, a certificate).
WRITES_LOCAL = Effect(
    read_only=False, destructive=False, idempotent=True, open_world=False
)
#: Reads Studio and writes its own files on this computer from what it read.
READS_STUDIO_WRITES_LOCAL = Effect(
    read_only=False, destructive=False, idempotent=True, open_world=True
)
#: Removes something the user had on this computer (the saved key, kept
#: Studio copies, a saved yes).
REMOVES_LOCAL = Effect(
    read_only=False, destructive=True, idempotent=True, open_world=False
)
#: Replaces work the user made on this computer (a sheet's answers).
OVERWRITES_LOCAL = Effect(
    read_only=False, destructive=True, idempotent=True, open_world=False
)

#: Every tool the MCP server lists, by name.
EFFECTS: dict[str, Effect] = {
    # The agent's tools (skills.registry.build_default_registry).
    "olmoearth_load_context": READS_STUDIO,
    "olmoearth_create_project": WRITES_STUDIO,
    "olmoearth_request_aoi": READS_LOCAL,
    "olmoearth_get_prediction": READS_STUDIO,
    "olmoearth_studio_label_inventory": READS_STUDIO,
    "olmoearth_search_predictions": READS_STUDIO,
    "olmoearth_submit_prediction": WRITES_STUDIO,
    "olmoearth_fetch_results": READS_STUDIO,
    "olmoearth_get_prediction_result": READS_STUDIO,
    "olmoearth_pixel_value": READS_STUDIO,
    "olmoearth_compare_results": READS_STUDIO,
    "olmoearth_review_set": WRITES_LOCAL,
    "olmoearth_review_set_from_result": READS_STUDIO_WRITES_LOCAL,
    "olmoearth_compare_review": WRITES_LOCAL,
    "olmoearth_review_budget_ceiling": READS_LOCAL,
    "olmoearth_scores_from_file": WRITES_LOCAL,
    "olmoearth_scores_from_studio": READS_STUDIO_WRITES_LOCAL,
    "olmoearth_plan_label_sample": READS_STUDIO_WRITES_LOCAL,
    "olmoearth_estimate_map_error": WRITES_LOCAL,
    "olmoearth_certify_zone": WRITES_LOCAL,
    "olmoearth_write_certificate": WRITES_LOCAL,
    "olmoearth_verify_certificate": READS_LOCAL,
    "olmoearth_case_narrative": READS_LOCAL,
    "olmoearth_provenance_summary": READS_LOCAL,
    "olmoearth_load_skill": READS_LOCAL,
    # The app's own tools for the model (mcp_app.server.OWN_TOOLS).
    "olmoearth_sign_in": READS_STUDIO,
    "olmoearth_label_sheet": WRITES_LOCAL,
    "olmoearth_start": READS_STUDIO,
    "olmoearth_check_map": READS_STUDIO_WRITES_LOCAL,
    "olmoearth_new_task": REMOVES_LOCAL,
    # The panels' tools (mcp_app.server.APP_TOOLS).
    "olmoearth_app_status": READS_STUDIO,
    "olmoearth_app_begin_sign_in": READS_LOCAL,
    "olmoearth_app_sign_out": REMOVES_LOCAL,
    "olmoearth_app_projects": READS_STUDIO,
    "olmoearth_app_project_glyphs": READS_STUDIO,
    "olmoearth_app_project_items": READS_STUDIO,
    "olmoearth_app_results": READS_STUDIO,
    "olmoearth_app_area": READS_STUDIO,
    "olmoearth_app_save_area": WRITES_STUDIO,
    "olmoearth_app_sheet": WRITES_LOCAL,
    "olmoearth_app_sheet_progress": WRITES_LOCAL,
    "olmoearth_app_plan_figure": WRITES_LOCAL,
    "olmoearth_app_sheets_in_progress": READS_LOCAL,
    "olmoearth_app_save_labels": OVERWRITES_LOCAL,
    "olmoearth_app_window_image": READS_STUDIO_WRITES_LOCAL,
    "olmoearth_app_review_image": READS_STUDIO_WRITES_LOCAL,
    "olmoearth_app_window_link": WRITES_LOCAL,
    "olmoearth_app_imagery": REMOVES_LOCAL,
    "olmoearth_app_settings": READS_LOCAL,
    "olmoearth_app_setting": REMOVES_LOCAL,
    "olmoearth_app_check_draw": WRITES_LOCAL,
    "olmoearth_app_check_status": READS_LOCAL,
    "olmoearth_app_host_report": READS_LOCAL,
    "olmoearth_app_review_link": READS_LOCAL,
    "olmoearth_app_review_csv": WRITES_LOCAL,
    "olmoearth_app_export_labels": WRITES_LOCAL,
}


def annotations_for(name: str) -> dict[str, bool] | None:
    """The MCP annotation hints of the tool called ``name``, or ``None`` if unnamed.

    Examples
    --------
    >>> annotations_for("olmoearth_create_project")["readOnlyHint"]
    False
    >>> annotations_for("olmoearth_load_context")["readOnlyHint"]
    True
    """
    effect = EFFECTS.get(name)
    return None if effect is None else effect.hints()


#: The argument every agent tool that writes to Studio requires. The model
#: sets it true only after the user's yes to that very write; any other value
#: and the tool refuses before Studio is called. A second gate beside the
#: tool's description, after NVIDIA GeoNeMo's ``publication_requested``.
CONFIRM_ARGUMENT = "user_confirmed"


def confirm_property(what: str) -> dict[str, str]:
    """The JSON-Schema property of :data:`CONFIRM_ARGUMENT` for a write of ``what``."""
    return {
        "type": "boolean",
        "description": (
            f"true only once the user has said yes, in this conversation, to {what}. "
            "Anything else and nothing is written."
        ),
    }


#: What each agent tool that writes to Studio writes, as its confirmation names
#: it. The registry refuses a call of one of these whose
#: :data:`CONFIRM_ARGUMENT` is not exactly true before it checks the other
#: arguments, so a call that leaves the argument out is told to ask the user,
#: not to add the argument and call again.
CONFIRMS: dict[str, str] = {
    "olmoearth_create_project": "creating this Studio project, by its name",
    "olmoearth_submit_prediction": (
        "running this model over this area and these dates on the account's credit"
    ),
}


def confirmation_refusal(what: str) -> str:
    """The refusal text of a Studio write of ``what`` made without the user's yes."""
    return (
        f"nothing was written: {CONFIRM_ARGUMENT} is not true. Tell the user exactly "
        f"what this writes ({what}), wait for their yes, then call again with "
        f"{CONFIRM_ARGUMENT} true."
    )


def require_confirmation(args: dict[str, object], what: str) -> None:
    """Refuse the write of ``what`` unless the call says the user said yes.

    Raises
    ------
    ValueError
        A refusal (:func:`~olmoearth_agent.tools.statistical_rules.refusal`)
        unless ``args[CONFIRM_ARGUMENT]`` is exactly ``True``.

    Examples
    --------
    >>> require_confirmation({"user_confirmed": True}, "creating the project")
    >>> require_confirmation({"user_confirmed": "yes"}, "creating the project")
    Traceback (most recent call last):
    ...
    ValueError: nothing was written: user_confirmed is not true. Tell the user ...
    """
    if args.get(CONFIRM_ARGUMENT) is True:
        return
    from olmoearth_agent.tools.statistical_rules import refusal

    raise refusal(confirmation_refusal(what))
