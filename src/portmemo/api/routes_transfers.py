"""Transfer, handoff and token endpoints."""

from __future__ import annotations

from typing import Any, Literal

from fastapi import APIRouter, Request, Response
from fastapi.responses import JSONResponse

from portmemo.api.schemas import BuildTransferRequest, ParseRequest, RenameRequest
from portmemo.application import tokens, transfers
from portmemo.application.context import AppContext
from portmemo.core.errors import NotFoundError
from portmemo.core.models import TokenCreate
from portmemo.core.packs import PackRequest as PackRequestModel

router = APIRouter(prefix="/api", tags=["transfers"])


def _ctx(request: Request) -> AppContext:
    return request.app.state.ctx


@router.post("/transfers/parse")
def parse_transfer(body: ParseRequest, request: Request) -> dict[str, Any]:
    return transfers.parse_preview(_ctx(request), body.raw_markdown, body.assistant)


@router.post("/transfers", status_code=201)
def create_transfer(body: BuildTransferRequest, request: Request) -> dict[str, Any]:
    return transfers.build_transfer(
        _ctx(request),
        raw_markdown=body.raw_markdown,
        source_assistant=body.source_assistant,
        accepted=body.accepted,
        handoff=body.handoff,
        title=body.title,
    )


@router.get("/transfers")
def list_transfers(request: Request, status: str | None = None, q: str = "") -> dict[str, Any]:
    items = transfers.list_transfers(_ctx(request), status=status, q=q)
    return {"transfers": items, "total": len(items)}


@router.delete("/transfers")
def clear_transfers(request: Request) -> dict[str, Any]:
    return transfers.clear_transfers(_ctx(request))


@router.get("/transfers/{transfer_id}")
def get_transfer(transfer_id: str, request: Request) -> dict[str, Any]:
    ctx = _ctx(request)
    payload = transfers.get_transfer(ctx, transfer_id)
    with ctx.workspace.session() as session:
        titles = {transfer_id: payload["title"]}
        payload["tokens"] = [
            tokens.public_token(t, titles.get(t.transfer_id))
            for t in session.state.tokens
            if t.transfer_id == transfer_id
        ]
    return payload


@router.patch("/transfers/{transfer_id}")
def rename_transfer(transfer_id: str, body: RenameRequest, request: Request) -> dict[str, Any]:
    return transfers.rename_transfer(_ctx(request), transfer_id, body.title)


@router.delete("/transfers/{transfer_id}")
def delete_transfer(transfer_id: str, request: Request) -> dict[str, Any]:
    return transfers.delete_transfer(_ctx(request), transfer_id)


@router.post("/transfers/{transfer_id}/handoffs/preview")
def preview_handoff(transfer_id: str, body: PackRequestModel, request: Request) -> dict[str, Any]:
    return transfers.preview_handoff(_ctx(request), transfer_id, body)


@router.post("/transfers/{transfer_id}/handoffs", status_code=201)
def create_handoff(transfer_id: str, body: PackRequestModel, request: Request) -> dict[str, Any]:
    return transfers.create_handoff(_ctx(request), transfer_id, body)


@router.delete("/transfers/{transfer_id}/handoffs/{pack_id}")
def delete_handoff(transfer_id: str, pack_id: str, request: Request) -> dict[str, Any]:
    return transfers.delete_handoff(_ctx(request), transfer_id, pack_id)


@router.get("/transfers/{transfer_id}/handoffs/{pack_id}/download")
def download_handoff(
    transfer_id: str,
    pack_id: str,
    request: Request,
    format: Literal["md", "json"] = "md",
) -> Response:
    ctx = _ctx(request)
    with ctx.workspace.session() as session:
        transfer = session.state.transfers.get(transfer_id)
        if transfer is None:
            raise NotFoundError("Transfer not found.")
        pack = next((p for p in transfer.packs if p.id == pack_id), None)
        if pack is None:
            raise NotFoundError("Handoff not found.")
        filename, media, body = transfers.pack_download_payload(pack, format)
        session.add_audit("handoff.downloaded", "local-user", {"transfer_id": transfer_id, "pack_id": pack_id, "format": format})
    return Response(
        content=body,
        media_type=media,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/connectors/jiuwenswarm/read")
def read_jiuwenswarm(request: Request) -> dict[str, Any]:
    from portmemo.core.errors import DomainValidationError

    try:
        return transfers.read_jiuwenswarm_source_view(_ctx(request))
    except FileNotFoundError as exc:
        raise DomainValidationError(str(exc), code="jiuwenswarm_not_found") from exc


@router.get("/transfers/{transfer_id}/handoffs/{pack_id}/export/{target}")
def export_handoff_target(transfer_id: str, pack_id: str, target: str, request: Request) -> Response:
    filename, media, body = transfers.export_handoff_to_target(_ctx(request), transfer_id, pack_id, target)
    return Response(content=body, media_type=media, headers={"Content-Disposition": f'attachment; filename="{filename}"'})


@router.post("/transfers/{transfer_id}/handoffs/{pack_id}/deliver/jiuwenswarm")
def deliver_jiuwenswarm(transfer_id: str, pack_id: str, request: Request) -> dict[str, Any]:
    return transfers.deliver_handoff_to_jiuwenswarm(_ctx(request), transfer_id, pack_id)


@router.get("/transfers/{transfer_id}/integrate/digitalmate")
def integrate_digitalmate(transfer_id: str, request: Request) -> dict[str, Any]:
    """Return the simulated DigitalMate memory sheet populated from this real import."""
    from portmemo.connectors.digitalmate import build_digitalmate_memory
    from portmemo.core.errors import NotFoundError

    ctx = _ctx(request)
    with ctx.workspace.session() as session:
        transfer = session.state.transfers.get(transfer_id)
        if transfer is None:
            raise NotFoundError("Transfer not found.")
        return build_digitalmate_memory(transfer)


@router.post("/transfers/{transfer_id}/handoffs/{pack_id}/ai-polish")
def polish_handoff(transfer_id: str, pack_id: str, request: Request) -> dict[str, Any]:
    from portmemo.application import ai_endpoint

    return ai_endpoint.polish_handoff(_ctx(request), transfer_id, pack_id)


@router.get("/tokens")
def list_tokens(request: Request) -> dict[str, Any]:
    return {"tokens": tokens.list_tokens(_ctx(request))}


@router.post("/tokens", status_code=201)
def create_token(body: TokenCreate, request: Request) -> JSONResponse:
    result = tokens.create_token(_ctx(request), body)
    return JSONResponse(status_code=201, content=result)


@router.delete("/tokens/{token_id}")
def revoke_token(token_id: str, request: Request) -> dict[str, Any]:
    return tokens.revoke_token(_ctx(request), token_id)
