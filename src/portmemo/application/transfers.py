"""Transfer-session use cases: parse → review → build handoff → regenerate / delete / clear."""

from __future__ import annotations

import hashlib
import json
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from portmemo.application.context import AppContext, ensure_initialized, request_fingerprint
from portmemo.application.onboarding import mark_first_handoff, mark_first_transfer
from portmemo.connectors.digitalmate import (
    build_digitalmate_chat_handoff,
    build_digitalmate_profile,
    digitalmate_profile_json,
    digitalmate_profile_to_markdown,
    extract_digitalmate_profile,
)
from portmemo.connectors.jiuwenswarm import (
    build_jiuwenswarm_markdown,
    deliver_to_jiuwenswarm_user_md,
    read_jiuwenswarm_source,
)
from portmemo.core.errors import ConflictError, DomainValidationError, NotFoundError, SecretDetectedError
from portmemo.core.ids import is_valid_id, new_id, validate_scope
from portmemo.core.models import (
    ASSISTANT_LABELS,
    DESTINATION_LABELS,
    Assistant,
    Kind,
    MemoryRecord,
    PackType,
    SavedPack,
    Sensitivity,
    Source,
    Status,
    Transfer,
    TransferStatus,
)
from portmemo.core.packs import ComposedPack, PackRequest, compose_pack
from portmemo.core.policy import is_expired
from portmemo.core.secrets import categories_only, redact
from portmemo.core.snapshot import parse_snapshot

_DOC_MAX = 200_000


class AcceptedCandidate(BaseModel):
    model_config = ConfigDict(extra="ignore")

    section: str | None = None
    section_known: bool = True
    kind: Kind
    subject: str
    statement: str
    details: str = ""
    tags: list[str] = Field(default_factory=list)
    scope: str
    sensitivity: Sensitivity = Sensitivity.NORMAL
    source: Literal["assistant", "inferred"] = "assistant"
    evidence: str = ""
    confidence: float = Field(ge=0.0, le=1.0, default=0.85)

    @field_validator("scope")
    @classmethod
    def _scope(cls, value: str) -> str:
        return validate_scope(value)


def _normalize_source_input(source_assistant: str | None, raw_markdown: str) -> tuple[str, str | None]:
    """Adapt DigitalMate profile/backup JSON into canonical snapshot Markdown before parsing."""
    stripped = raw_markdown.strip()
    if source_assistant == "digitalmate" or stripped.startswith("{"):
        try:
            payload = json.loads(stripped)
        except ValueError:
            payload = None
        if payload is not None:
            profile = extract_digitalmate_profile(payload)
            if profile is not None:
                return digitalmate_profile_to_markdown(profile), "digitalmate"
        if source_assistant == "digitalmate":
            raise DomainValidationError(
                "Paste a DigitalMate profile JSON (name, sections…) or a DigitalMate Web backup JSON."
            )
    return raw_markdown, None


def parse_preview(ctx: AppContext, raw_markdown: str, assistant: str | None = None) -> dict[str, Any]:
    if assistant is not None:
        try:
            Assistant(assistant)
        except ValueError as exc:
            raise DomainValidationError("Unknown assistant.") from exc
    if not isinstance(raw_markdown, str):
        raise DomainValidationError("raw_markdown must be a string.")
    if len(raw_markdown) > _DOC_MAX:
        raise DomainValidationError("Snapshot is too large (200000 character limit).")
    effective, connector = _normalize_source_input(assistant, raw_markdown)
    payload = parse_snapshot(effective).model_dump(mode="json")
    payload["connector"] = connector
    return payload


def _scan_fields(fields: dict[str, str]) -> None:
    flagged: dict[str, list[str]] = {}
    for name, value in fields.items():
        cats = categories_only(value or "")
        if cats:
            flagged[name] = cats
    if flagged:
        raise SecretDetectedError("Possible secret detected. Remove it before continuing; nothing was written.", details={"fields": flagged})


def _date_label(ctx: AppContext) -> str:
    return ctx.today().strftime("%d %b %Y").lstrip("0")


