"""System, onboarding, prompts, audit, settings, export/import and encrypted backup endpoints."""

from __future__ import annotations

from typing import Any, Literal

from fastapi import APIRouter, Body, Query, Request, Response
from fastapi.responses import JSONResponse

from portmemo.api.schemas import BackupRequest, OnboardingRequest, RestoreRequest
from portmemo.application import ai_endpoint, audit, backup, export, onboarding
from portmemo.application.context import AppContext
from portmemo.core.prompts import PROMPT_KITS
from portmemo.version import __version__

router = APIRouter(prefix="/api", tags=["system"])


def _ctx(request: Request) -> AppContext:
    return request.app.state.ctx


@router.get("/health")
def health() -> dict[str, Any]:
    return {"ok": True, "app": "portmemo", "version": __version__}


@router.get("/status")
def status(request: Request) -> dict[str, Any]:
    return onboarding.app_status(_ctx(request))


@router.post("/onboarding")
def start_onboarding(body: OnboardingRequest, request: Request) -> dict[str, Any]:
    return onboarding.initialize(_ctx(request), demo=body.demo)


@router.post("/reindex")
def reindex(request: Request) -> dict[str, Any]:
    return _ctx(request).workspace.reindex()


@router.get("/prompts")
def prompts() -> dict[str, Any]:
    return {
        "prompts": [
            {"key": k.key, "label": k.label, "assistant": k.assistant, "description": k.description, "filename": k.filename, "text": k.text}
            for k in PROMPT_KITS
        ]
    }


@router.get("/connections/info")
def connections_info(request: Request) -> dict[str, Any]:
    ctx = _ctx(request)
    return {
        "mcp_path": "/mcp",
        "mcp_url": f"http://{ctx.settings.host}:{ctx.settings.port}/mcp",
        "stdio_command": "portmemo mcp --stdio",
        "tools": [
            {"name": "get_context", "description": "Build a fresh handoff context pack from this token's transfer session."},
            {"name": "search_items", "description": "Search the curated items of this token's transfer session."},
        ],
        "note": "MCP tokens are read-only and bound to one built transfer session. Private items are never returned; sensitive items require the token's sensitive grant.",
    }


@router.get("/audit")
def list_audit(
    request: Request,
    event_type: str | None = Query(default=None),
    actor: str | None = Query(default=None),
    limit: int = Query(default=200, ge=1, le=1000),
    offset: int = Query(default=0, ge=0),
) -> dict[str, Any]:
    return audit.list_events(_ctx(request), event_type=event_type, actor=actor, limit=limit, offset=offset)


@router.get("/settings")
def get_settings(request: Request) -> dict[str, Any]:
    return ai_endpoint.get_settings(_ctx(request))


@router.patch("/settings")
def patch_settings(request: Request, payload: dict[str, Any] = Body(...)) -> dict[str, Any]:
    return ai_endpoint.update_settings(_ctx(request), payload)


@router.post("/settings/ai/test")
def test_ai(request: Request) -> dict[str, Any]:
    return ai_endpoint.test_ai_endpoint(_ctx(request))


@router.get("/export")
def export_data(
    request: Request,
    format: Literal["json", "markdown", "md"] = "json",
    transfer_id: str | None = None,
) -> Response:
    filename, media, body = export.export_transfers(_ctx(request), format, transfer_id=transfer_id)
    return Response(content=body, media_type=media, headers={"Content-Disposition": f'attachment; filename="{filename}"'})


@router.post("/import")
def import_data(request: Request, payload: dict[str, Any] = Body(...)) -> dict[str, Any]:
    return export.import_transfers(_ctx(request), payload)


@router.post("/backup/encrypted")
def create_backup(body: BackupRequest, request: Request) -> Response:
    filename, media, text = backup.create_backup(_ctx(request), body.password)
    return Response(content=text, media_type=media, headers={"Content-Disposition": f'attachment; filename="{filename}"'})


@router.post("/restore/encrypted")
def restore_backup(body: RestoreRequest, request: Request) -> dict[str, Any]:
    return backup.restore_backup(_ctx(request), body.envelope, body.password, confirm=body.confirm)


__all__ = ["JSONResponse", "router"]
