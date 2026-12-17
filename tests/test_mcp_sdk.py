"""End-to-end MCP test using the official Python SDK streamable-HTTP client against a real server process."""

from __future__ import annotations

import json
import os
import socket
import subprocess
import sys
import time
from pathlib import Path

import anyio
import httpx
import pytest
from mcp.client.session import ClientSession
from mcp.client.streamable_http import create_mcp_http_client, streamable_http_client

from portmemo.application import onboarding, tokens, transfers
from portmemo.application.context import build_context
from portmemo.config import Settings
from portmemo.core.clock import FixedClock
from portmemo.core.models import TokenCreate


def _free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def _make_home(tmp_path: Path, port: int):
    ctx = build_context(Settings(home=tmp_path, port=port), clock=FixedClock("2026-12-17T10:00:00+00:00"))
    onboarding.initialize(ctx, demo=True)
    transfer = transfers.list_transfers(ctx)[0]
    created = tokens.create_token(ctx, TokenCreate(label="sdk-client-test", transfer_id=transfer["id"]))
    return ctx, transfer["id"], created["raw_token"], created["token"]["id"]


async def _sdk_roundtrip(url: str, raw_token: str) -> dict:
    async with create_mcp_http_client(headers={"Authorization": f"Bearer {raw_token}"}) as http_client:
        async with streamable_http_client(url, http_client=http_client) as (read, write):
            async with ClientSession(read, write) as session:
                init = await session.initialize()
                tools = await session.list_tools()
                context_result = await session.call_tool(
                    "get_context", {"purpose": "New work project", "destination": "digitalmate", "budget": 700}
                )
                search_result = await session.call_tool("search_items", {"query": "Atlas"})
    def text_of(result):
        blocks = getattr(result, "content", []) or []
        return "\n".join(getattr(block, "text", "") for block in blocks)

    return {
        "server": init.server_info.name if init.server_info else "",
        "tools": [tool.name for tool in tools.tools],
        "context": text_of(context_result),
        "search": text_of(search_result),
    }


def test_mcp_sdk_client_http_roundtrip_and_revoke(tmp_path: Path) -> None:
    port = _free_port()
    ctx, transfer_id, raw_token, token_id = _make_home(tmp_path, port)
    env = {k: v for k, v in os.environ.items() if k.upper() != "PYTHONPATH"}
    env.update({"PORTMEMO_HOME": str(tmp_path), "PORTMEMO_HOST": "127.0.0.1", "PORTMEMO_PORT": str(port), "PYTHONUTF8": "1"})
    server = subprocess.Popen(
        [sys.executable, "-m", "portmemo", "serve", "--host", "127.0.0.1", "--port", str(port)],
        cwd=str(Path(__file__).resolve().parents[1]),
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        base = f"http://127.0.0.1:{port}"
        for _ in range(80):
            try:
                if httpx.get(base + "/api/health", timeout=1).status_code == 200:
                    break
            except httpx.HTTPError:
                pass
            time.sleep(0.25)
        else:
            raise AssertionError("server did not start for MCP SDK test")

        result = anyio.run(_sdk_roundtrip, base + "/mcp", raw_token)
        assert result["server"] == "portmemo"
        assert set(result["tools"]) == {"get_context", "search_items"}
        context_payload = json.loads(result["context"])
        assert "Portmemo context pack" in context_payload["content"]
        assert context_payload["item_count"] >= 1
        items = transfers.get_transfer(ctx, transfer_id)["items"]
        private_ids = {item["id"] for item in items if item["sensitivity"] == "private"}
        sensitive_ids = {item["id"] for item in items if item["sensitivity"] == "sensitive"}
        assert private_ids and private_ids.isdisjoint(context_payload["item_ids"])
        assert sensitive_ids.isdisjoint(context_payload["item_ids"])
        search_payload = json.loads(result["search"])
        assert search_payload["count"] >= 1
        assert any("Atlas" in item["statement"] for item in search_payload["results"])
        assert private_ids.isdisjoint({item["id"] for item in search_payload["results"]})

        # Revocation takes effect immediately for the same SDK client flow (new session).
        tokens.revoke_token(ctx, token_id)
        with pytest.raises(Exception):
            anyio.run(_sdk_roundtrip, base + "/mcp", raw_token)
    finally:
        server.terminate()
        try:
            server.wait(timeout=8)
        except subprocess.TimeoutExpired:
            server.kill()