def _pack_from_composed(pack_id: str, composed: ComposedPack, source: str) -> SavedPack:
    return SavedPack(
        id=pack_id,
        destination=composed.destination,
        purpose=composed.purpose,
        pack_type=composed.pack_type,
        budget_mode=composed.budget_mode,
        budget_value=composed.budget_value,
        allow_sensitive=composed.allow_sensitive,
        allow_private=composed.allow_private,
        selected_record_ids=composed.included_record_ids,
        auto_record_ids=composed.auto_record_ids,
        manual_record_ids=composed.manual_record_ids,
        excluded_ids=[e.id for e in composed.excluded],
        content=composed.content,
        content_hash=hashlib.sha256(composed.content.encode("utf-8")).hexdigest(),
        estimated_tokens=composed.estimated_tokens,
        character_count=composed.character_count,
        generated_at=composed.generated_at,
        source=source,
    )


def _preview_payload(composed: ComposedPack, nonce: str | None) -> dict[str, Any]:
    payload = composed.model_dump(mode="json")
    payload["confirmation_nonce"] = nonce
    payload["manual_only"] = [
        {"id": e.id, "reason": e.reason, "detail": e.detail} for e in composed.excluded if e.decision == "manual_only"
    ]
    return payload


def _items_from_candidates(ctx: AppContext, candidates: list[AcceptedCandidate], now: str) -> list[MemoryRecord]:
    items: list[MemoryRecord] = []
    for candidate in candidates:
        _scan_fields({"subject": candidate.subject, "statement": candidate.statement, "details": candidate.details, "evidence": candidate.evidence})
        section = candidate.section[:120] if candidate.section else None
        source = Source.INFERRED if candidate.source == "inferred" else Source.ASSISTANT
        confidence = min(candidate.confidence, 0.6) if source == Source.INFERRED else candidate.confidence
        items.append(
            MemoryRecord(
                id=new_id("mem"),
                kind=candidate.kind,
                subject=candidate.subject,
                statement=candidate.statement,
                details=candidate.details,
                tags=candidate.tags,
                scope=candidate.scope,
                sensitivity=candidate.sensitivity,
                status=Status.ACTIVE,
                source=source,
                evidence=candidate.evidence,
                confidence=confidence,
                created=now,
                updated=now,
                last_confirmed=now,
                document_id=None,
                section=section,
            )
        )
    return items


