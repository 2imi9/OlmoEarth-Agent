# SPDX-License-Identifier: LicenseRef-OlmoEarth-Artifact-License
# Copyright (c) 2026 OlmoEarth Agent contributors
"""Foundational ``olmoearth.*`` tools that wrap the Studio API.

This is the minimal bundle every Studio-calling skill builds on:
context (identity plus a page of projects), project creation, prediction
status. Skills add their own tools (predict, review set, …) as separate bundles
registered alongside these.
"""

from __future__ import annotations

from typing import Any

from olmoearth_agent.llm.types import ToolSpec
from olmoearth_agent.studio.client import studio_context
from olmoearth_agent.tools.annotations import (
    CONFIRM_ARGUMENT,
    CONFIRMS,
    confirm_property,
    require_confirmation,
)
from olmoearth_agent.tools.registry import Capability, RegisteredTool, ToolContext


async def _load_context(args: dict[str, Any], ctx: ToolContext) -> dict[str, Any]:
    """Identity, organization and one page of projects (``limit``/``offset``).

    The client keeps ``limit`` within the 1 to 1000 Studio accepts and
    ``offset`` at 0 or more, so a page the model asks for is never an HTTP 422.
    """
    limit = int(args.get("limit", 50))
    offset = max(0, int(args.get("offset", 0)))
    me = await ctx.studio.users_me()
    env = await ctx.studio.search_projects(limit=limit, offset=offset)
    studio_ctx = studio_context(me, env.records)
    ctx.state.studio_context = studio_ctx
    out: dict[str, Any] = {
        "user_name": studio_ctx.user_name,
        "organization": studio_ctx.organization,
        "projects": [
            {
                "id": r.get("id"),
                "name": r.get("name"),
                "creation_time": r.get("creation_time"),
            }
            for r in env.records
        ],
        "project_count": len(env.records),
        "total": env.total,
    }
    if env.total is not None and offset + len(env.records) < env.total:
        out["next_offset"] = offset + len(env.records)
    return out


#: What olmoearth_create_project writes, as its confirmation names it.
CREATE_WHAT = CONFIRMS["olmoearth_create_project"]


async def _create_project(args: dict[str, Any], ctx: ToolContext) -> dict[str, Any]:
    """Handler for ``olmoearth_create_project``; left out with a read-only key.

    A refusal (HTTP 401/403) raises
    :class:`~olmoearth_agent.studio.client.StudioAccessError`, whose text and
    hint say that nothing was created (``skills.registry.READ_ONLY_ENV`` leaves
    the tool out when the operator declares the key read-only). Without
    ``user_confirmed`` true it refuses before Studio is called.
    """
    require_confirmation(args, CREATE_WHAT)
    record = await ctx.studio.create_project(
        name=args["name"], description=args.get("description", "")
    )
    return {"id": record.get("id"), "name": record.get("name")}


async def _request_aoi(args: dict[str, Any], _ctx: ToolContext) -> dict[str, Any]:
    """Signal the UI to surface the map draw widget; no Studio call.

    Returns a ``needs_aoi`` directive the web UI recognizes (run.js) and
    renders as an interactive "draw the area" prompt. The drawn polygon is
    stored as a Studio area and its ``area_id`` + ``bbox`` arrive on the
    user's next message, so the agent need not ask for coordinates in text.
    """
    return {
        "needs_aoi": True,
        "purpose": str(args.get("purpose", "")).strip(),
        "suggested_name": str(args.get("suggested_name", "")).strip(),
    }


async def _get_prediction(args: dict[str, Any], ctx: ToolContext) -> dict[str, Any]:
    record = await ctx.studio.get_prediction(args["prediction_id"])
    return {
        "id": record.get("id"),
        "status": record.get("status"),
        "model_id": record.get("model_id"),
    }


def build_studio_tools() -> list[RegisteredTool]:
    """Return the foundational ``olmoearth.*`` tool bundle.

    Handlers read the :class:`StudioClient` from the per-call
    :class:`ToolContext`, so one bundle works for any authenticated user.
    """
    return [
        RegisteredTool(
            spec=ToolSpec(
                name="olmoearth_load_context",
                description=(
                    "Load the user's active OlmoEarth Studio context: "
                    "identity, organization, and a page of projects (id, "
                    "name, creation_time) with the total count. Call this "
                    "first to discover what projects already exist; page with "
                    "offset (next_offset) when total exceeds the page. Read-only."
                ),
                parameters={
                    "type": "object",
                    "properties": {
                        "limit": {"type": "integer", "default": 50},
                        "offset": {"type": "integer", "default": 0},
                    },
                    "required": [],
                },
            ),
            handler=_load_context,
            capability=Capability(
                does="the user's identity, organization and a page of Studio projects"
            ),
        ),
        RegisteredTool(
            spec=ToolSpec(
                name="olmoearth_create_project",
                description=(
                    "Create a new OlmoEarth Studio project. Returns the new "
                    "project's id and name. Use only after confirming a "
                    "project with the same name does not already exist."
                ),
                parameters={
                    "type": "object",
                    "properties": {
                        "name": {"type": "string"},
                        "description": {"type": "string"},
                        CONFIRM_ARGUMENT: confirm_property(CREATE_WHAT),
                    },
                    "required": ["name", "description", CONFIRM_ARGUMENT],
                },
            ),
            handler=_create_project,
            capability=Capability(
                does="create a Studio project",
                needs=("user_confirmed true, after the user's yes",),
            ),
        ),
        RegisteredTool(
            spec=ToolSpec(
                name="olmoearth_request_aoi",
                description=(
                    "Ask the user to DRAW an area of interest (AOI) on a map "
                    "in the chat. Call this when a task needs a geographic "
                    "area and none was provided (no area_id, bbox, or polygon "
                    "in the brief). The user draws a rectangle or polygon; it "
                    "is stored as a Studio area, and its area_id + bbox arrive "
                    "with their next message. Prefer this over asking the user "
                    "to type coordinates or a bbox. After calling it, stop and "
                    "tell the user to draw the area on the map."
                ),
                parameters={
                    "type": "object",
                    "properties": {
                        "purpose": {
                            "type": "string",
                            "description": "What the AOI is for (e.g. 'change "
                            "detection over 2023-2024').",
                        },
                        "suggested_name": {
                            "type": "string",
                            "description": "Optional default name for the area.",
                        },
                    },
                    "required": [],
                },
            ),
            handler=_request_aoi,
            capability=Capability(
                does="ask the user to draw an area on a map in the web UI; its "
                "area_id comes with their next message"
            ),
        ),
        RegisteredTool(
            spec=ToolSpec(
                name="olmoearth_get_prediction",
                description=(
                    "Fetch the status of one prediction by id. Returns id, "
                    "status (pending/running/completed/failed/cancelled), and "
                    "model_id."
                ),
                parameters={
                    "type": "object",
                    "properties": {"prediction_id": {"type": "string"}},
                    "required": ["prediction_id"],
                },
            ),
            handler=_get_prediction,
            capability=Capability(does="a prediction's status and model_id"),
        ),
    ]
