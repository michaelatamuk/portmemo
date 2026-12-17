"""Encrypted backup/restore for transfer sessions (journal-atomic, tokens revoked, AI reset)."""

from __future__ import annotations

import json
from typing import Any

from portmemo.application.context import AppContext
from portmemo.core.crypto import archive_summary, backup_to_json, decrypt_backup, encrypt_backup
from portmemo.core.errors import DomainValidationError
from portmemo.core.models import AppSettings, Profile, Transfer
from portmemo.core.secrets import redact
from portmemo.store.serialize import serialize_state


def create_backup(ctx: AppContext, password: str, *, actor: str = "local-user") -> tuple[str, str, str]:
    with ctx.workspace.session() as session:
        state = session.state
        created_at = ctx.now_iso()
        files = serialize_state(state)
        files.pop("state/audit.jsonl", None)
        files.pop("state/tokens.json", None)
        files["state/backup-meta.json"] = json.dumps({"transfers": len(state.transfers)}) + "\n"
        # backup-meta is not a managed archive path; drop it and use the summary directly.
        files.pop("state/backup-meta.json", None)
        envelope = encrypt_backup(files, password, created_at)
        summary = archive_summary(files, transfer_count=len(state.transfers))
        session.add_audit("backup.created", actor, {**summary, "encrypted": True})
        filename = f"portmemo-backup-{created_at[:19].replace(':', '').replace('-', '')}.json"
        return filename, "application/json; charset=utf-8", backup_to_json(envelope)


def _parse_restored(files: dict[str, str]) -> dict[str, Any]:
    transfers: dict[str, Transfer] = {}
    profile = Profile(initialized=True)
    redactions = 0
    for path, content in files.items():
        if path.startswith("vault/transfers/"):
            transfer = Transfer.model_validate_json(content)
            if path != f"vault/transfers/{transfer.id}.json":
                raise DomainValidationError("Backup path does not match transfer id.", code="invalid_password_or_corrupt_backup")
            raw, findings = redact(transfer.raw_markdown)
            redactions += len(findings)
            transfers[transfer.id] = transfer.model_copy(update={"raw_markdown": raw})
        elif path == "state/profile.json":
            profile = Profile.model_validate_json(content)
    return {"transfers": transfers, "profile": profile, "redactions": redactions}


def restore_backup(ctx: AppContext, envelope: dict[str, Any] | str, password: str, *, confirm: str | None = None, actor: str = "local-user") -> dict[str, Any]:
    if confirm != "replace":
        raise DomainValidationError("Restore replaces all current transfer sessions. Send confirm='replace' to proceed.", code="confirmation_required")
    files, backup_created_at = decrypt_backup(envelope, password)
    try:
        parsed = _parse_restored(files)
    except DomainValidationError:
        raise
    except Exception as exc:  # noqa: BLE001
        raise DomainValidationError("Wrong password or corrupted backup.", code="invalid_password_or_corrupt_backup") from exc
    with ctx.workspace.session() as session:
        state = session.state
        previous_tokens = sum(1 for t in state.tokens if t.revoked_at is None)
        state.transfers = parsed["transfers"]
        state.profile = parsed["profile"].model_copy(update={"initialized": True})
        state.tokens = []
        state.settings = AppSettings()
        session.dirty = True
        counts = {
            "transfers": len(parsed["transfers"]),
            "items": sum(len(t.items) for t in parsed["transfers"].values()),
            "handoffs": sum(len(t.packs) for t in parsed["transfers"].values()),
            "tokens_revoked": previous_tokens,
            "redactions": parsed["redactions"],
            "backup_created_at": backup_created_at,
        }
        session.add_audit("backup.restored", actor, {k: v for k, v in counts.items() if k != "backup_created_at"})
    return {
        "restored": True,
        "counts": counts,
        "warning": "Restore replaced all transfer sessions with the backup. All MCP tokens were revoked and the optional AI endpoint was reset. Older backups may contain data you deleted later; restoring is an explicit rollback.",
    }