def build_transfer(
    ctx: AppContext,
    *,
    raw_markdown: str,
    source_assistant: str,
    accepted: list[AcceptedCandidate] | list[dict[str, Any]],
    handoff: PackRequest | dict[str, Any],
    title: str | None = None,
    actor: str = "local-user",
) -> dict[str, Any]:
    """Create the transfer session and its first handoff in one transaction. Nothing persists before this."""
    if not isinstance(raw_markdown, str):
        raise DomainValidationError("raw_markdown must be a string.")
    if len(raw_markdown) > _DOC_MAX:
        raise DomainValidationError("Snapshot is too large (200000 character limit).")
    try:
        assistant_enum = Assistant(source_assistant)
    except ValueError as exc:
        raise DomainValidationError("Unknown source assistant.") from exc
    try:
        candidates = [c if isinstance(c, AcceptedCandidate) else AcceptedCandidate.model_validate(c) for c in accepted]
        request = handoff if isinstance(handoff, PackRequest) else PackRequest.model_validate(handoff)
    except Exception as exc:  # noqa: BLE001
        raise DomainValidationError("Invalid transfer input.", details={"reason": str(exc).splitlines()[0]}) from exc
    effective_markdown, connector = _normalize_source_input(source_assistant, raw_markdown)
    sanitized, raw_findings = redact(effective_markdown.replace("\r\n", "\n").replace("\r", "\n"))
    with ctx.workspace.session() as session:
        ensure_initialized(session.state.profile)
        now = ctx.now_iso()
        items = _items_from_candidates(ctx, candidates, now)
        clean_title = (title or "").strip() or f"{ASSISTANT_LABELS[assistant_enum]} → {DESTINATION_LABELS[request.destination]} — {_date_label(ctx)}"
        transfer_id = new_id("tr")
        # The first handoff auto-selects only; private previews/nonces are not available before a transfer exists.
        clean_request = request.model_copy(update={"private_confirmation": None, "include_ids": [], "exclude_ids": [], "allow_private": False})
        composed = compose_pack(items, clean_request, now, today=ctx.today(), principal=None)
        pack = _pack_from_composed(new_id("pack"), composed, source="web")
        transfer = Transfer(
            id=transfer_id,
            title=clean_title[:160],
            source_assistant=assistant_enum,
            raw_markdown=sanitized,
            status=TransferStatus.BUILT,
            items=items,
            packs=[pack],
            created_at=now,
            updated_at=now,
            built_at=now,
        )
        session.save_transfer(transfer)
        session.add_audit(
            "transfer.built",
            actor,
            {
                "transfer_id": transfer_id,
                "source_assistant": assistant_enum.value,
                "items_count": len(items),
                "packs": 1,
                "secrets_redacted": len(raw_findings),
            },
        )
        session.add_audit(
            "handoff.generated",
            actor,
            {
                "transfer_id": transfer_id,
                "pack_id": pack.id,
                "destination": pack.destination.value,
                "pack_type": pack.pack_type.value,
                "budget_mode": pack.budget_mode.value,
                "budget_value": pack.budget_value,
                "selected_count": len(pack.selected_record_ids),
                "selected_record_ids": pack.selected_record_ids,
                "estimated_tokens": pack.estimated_tokens,
                "character_count": pack.character_count,
                "source": "web",
            },
        )
        mark_first_transfer(session, ctx)
        mark_first_handoff(session, ctx)
        result = transfer.model_dump(mode="json")
        result["composed"] = _preview_payload(composed, None)
        result["secrets_redacted"] = raw_findings and {c: sum(1 for f in raw_findings if f.category == c) for c in sorted({f.category for f in raw_findings})} or {}
        return result


def _summary(transfer: Transfer) -> dict[str, Any]:
    latest = max(transfer.packs, key=lambda p: p.generated_at) if transfer.packs else None
    return {
        "id": transfer.id,
        "title": transfer.title,
        "source_assistant": transfer.source_assistant.value,
        "status": transfer.status.value,
        "created_at": transfer.created_at,
        "updated_at": transfer.updated_at,
        "built_at": transfer.built_at,
        "item_count": len(transfer.items),
        "pack_count": len(transfer.packs),
        "private_items": sum(1 for i in transfer.items if i.sensitivity == Sensitivity.PRIVATE),
        "sensitive_items": sum(1 for i in transfer.items if i.sensitivity == Sensitivity.SENSITIVE),
        "demo": transfer.demo,
        "latest_handoff": (
            {
                "id": latest.id,
                "destination": latest.destination.value,
                "purpose": latest.purpose,
                "pack_type": latest.pack_type.value,
                "estimated_tokens": latest.estimated_tokens,
                "generated_at": latest.generated_at,
                "selected_count": len(latest.selected_record_ids),
            }
            if latest
            else None
        ),
    }


def list_transfers(ctx: AppContext, *, status: str | None = None, q: str = "") -> list[dict[str, Any]]:
    with ctx.workspace.session() as session:
        transfers = sorted(session.state.transfers.values(), key=lambda t: (t.updated_at, t.id), reverse=True)
        if status:
            transfers = [t for t in transfers if t.status.value == status]
        needle = q.strip().lower()
        if needle:
            def _matches(t: Transfer) -> bool:
                hay = " ".join([t.title, *(f"{i.subject} {i.statement} {i.details}" for i in t.items)]).lower()
                return all(term in hay for term in needle.split())

            transfers = [t for t in transfers if _matches(t)]
        views: list[dict[str, Any]] = []
        for transfer in transfers:
            item = _summary(transfer)
            item["has_demo_data"] = transfer.demo
            views.append(item)
        return views


