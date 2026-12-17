"""Durable state for transfer-first Portmemo: profile, tokens, settings, audit, transfer sessions."""

from __future__ import annotations

import json
from dataclasses import dataclass, field

from pydantic import ValidationError

from portmemo.core.models import AppSettings, AuditEvent, Profile, TokenRecord, Transfer
from portmemo.store.audit import dump_audit, parse_audit
from portmemo.store.paths import HomePaths


@dataclass
class DurableState:
    transfers: dict[str, Transfer] = field(default_factory=dict)
    profile: Profile = field(default_factory=Profile)
    tokens: list[TokenRecord] = field(default_factory=list)
    settings: AppSettings = field(default_factory=AppSettings)
    audit: list[AuditEvent] = field(default_factory=list)
    revision: int = 0
    warnings: list[dict[str, str]] = field(default_factory=list)


def _json_text(value: object) -> str:
    return json.dumps(value, ensure_ascii=False, indent=2) + "\n"


def serialize_state(state: DurableState) -> dict[str, str]:
    files: dict[str, str] = {
        "state/profile.json": _json_text(state.profile.model_dump(mode="json")),
        "state/tokens.json": _json_text([t.model_dump(mode="json") for t in state.tokens]),
        "state/settings.json": _json_text(state.settings.model_dump(mode="json")),
        "state/audit.jsonl": dump_audit(state.audit),
    }
    for transfer in sorted(state.transfers.values(), key=lambda t: t.id):
        files[f"vault/transfers/{transfer.id}.json"] = _json_text(transfer.model_dump(mode="json"))
    return files


def _warn(state: DurableState, path: str, message: str) -> None:
    state.warnings.append({"path": path, "error": message[:240]})


def load_state(paths: HomePaths) -> DurableState:
    state = DurableState()
    paths.ensure_dirs()

    def read_optional(name: str) -> str | None:
        file_path = paths.state_file(name)
        if not file_path.exists():
            return None
        return file_path.read_text(encoding="utf-8", errors="replace")

    text = read_optional("profile.json")
    if text:
        try:
            state.profile = Profile.model_validate_json(text)
        except ValidationError:
            _warn(state, "state/profile.json", "invalid profile; defaults used")

    text = read_optional("settings.json")
    if text:
        try:
            state.settings = AppSettings.model_validate_json(text)
        except ValidationError:
            _warn(state, "state/settings.json", "invalid settings; defaults used")

    text = read_optional("revision.json")
    if text:
        try:
            data = json.loads(text)
            if isinstance(data, dict) and isinstance(data.get("revision"), int):
                state.revision = max(0, data["revision"])
        except ValueError:
            _warn(state, "state/revision.json", "invalid revision; treating as 0")

    text = read_optional("tokens.json")
    if text:
        try:
            data = json.loads(text)
            if isinstance(data, list):
                for item in data:
                    try:
                        state.tokens.append(TokenRecord.model_validate(item))
                    except ValidationError:
                        _warn(state, "state/tokens.json", "invalid token record skipped")
            else:
                _warn(state, "state/tokens.json", "expected a JSON list")
        except ValueError:
            _warn(state, "state/tokens.json", "invalid JSON")

    text = read_optional("audit.jsonl")
    if text:
        try:
            state.audit = parse_audit(text)
        except Exception as exc:  # noqa: BLE001
            _warn(state, "state/audit.jsonl", str(exc))
            state.audit = []

    if paths.transfers.is_dir():
        for file in sorted(paths.transfers.glob("*.json")):
            try:
                transfer = Transfer.model_validate_json(file.read_text(encoding="utf-8"))
                if file.stem != transfer.id:
                    raise ValueError("file name does not match transfer id")
                state.transfers[transfer.id] = transfer
            except Exception as exc:  # noqa: BLE001
                _warn(state, f"vault/transfers/{file.name}", str(exc).splitlines()[0] if str(exc) else "invalid transfer")
    return state
