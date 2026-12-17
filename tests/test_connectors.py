"""Chinese market + native destination/source connector tests."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from portmemo.api.app import create_app
from portmemo.application import onboarding, transfers
from portmemo.application.context import build_context
from portmemo.config import Settings
from portmemo.connectors.digitalmate import extract_digitalmate_profile
from portmemo.core.clock import FixedClock
from portmemo.core.packs import PackRequest
from portmemo.core.prompts import PROMPT_KITS
from portmemo.core.snapshot import parse_snapshot

DM_PROFILE = {
    "name": "Lin Wei",
    "headline": "Product designer · Shenzhen",
    "summary": "Interested in AI agents and HarmonyOS. Prefers verifiable steps.",
    "tags": ["AI agents", "HarmonyOS", "Coffee"],
    "mbti": "INTJ",
    "sections": [
        {"title": "Communication style", "body": "Prefers the conclusion first, then the evidence. Dislikes marketing language.", "evidence": "Inferred from chat preferences"},
        {"title": "Current focus", "body": "On-device memory and A2UI components.", "evidence": "From discovery topics"},
    ],
}


def make_ctx(tmp_path: Path):
    return build_context(Settings(home=tmp_path, port=8765), clock=FixedClock("2026-12-17T10:00:00+00:00"))


def test_digitalmate_simulated_memory_integration_maps_every_item(tmp_path: Path) -> None:
    from portmemo.connectors.digitalmate import build_digitalmate_memory

    ctx = make_ctx(tmp_path)
    onboarding.initialize(ctx, demo=True)
    transfer_id = transfers.list_transfers(ctx)[0]["id"]
    client = TestClient(create_app(ctx), base_url="http://127.0.0.1:8765")
    response = client.get(f"/api/transfers/{transfer_id}/integrate/digitalmate")
    assert response.status_code == 200
    memory = response.json()
    transfer = transfers.get_transfer(ctx, transfer_id)
    source = transfer["source_assistant"]
    profile = memory["profile"]
    assert profile["name"] == "Maya Chen"
    assert profile["headline"] and profile["summary"] and profile["tags"]
    titles = [section["title"] for section in memory["sections"]]
    assert "Background" in titles and "Communication style" in titles and "Current focus" in titles
    assert "Private — only you" in titles  # private items stay visible in local memory, isolated
    # Every active item is placed in exactly one DigitalMate memory section.
    placed = [item_id for section in memory["sections"] for item_id in section["item_ids"]]
    assert sorted(placed) == sorted(item["id"] for item in transfer["items"])
    assert memory["stats"]["items"] == len(transfer["items"])
    assert memory["source_assistant"] == source
    # Pure function matches endpoint output for the same transfer.
    with ctx.workspace.session() as session:
        obj = session.state.transfers[transfer_id]
        assert build_digitalmate_memory(obj)["profile"]["name"] == "Maya Chen"


def test_chinese_prompt_kits_and_parser_aliases() -> None:
    keys = {k.key for k in PROMPT_KITS}
    assert {"canonical-zh", "kimi", "doubao", "qwen", "yuanbao", "wenxiaoyan", "xiaoyi"} <= keys
    text = """## 身份
- 用户是林薇，一名产品设计师，常驻深圳。
- 用户喜欢喝燕麦拿铁。（推断）

## 沟通偏好
- 用户希望先给结论，再给依据。

## 正在进行的项目
- 用户正在推进端侧记忆功能。