def get_transfer(ctx: AppContext, transfer_id: str) -> dict[str, Any]:
    if not is_valid_id(transfer_id, "tr"):
        raise NotFoundError("Transfer not found.")
    with ctx.workspace.session() as session:
        transfer = session.state.transfers.get(transfer_id)
        if transfer is None:
            raise NotFoundError("Transfer not found.")
        payload = transfer.model_dump(mode="json")
        payload["sections"] = [s.model_dump(mode="json") for s in parse_snapshot(transfer.raw_markdown).sections]
        return payload


def rename_transfer(ctx: AppContext, transfer_id: str, title: str, *, actor: str = "local-user") -> dict[str, Any]:
    if not is_valid_id(transfer_id, "tr"):
        raise NotFoundError("Transfer not found.")
    with ctx.workspace.session() as session:
        transfer = session.state.transfers.get(transfer_id)
        if transfer is None:
            raise NotFoundError("Transfer not found.")
        updated = transfer.model_copy(update={"title": title, "updated_at": ctx.now_iso()})
        try:
            updated = Transfer.model_validate(updated.model_dump())
        except Exception as exc:  # noqa: BLE001
            raise DomainValidationError("Invalid transfer title.") from exc
        session.save_transfer(updated)
        session.add_audit("transfer.updated", actor, {"transfer_id": transfer_id})
        return _summary(updated)


def _fingerprint_payload(request: PackRequest) -> dict[str, object]:
    return request.model_dump(mode="json", exclude={"private_confirmation"})


def _private_ids(transfer: Transfer, request: PackRequest, ctx: AppContext) -> list[str]:
    if request.pack_type != PackType.PERSONAL or not request.allow_private:
        return []
    by_id = {item.id: item for item in transfer.items}
    ids: list[str] = []
    for rid in request.include_ids:
        item = by_id.get(rid)
        if item is not None and item.sensitivity == Sensitivity.PRIVATE and item.status == Status.ACTIVE and not is_expired(item, ctx.today()):
            ids.append(rid)
    return sorted(ids)


def preview_handoff(ctx: AppContext, transfer_id: str, request: PackRequest) -> dict[str, Any]:
    with ctx.workspace.session() as session:
        transfer = session.state.transfers.get(transfer_id)
        if transfer is None:
            raise NotFoundError("Transfer not found.")
        private_ids = _private_ids(transfer, request, ctx)
        nonce: str | None = None
        effective = request.model_copy(update={"private_confirmation": None})
        if private_ids:
            nonce = ctx.nonces.issue(request_fingerprint(_fingerprint_payload(request)), private_ids)
            effective = effective.model_copy(update={"private_confirmation": nonce})
        composed = compose_pack(list(transfer.items), effective, ctx.now_iso(), today=ctx.today(), principal=None)
        return _preview_payload(composed, nonce)


def create_handoff(
    ctx: AppContext,
    transfer_id: str,
    request: PackRequest,
    *,
    source: Literal["web", "cli"] = "web",
    actor: str = "local-user",
) -> dict[str, Any]:
    with ctx.workspace.session() as session:
        transfer = session.state.transfers.get(transfer_id)
        if transfer is None:
            raise NotFoundError("Transfer not found.")
        if transfer.status != TransferStatus.BUILT:
            raise ConflictError("Build the transfer first.", code="transfer_not_built")
        private_ids = _private_ids(transfer, request, ctx)
        if private_ids and not request.private_confirmation:
            raise DomainValidationError("Private items need a fresh preview confirmation before saving.", code="private_confirmation_required")
        composed = compose_pack(list(transfer.items), request, ctx.now_iso(), today=ctx.today(), principal=None)
        if private_ids:
            fingerprint = request_fingerprint(_fingerprint_payload(request))
            if not ctx.nonces.consume(request.private_confirmation, fingerprint, private_ids):
                raise DomainValidationError("Private preview confirmation is invalid, expired or already used. Preview again.", code="private_confirmation_required")
        pack = _pack_from_composed(new_id("pack"), composed, source)
        updated = transfer.model_copy(update={"packs": [*transfer.packs, pack], "updated_at": ctx.now_iso()})
        session.save_transfer(updated)
        session.add_audit(
            "handoff.generated",
            actor,
            {
                "transfer_id": transfer_id,
                "pack_id": pack.id,
                "destination": pack.destination.value,
                "pack_type": pack.pack_type.value,
                "budget_mode": pack.budget_mode.value,
                "budget_value": pack.budget_value,
                "selected_count": len(pack.selected_record_ids),
                "selected_record_ids": pack.selected_record_ids,
                "private_included": bool(composed.private_included),
                "estimated_tokens": pack.estimated_tokens,
                "character_count": pack.character_count,
                "source": source,
            },
        )
        mark_first_handoff(session, ctx)
        result = pack.model_dump(mode="json")
        result["composed"] = _preview_payload(composed, None)
        return result


