"""Export/import of transfer sessions (JSON) and readable Markdown export of one transfer."""

from __future__ import annotations

import json
from typing import Any

from portmemo.application.context import AppContext, ensure_initialized
from portmemo.core.errors import DomainValidationError
from portmemo.core.models import Transfer
from portmemo.core.secrets import redact
from portmemo.version import EXPORT_FORMAT, SCHEMA_VERSION


def export_transfers(ctx: AppContext, fmt: str = "json", *, transfer_id: str | None = None, actor: str = "local-user") -> tuple[str, str, str]:
    if fmt not in ("json", "markdown", "md"):
        raise DomainValidationError("format must be json or markdown.")
    with ctx.workspace.session() as session:
        state = session.state
        transfers = sorted(state.transfers.values(), key=lambda t: (t.created_at, t.id))
        if transfer_id is not None:
            transfers = [t for t in transfers if t.id == transfer_id]
            if not transfers:
                from portmemo.core.errors import NotFoundError

                raise NotFoundError("Transfer not found.")
        exported_at = ctx.now_iso()
        if fmt == "json":
            body_obj = {
                "format": EXPORT_FORMAT,
                "kind": "portmemo-transfers",
                "version": SCHEMA_VERSION,
                "exported_at": exported_at,
                "transfers": [t.model_dump(mode="json") for t in transfers],
            }
            filename = "portmemo-transfers.json"
            media = "application/json; charset=utf-8"
            body = json.dumps(body_obj, ensure_ascii=False, indent=2) + "\n"
        else:
            lines = ["# Portmemo transfer export", "", f"Exported: {exported_at}", "", "Portmemo is a transfer wizard, not a memory vault. These are working copies.", ""]
            for transfer in transfers:
                lines.extend([f"## {transfer.title}", "", f"Source: {transfer.source_assistant.value} · Created: {transfer.created_at} · Items: {len(transfer.items)} · Handoffs: {len(transfer.packs)}", ""])
                for item in transfer.items:
                    lines.append(f"- **{item.subject}:** {item.statement} _({item.scope}, {item.sensitivity.value}, {item.kind.value})_")
                lines.append("")
                for pack in transfer.packs:
                    lines.extend([f"### Handoff → {pack.destination.value} · {pack.purpose} · {pack.pack_type.value}", "", f"~{pack.estimated_tokens} tokens · saved {pack.generated_at}", "", "````markdown", pack.content.rstrip("\n"), "````", ""])
                lines.extend(["### Pasted snapshot", "", "````markdown", transfer.raw_markdown.rstrip("\n"), "````", ""])
            filename, media, body = "portmemo-transfers.md", "text/markdown; charset=utf-8", "\n".join(lines).rstrip() + "\n"
        session.add_audit("export.created", actor, {"format": "json" if fmt == "json" else "markdown", "transfers": len(transfers), "single_transfer": transfer_id is not None})
    return filename, media, body


def import_transfers(ctx: AppContext, payload: dict[str, Any], *, actor: str = "local-user") -> dict[str, Any]:
    """Merge exported transfer sessions. Existing IDs are skipped; secrets are redacted; tokens never imported."""
    if not isinstance(payload, dict) or payload.get("format") != EXPORT_FORMAT or payload.get("kind") != "portmemo-transfers":
        raise DomainValidationError("Not a Portmemo transfer export.")
    if payload.get("version") != SCHEMA_VERSION:
        raise DomainValidationError("Unsupported export version.")
    raw = payload.get("transfers")
    if not isinstance(raw, list) or len(raw) > 5000:
        raise DomainValidationError("Export must contain a transfers list.")
    incoming: list[Transfer] = []
    for item in raw:
        try:
            incoming.append(Transfer.model_validate(item))
        except Exception as exc:  # noqa: BLE001
            raise DomainValidationError("Export contains an invalid transfer.", details={"reason": str(exc).splitlines()[0][:200]}) from exc
    with ctx.workspace.session() as session:
        state = session.state
        ensure_initialized(state.profile)
        added = conflicts = redactions = 0
        for transfer in incoming:
            if transfer.id in state.transfers:
                conflicts += 1
                continue
            raw_md, findings = redact(transfer.raw_markdown)
            redactions += len(findings)
            state.transfers[transfer.id] = transfer.model_copy(update={"raw_markdown": raw_md})
            added += 1
        session.dirty = True
        session.add_audit("import.completed", actor, {"transfers_added": added, "transfers_conflict": conflicts, "redactions": redactions})
    return {"transfers_added": added, "transfers_conflict": conflicts, "redactions": redactions}