## 其他长期信息
- 用户周末喜欢去安静的咖啡店阅读。
"""
    parsed = parse_snapshot(text)
    sections = {c.section for c in parsed.candidates}
    assert {"Identity", "Communication preferences", "Ongoing projects", "Anything else durable"} <= sections
    inferred = [c for c in parsed.candidates if c.inferred]
    assert len(inferred) == 1 and "（推断）" not in inferred[0].statement and not inferred[0].default_checked
    assert len(parsed.candidates) == 5


def test_digitalmate_from_profile_and_backup_to_handoff(tmp_path: Path) -> None:
    ctx = make_ctx(tmp_path)
    onboarding.initialize(ctx)
    parsed = transfers.parse_preview(ctx, json.dumps(DM_PROFILE, ensure_ascii=False), "digitalmate")
    assert parsed["connector"] == "digitalmate"
    assert len(parsed["candidates"]) >= 5
    assert any(c["section"] == "Communication preferences" for c in parsed["candidates"])
    # DigitalMate Web backup envelope is extracted too
    backup = {"app": "digitalmate-web", "version": 1, "exportedAt": "2026-12-17T00:00:00Z", "data": {"digitalmate.web.v2.memoryProfile.v1": json.dumps(DM_PROFILE, ensure_ascii=False), "digitalmate.web.v2.messages.v1": "[]"}}
    assert extract_digitalmate_profile(backup)["name"] == "Lin Wei"
    accepted = [{**c, "source": "inferred" if c["inferred"] else "assistant"} for c in parsed["candidates"] if c["default_checked"]]
    result = transfers.build_transfer(
        ctx,
        raw_markdown=json.dumps(backup, ensure_ascii=False),
        source_assistant="digitalmate",
        accepted=accepted,
        handoff=PackRequest(destination="jiuwenswarm", purpose="Onboarding DigitalMate", pack_type="personal", budget_value=2000),
    )
    # only the converted profile snapshot is stored, not the whole backup
    assert "digitalmate.web.v2.messages" not in result["raw_markdown"]
    assert "Lin Wei" in result["raw_markdown"]
    pack = result["packs"][0]
    _fn, _media, profile_json = transfers.export_handoff_to_target(ctx, result["id"], pack["id"], "digitalmate")
    profile = json.loads(profile_json)
    assert profile["name"] == "Lin Wei" and profile["headline"]
    assert len(profile["sections"]) >= 2 and profile["summary"]
    _fn, _media, md = transfers.export_handoff_to_target(ctx, result["id"], pack["id"], "jiuwenswarm")
    assert "## Portmemo handoff" in md and "Reference context supplied by the user" in md
    _fn, _media, chat_md = transfers.export_handoff_to_target(ctx, result["id"], pack["id"], "digitalmate-chat")
    assert chat_md.startswith("Portmemo handoff context") and "Portmemo context pack" in chat_md
    assert len(chat_md.encode("utf-8")) <= 30_000
    # oversized packs are rejected with a clear, actionable code (native message.send limit is 32 KiB)
    from types import SimpleNamespace

    from portmemo.connectors.digitalmate import build_digitalmate_chat_handoff

    with pytest.raises(ValueError, match="smaller budget"):
        build_digitalmate_chat_handoff(SimpleNamespace(title="Big"), SimpleNamespace(content="x" * 31_000))
    # integration through HTTP + jiuwenswarm filesystem source
    jiuwen = tmp_path / "jiuwenswarm_home"
    (jiuwen / "profile" / "agent" / "workspace" / "memory" / "atlas").mkdir(parents=True)
    (jiuwen / "profile" / "agent" / "workspace" / "USER.md").write_text("# User\n- Prefers concise answers and written summaries.\n", encoding="utf-8")
    (jiuwen / "profile" / "agent" / "workspace" / "memory" / "atlas" / "MEMORY.md").write_text("# Memory\n- Atlas pricing redesign launches in Q2.\n", encoding="utf-8")
    import os

    os.environ["PORTMEMO_JIUWENSWARM_HOME"] = str(jiuwen)
    try:
        client = TestClient(create_app(ctx), base_url="http://127.0.0.1:8765")
        res = client.get("/api/connectors/jiuwenswarm/read")
        assert res.status_code == 200
        body = res.json()
        assert "USER.md" in body["files"] and "Atlas pricing redesign" in body["raw_markdown"]
        parsed_j = transfers.parse_preview(ctx, body["raw_markdown"], "jiuwenswarm")
        assert len(parsed_j["candidates"]) == 2
        exp = client.get(f"/api/transfers/{result['id']}/handoffs/{pack['id']}/export/digitalmate")
        assert exp.status_code == 200 and exp.json()["name"] == "Lin Wei"
        exp2 = client.get(f"/api/transfers/{result['id']}/handoffs/{pack['id']}/export/jiuwenswarm")
        assert exp2.status_code == 200 and "Portmemo handoff" in exp2.text
        delivered = client.post(f"/api/transfers/{result['id']}/handoffs/{pack['id']}/deliver/jiuwenswarm", json={}, headers={"X-Portmemo-Client": "web"})
        assert delivered.status_code == 200, delivered.text
        info = delivered.json()
        assert info["delivered"] is True and info["target"] == "jiuwenswarm" and info["backup"]
        user_after = (jiuwen / "profile" / "agent" / "workspace" / "USER.md").read_text(encoding="utf-8")
        assert "Prefers concise answers" in user_after and "## Portmemo handoff" in user_after and "<!-- end Portmemo handoff -->" in user_after
        assert Path(info["backup"]).is_file()
    finally:
        os.environ.pop("PORTMEMO_JIUWENSWARM_HOME", None)