def delete_handoff(ctx: AppContext, transfer_id: str, pack_id: str, *, actor: str = "local-user") -> dict[str, Any]:
    with ctx.workspace.session() as session:
        transfer = session.state.transfers.get(transfer_id)
        if transfer is None:
            raise NotFoundError("Transfer not found.")
        packs = [p for p in transfer.packs if p.id != pack_id]
        if len(packs) == len(transfer.packs):
            raise NotFoundError("Handoff not found.")
        updated = transfer.model_copy(update={"packs": packs, "updated_at": ctx.now_iso()})
        session.save_transfer(updated)
        session.add_audit("handoff.deleted", actor, {"transfer_id": transfer_id, "pack_id": pack_id})
        return {"deleted": True, "transfer_id": transfer_id, "pack_id": pack_id}


def _revoke_tokens_for(session: Any, ctx: AppContext, transfer_ids: set[str]) -> int:
    tokens = list(session.state.tokens)
    now = ctx.now_iso()
    changed = 0
    new_tokens = []
    for token in tokens:
        if token.transfer_id in transfer_ids and token.revoked_at is None:
            token = token.model_copy(update={"revoked_at": now})
            changed += 1
        new_tokens.append(token)
    if changed:
        session.set_tokens(new_tokens)
    return changed


def delete_transfer(ctx: AppContext, transfer_id: str, *, actor: str = "local-user") -> dict[str, Any]:
    if not is_valid_id(transfer_id, "tr"):
        raise NotFoundError("Transfer not found.")
    with ctx.workspace.session() as session:
        transfer = session.state.transfers.get(transfer_id)
        if transfer is None:
            raise NotFoundError("Transfer not found.")
        revoked = _revoke_tokens_for(session, ctx, {transfer_id})
        session.delete_transfer(transfer_id)
        session.add_audit(
            "transfer.deleted",
            actor,
            {"transfer_id": transfer_id, "items_count": len(transfer.items), "packs_count": len(transfer.packs), "tokens_revoked": revoked},
        )
        return {"deleted": True, "transfer_id": transfer_id, "tokens_revoked": revoked}


def clear_transfers(ctx: AppContext, *, actor: str = "local-user") -> dict[str, Any]:
    with ctx.workspace.session() as session:
        ids = set(session.state.transfers)
        if not ids:
            return {"deleted": 0, "tokens_revoked": 0}
        revoked = _revoke_tokens_for(session, ctx, ids)
        for transfer_id in sorted(ids):
            session.delete_transfer(transfer_id)
        session.add_audit("transfers.cleared", actor, {"deleted": len(ids), "tokens_revoked": revoked})
        return {"deleted": len(ids), "tokens_revoked": revoked}


