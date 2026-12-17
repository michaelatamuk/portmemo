"""Core transfer-first tests: parser, secret guard, pack policy, transfer flow, crypto, API, MCP service."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from portmemo.api.app import create_app
from portmemo.application import ai_endpoint, backup, export, mcp_service, onboarding, tokens, transfers
from portmemo.application.context import build_context
from portmemo.config import Settings
from portmemo.core.clock import FixedClock
from portmemo.core.crypto import decrypt_backup, encrypt_backup
from portmemo.core.models import PackType, Sensitivity, TokenCreate
from portmemo.core.packs import PackRequest, compose_pack
from portmemo.core.snapshot import CANONICAL_SECTIONS, parse_snapshot
from portmemo.store.coordinator import Workspace

SNAPSHOT = """Some preamble that should be ignored.

## Identity
- The user is Maya Chen, a product strategy lead in Lisbon.
- The user speaks English and Portuguese. (inferred)

## Profession & work
- The user leads product strategy at Northstar Labs.
  - The team has four product managers.
- The user's salary includes a retention bonus.
- My password: hunter2secret

## Communication preferences
- The user prefers concise, recommendation-first answers.

## Ongoing projects
- Atlas is a pricing redesign targeting a Q2 launch.

## Unknown extra
- The user collects old maps.
"""


def make_ctx(tmp_path: Path, **overrides):
    settings = Settings(home=tmp_path, port=8765, **overrides)
    return build_context(settings, clock=FixedClock("2026-12-17T10:00:00+00:00"))


def test_parser_sections_inferred_nested_secret_and_unknown() -> None:
    result = parse_snapshot(SNAPSHOT)
    assert len(result.candidates) == 8
    by_section = {}
    for cand in result.candidates:
        by_section.setdefault(cand.section, []).append(cand)
    assert set(CANONICAL_SECTIONS) >= {"Identity", "Profession & work", "Communication preferences", "Ongoing projects"}
    inferred = [c for c in result.candidates if c.inferred]
    assert len(inferred) == 1 and inferred[0].confidence == 0.55 and not inferred[0].default_checked
    nested = [c for c in by_section["Profession & work"] if "four product managers" in c.statement]
    assert len(nested) == 1 and nested[0].statement.startswith("The user leads product strategy")
    assert nested[0].default_checked
    salary = next(c for c in result.candidates if "salary" in c.statement)
    assert salary.sensitivity == Sensitivity.SENSITIVE and not salary.default_checked
    assert "compensation" in salary.sensitivity_reason
    secret_bullet = next(c for c in by_section["Profession & work"] if c.secret_findings)
    assert "hunter2secret" not in result.sanitized_markdown
    assert "hunter2secret" not in json.dumps(result.model_dump(mode="json"))
    assert not secret_bullet.default_checked
    unknown = by_section["Unknown extra"][0]
    assert unknown.section_known is False and unknown.needs_review and not unknown.default_checked
    good = next(c for c in result.candidates if c.statement.startswith("The user prefers concise"))
    assert good.default_checked and not good.inferred


def test_private_and_sensitive_never_auto_selected(tmp_path: Path) -> None:
    ctx = make_ctx(tmp_path)
    onboarding.initialize(ctx, demo=True)
    transfer_id = transfers.list_transfers(ctx)[0]["id"]
    transfer = transfers.get_transfer(ctx, transfer_id)
    priv = next(i for i in transfer["items"] if i["sensitivity"] == "private")
    sens = next(i for i in transfer["items"] if i["sensitivity"] == "sensitive")
    work = PackRequest(purpose="New work project", destination="claude", pack_type=PackType.WORK, budget_value=4000)
    composed = compose_pack([], work, ctx.now_iso(), today=ctx.today())  # empty sanity
    assert composed.included_record_ids == []
    work_auto = transfers.preview_handoff(ctx, transfer_id, work.model_copy(update={"allow_sensitive": True, "allow_private": True}))
    assert priv["id"] not in work_auto["included_record_ids"] and sens["id"] not in work_auto["included_record_ids"]
    work_manual = transfers.preview_handoff(ctx, transfer_id, work.model_copy(update={"include_ids": [priv["id"], sens["id"]], "allow_sensitive": True, "allow_private": True}))
    assert priv["id"] not in work_manual["included_record_ids"]  # private is never work-eligible
    assert sens["id"] in work_manual["included_record_ids"]  # explicit manual include + allow_sensitive
    # Personal pack: sensitive manual allowed with flag; private needs allow + include + nonce
    personal = PackRequest(purpose="Personal admin", destination="chatgpt", pack_type=PackType.PERSONAL, budget_value=6000, include_ids=[sens["id"]], allow_sensitive=True)
    p_sens = transfers.preview_handoff(ctx, transfer_id, personal)
    assert sens["id"] in p_sens["included_record_ids"]
    personal_private = PackRequest(purpose="Personal admin", destination="chatgpt", pack_type=PackType.PERSONAL, budget_value=6000, include_ids=[priv["id"]], allow_private=True)
    p_priv = transfers.preview_handoff(ctx, transfer_id, personal_private)
    assert priv["id"] in p_priv["included_record_ids"] and p_priv["confirmation_nonce"]
    # Save without nonce -> 422; with nonce -> included exactly once
    with pytest.raises(Exception) as excinfo:
        transfers.create_handoff(ctx, transfer_id, personal_private)
    assert getattr(excinfo.value, "code", "") == "private_confirmation_required"
    saved = transfers.create_handoff(ctx, transfer_id, personal_private.model_copy(update={"private_confirmation": p_priv["confirmation_nonce"]}))
    assert priv["id"] in saved["selected_record_ids"]
    with pytest.raises(Exception):
        transfers.create_handoff(ctx, transfer_id, personal_private.model_copy(update={"private_confirmation": p_priv["confirmation_nonce"]}))


def test_parse_build_preview_export_import_and_delete(tmp_path: Path) -> None:
    ctx = make_ctx(tmp_path / "a")
    onboarding.initialize(ctx)
    parsed = transfers.parse_preview(ctx, SNAPSHOT, "chatgpt")
    assert parsed["stats"]["default_checked"] >= 2
    accepted = []
    for c in parsed["candidates"]:
        if c["statement"].startswith("The user prefers concise") or c["statement"].startswith("Atlas"):
            accepted.append({**c, "source": "assistant"})
    req = PackRequest(destination="claude", purpose="New work project", pack_type=PackType.WORK, budget_value=1500)
    result = transfers.build_transfer(ctx, raw_markdown=SNAPSHOT, source_assistant="chatgpt", accepted=accepted, handoff=req)
    assert result["status"] == "built" and len(result["items"]) == 2 and len(result["packs"]) == 1
    assert "Atlas" in result["packs"][0]["content"] and "hunter2secret" not in json.dumps(result)
    assert result["packs"][0]["content"].startswith("The following is background context")
    # export -> import into fresh home
    filename, media, body = export.export_transfers(ctx, "json")
    assert filename.endswith(".json") and "transfers" in body
    other = make_ctx(tmp_path / "b")
    onboarding.initialize(other)
    imported = export.import_transfers(other, json.loads(body))
    assert imported["transfers_added"] == 1
    again = export.import_transfers(other, json.loads(body))
    assert again["transfers_added"] == 0 and again["transfers_conflict"] == 1
    # token bound to transfer, MCP get_context never leaks private/sensitive
    created = tokens.create_token(ctx, TokenCreate(label="agent", transfer_id=result["id"]))
    assert created["token"]["prefix"] and "raw_token" in created
    with ctx.workspace.session() as session:
        raw = created["raw_token"]
        from portmemo.application.tokens import find_active_token

        token = find_active_token(session.state, raw)
        assert token is not None
        assert all(t.token_hash != raw for t in session.state.tokens)
    principal = mcp_service.principal_from_token(token)
    got = mcp_service.tool_get_context(ctx, principal, purpose="New work project", destination="claude", budget=1500)
    assert got["item_count"] >= 1 and "Atlas" in got["content"] and "Portmemo context pack" in got["content"]
    deleted = transfers.delete_transfer(ctx, result["id"])
    assert deleted["tokens_revoked"] >= 1
    with pytest.raises(Exception):
        transfers.get_transfer(ctx, result["id"])
    with pytest.raises(Exception):
        mcp_service.tool_get_context(ctx, principal, purpose="x", destination="claude")


def test_encrypted_backup_roundtrip_and_wrong_password(tmp_path: Path) -> None:
    ctx = make_ctx(tmp_path / "a")
    onboarding.initialize(ctx, demo=True)
    filename, _media, body = backup.create_backup(ctx, "correct-horse-battery", actor="cli")
    assert filename.endswith(".json") and "ciphertext" in body
    files, created = decrypt_backup(body, "correct-horse-battery")
    assert created and any(p.startswith("vault/transfers/") for p in files)
    with pytest.raises(Exception) as excinfo:
        decrypt_backup(body, "wrong-password-123")
    assert getattr(excinfo.value, "code", "") == "invalid_password_or_corrupt_backup"
    other = make_ctx(tmp_path / "b")
    onboarding.initialize(other)
    restored = backup.restore_backup(other, body, "correct-horse-battery", confirm="replace")
    assert restored["restored"] is True and restored["counts"]["transfers"] == 1
    # tampered envelope with altered KDF cost is rejected before scrypt
    env = json.loads(body)
    env["kdf"]["n"] = 2**20
    with pytest.raises(Exception):
        decrypt_backup(env, "correct-horse-battery")


def test_journal_recovery_after_injected_fault(tmp_path: Path) -> None:
    ws = Workspace(tmp_path, FixedClock("2026-12-17T10:00:00+00:00"))
    ctx = make_ctx(tmp_path)
    onboarding.initialize(ctx)
    # Inject fault after the first journal op, then recover with a fresh workspace.
    broken = Workspace(tmp_path, FixedClock("2026-12-17T10:00:00+00:00"), fault_after_op=1)
    from portmemo.application.demo import seed_demo

    with pytest.raises(RuntimeError):
        with broken.session() as session:
            seed_demo(session, ctx)
    assert broken.has_journal()
    recovered = Workspace(tmp_path, FixedClock("2026-12-17T10:00:00+00:00"))
    with recovered.session() as session:
        assert len(session.state.transfers) == 1 and len(session.state.audit) >= 1
    assert not recovered.has_journal()
    assert ws.paths.index_file.exists()


def test_api_csrf_host_limit_headers_and_ui(tmp_path: Path) -> None:
    ctx = make_ctx(tmp_path)
    client = TestClient(create_app(ctx), base_url="http://127.0.0.1:8765")
    h = {"X-Portmemo-Client": "web"}
    assert client.get("/").status_code == 200 and "Portmemo" in client.get("/").text
    assert client.post("/api/onboarding", json={"demo": True}).status_code == 403  # missing client header
    r = client.post("/api/onboarding", json={"demo": True}, headers=h)
    assert r.status_code == 200
    bad_host = client.get("/api/status", headers={"Host": "evil.example"})
    assert bad_host.status_code == 400 and bad_host.json()["error"]["code"] == "invalid_host"
    status = client.get("/api/status")
    assert status.status_code == 200 and status.headers["x-content-type-options"] == "nosniff"
    assert "no-store" in status.headers["cache-control"]
    r = client.post("/api/transfers/parse", json={"raw_markdown": "## Identity\n- The user likes tea."}, headers=h)
    assert r.status_code == 200 and len(r.json()["candidates"]) == 1
    big = client.post("/api/transfers/parse", content=b"{" + b" " * (2 * 1024 * 1024 + 5), headers={**h, "Content-Type": "application/json"})
    assert big.status_code == 413
    r = client.post("/api/transfers", json={"raw_markdown": "## Identity\n- The user likes <script>alert(1)</script>.", "source_assistant": "chatgpt", "accepted": [{"section": "Identity", "kind": "fact", "subject": "Pref", "statement": "The user likes tea.", "scope": "personal", "sensitivity": "normal", "source": "assistant", "evidence": "x"}], "handoff": {"destination": "claude", "purpose": "Writing", "pack_type": "work", "budget_value": 800}}, headers=h)
    assert r.status_code == 201
    bad = client.post("/api/transfers", json={"raw_markdown": "## Identity\n- x", "source_assistant": "chatgpt", "accepted": [{"kind": "fact", "subject": "x", "statement": "x", "scope": "personal", "evidence": "password: abcdefgh"}], "handoff": {"purpose": "Writing"}}, headers=h)
    assert bad.status_code == 422 and bad.json()["error"]["code"] == "secret_detected"
    # missing handler still safe shape
    nf = client.get("/api/nope")
    assert nf.status_code == 404 and "error" in nf.json()


def test_ai_endpoint_validation_off_by_default(tmp_path: Path) -> None:
    ctx = make_ctx(tmp_path)
    onboarding.initialize(ctx)
    assert ai_endpoint.get_settings(ctx)["ai"]["enabled"] is False
    with pytest.raises(Exception):
        ai_endpoint.update_settings(ctx, {"ai": {"enabled": True, "base_url": "http://example.com/v1", "model": "m"}})
    with pytest.raises(Exception):
        ai_endpoint.update_settings(ctx, {"ai": {"enabled": True, "base_url": "https://user:pw@example.com/v1?key=x", "model": "m"}})
    updated = ai_endpoint.update_settings(ctx, {"ai": {"enabled": False, "base_url": "http://127.0.0.1:11434/v1", "model": "qwen"}})
    assert updated["ai"]["base_url"] == "http://127.0.0.1:11434/v1"
    with pytest.raises(Exception):
        ai_endpoint.test_ai_endpoint(ctx)
