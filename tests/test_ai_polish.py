"""Optional AI endpoint: explicit connection test and handoff polish with mocked transport (no real egress)."""

from __future__ import annotations

import json
from pathlib import Path

import httpx
import pytest

from portmemo.application import ai_endpoint, audit, onboarding, transfers
from portmemo.application.context import build_context
from portmemo.config import Settings
from portmemo.core.clock import FixedClock
from portmemo.core.packs import PackRequest


def _ctx(tmp_path: Path):
    return build_context(Settings(home=tmp_path, port=8765), clock=FixedClock("2026-12-17T10:00:00+00:00"))


def _mock_transport(reply: str, status: int = 200):
    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content.decode("utf-8"))
        # system prompt + user handoff for polish, simple fixed message for test connection
        assert body["messages"]
        if status == 200:
            return httpx.Response(200, json={"choices": [{"message": {"content": reply}}]})
        return httpx.Response(status, json={"error": "boom"})

    return httpx.MockTransport(handler)


def test_ai_endpoint_connection_test_uses_fixed_message(tmp_path: Path) -> None:
    ctx = _ctx(tmp_path)
    onboarding.initialize(ctx)
    ai_endpoint.update_settings(ctx, {"ai": {"enabled": True, "base_url": "http://127.0.0.1:11434/v1", "model": "local-model"}})
    result = ai_endpoint.test_ai_endpoint(ctx, transport=_mock_transport("OK"))
    assert result["ok"] is True and result["status_code"] == 200
    events = audit.list_events(ctx)["events"]
    assert any(e["type"] == "egress.test" and e["data"]["ok"] for e in events)
    with pytest.raises(Exception) as excinfo:
        ai_endpoint.test_ai_endpoint(ctx, transport=_mock_transport("nope", status=500))
    assert getattr(excinfo.value, "code", "") == "ai_endpoint_failed"


def test_polish_handoff_returns_reviewable_copy_and_audits(tmp_path: Path) -> None:
    ctx = _ctx(tmp_path)
    onboarding.initialize(ctx, demo=True)
    transfer_id = transfers.list_transfers(ctx)[0]["id"]
    transfer = transfers.get_transfer(ctx, transfer_id)
    pack = transfer["packs"][0]
    with pytest.raises(Exception) as disabled:
        ai_endpoint.polish_handoff(ctx, transfer_id, pack["id"])
    assert getattr(disabled.value, "code", "") == "ai_endpoint_disabled"
    ai_endpoint.update_settings(ctx, {"ai": {"enabled": True, "base_url": "http://127.0.0.1:11434/v1", "model": "local-model"}})
    polished_text = "# Portmemo context pack\n\nPolished summary of the work context. My token is sk-abcdefghijklmnopqrstuvwx123456."
    result = ai_endpoint.polish_handoff(ctx, transfer_id, pack["id"], transport=_mock_transport(polished_text))
    assert result["content"].startswith("The following is an AI-polished version")
    assert "Polished summary of the work context" in result["content"]
    assert "sk-abcdefghijklmnopqrstuvwx123456" not in result["content"]  # output is secret-redacted
    assert result["secrets_redacted"] == 1 and result["model"] == "local-model"
    events = audit.list_events(ctx)["events"]
    assert any(e["type"] == "egress.ai_polish" and e["data"]["ok"] and e["data"]["transfer_id"] == transfer_id for e in events)
    # Nothing is saved/changed by polish.
    assert transfers.get_transfer(ctx, transfer_id)["packs"][0]["content"] == pack["content"]


def test_polish_handoff_blocks_private_packs(tmp_path: Path) -> None:
    ctx = _ctx(tmp_path)
    onboarding.initialize(ctx, demo=True)
    transfer_id = transfers.list_transfers(ctx)[0]["id"]
    transfer = transfers.get_transfer(ctx, transfer_id)
    private_item = next(i for i in transfer["items"] if i["sensitivity"] == "private")
    request = PackRequest(
        destination="chatgpt",
        purpose="Personal admin",
        pack_type="personal",
        budget_value=4000,
        include_ids=[private_item["id"]],
        allow_private=True,
    )
    preview = transfers.preview_handoff(ctx, transfer_id, request)
    saved = transfers.create_handoff(ctx, transfer_id, request.model_copy(update={"private_confirmation": preview["confirmation_nonce"]}))
    assert private_item["id"] in saved["selected_record_ids"]
    ai_endpoint.update_settings(ctx, {"ai": {"enabled": True, "base_url": "http://127.0.0.1:11434/v1", "model": "local-model"}})
    with pytest.raises(Exception) as blocked:
        ai_endpoint.polish_handoff(ctx, transfer_id, saved["id"], transport=_mock_transport("should not be called"))
    assert getattr(blocked.value, "code", "") == "ai_polish_private_not_allowed"