def export_handoff_to_target(
    ctx: AppContext, transfer_id: str, pack_id: str, target: str, *, actor: str = "local-user"
) -> tuple[str, str, str]:
    """Adapt a built handoff into a destination-native artifact (DigitalMate JSON / jiuwenswarm Markdown)."""
    if target not in ("digitalmate", "digitalmate-chat", "jiuwenswarm"):
        raise DomainValidationError("target must be digitalmate, digitalmate-chat or jiuwenswarm.")
    with ctx.workspace.session() as session:
        state = session.state
        transfer = state.transfers.get(transfer_id)
        if transfer is None:
            raise NotFoundError("Transfer not found.")
        pack = next((p for p in transfer.packs if p.id == pack_id), None)
        if pack is None:
            raise NotFoundError("Handoff not found.")
        now = ctx.now_iso()
        if target == "digitalmate":
            profile = build_digitalmate_profile(transfer, pack, now_iso=now)
            body = digitalmate_profile_json(profile)
            filename, media = "digitalmate-profile.json", "application/json; charset=utf-8"
        elif target == "digitalmate-chat":
            try:
                body = build_digitalmate_chat_handoff(transfer, pack)
            except ValueError as exc:
                raise DomainValidationError(
                    str(exc),
                    code="handoff_too_large_for_digitalmate",
                    details={"limit_bytes": 30_000, "hint": "Rebuild with a smaller token budget."},
                ) from exc
            filename, media = "digitalmate-first-message.md", "text/markdown; charset=utf-8"
        else:
            body = build_jiuwenswarm_markdown(transfer, pack, now_iso=now)
            filename, media = "jiuwenswarm-handoff.md", "text/markdown; charset=utf-8"
        session.add_audit(
            "handoff.adapted",
            actor,
            {"transfer_id": transfer_id, "pack_id": pack_id, "target": target, "selected_count": len(pack.selected_record_ids)},
        )
    return filename, media, body


def deliver_handoff_to_jiuwenswarm(ctx: AppContext, transfer_id: str, pack_id: str, *, actor: str = "local-user") -> dict[str, Any]:
    """Explicit action: append this handoff to local jiuwenswarm USER.md (backup + marker section)."""
    with ctx.workspace.session() as session:
        transfer = session.state.transfers.get(transfer_id)
        if transfer is None:
            raise NotFoundError("Transfer not found.")
        pack = next((p for p in transfer.packs if p.id == pack_id), None)
        if pack is None:
            raise NotFoundError("Handoff not found.")
        fragment = build_jiuwenswarm_markdown(transfer, pack, now_iso=ctx.now_iso())
        try:
            delivered = deliver_to_jiuwenswarm_user_md(fragment, now_iso=ctx.now_iso())
        except FileNotFoundError as exc:
            raise DomainValidationError(str(exc), code="jiuwenswarm_not_found") from exc
        except (OSError, ValueError) as exc:
            raise DomainValidationError("Could not write jiuwenswarm USER.md.", code="jiuwenswarm_write_failed") from exc
        session.add_audit(
            "handoff.delivered",
            actor,
            {
                "target": "jiuwenswarm",
                "transfer_id": transfer_id,
                "pack_id": pack_id,
                "selected_count": len(pack.selected_record_ids),
                "backup_created": delivered["backup"] is not None,
                "appended_chars": delivered["appended_chars"],
            },
        )
    return {"delivered": True, "target": "jiuwenswarm", "file": "USER.md", **{k: delivered[k] for k in ("backup", "appended_chars", "had_existing_user_md")}}


def read_jiuwenswarm_source_view(ctx: AppContext) -> dict[str, Any]:
    """Read the local jiuwenswarm workspace (env/default path only) and return snapshot Markdown."""
    source = read_jiuwenswarm_source()
    return {"source": "jiuwenswarm", "root": str(source.root), "files": source.files, "raw_markdown": source.markdown, "warnings": source.warnings}


def pack_download_payload(pack: SavedPack, fmt: str) -> tuple[str, str, str]:
    if fmt == "json":
        import json

        body = json.dumps(pack.model_dump(mode="json"), ensure_ascii=False, indent=2) + "\n"
        return f"portmemo-handoff-{pack.id}.json", "application/json; charset=utf-8", body
    if fmt == "md":
        return f"portmemo-handoff-{pack.id}.md", "text/markdown; charset=utf-8", pack.content
    raise DomainValidationError("format must be md or json.")
