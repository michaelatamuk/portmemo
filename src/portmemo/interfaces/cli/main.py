"""Portmemo CLI: serve, init, import, handoff, export, backup/restore, mcp, status."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Any

import typer

from portmemo.api.app import create_app
from portmemo.api.bootstrap import AppContext, build_context, load_settings
from portmemo.application import backup, export, onboarding, transfers
from portmemo.application.context import request_fingerprint
from portmemo.application.transfers import AcceptedCandidate
from portmemo.config import Settings, validate_bind_settings
from portmemo.core.errors import PortmemoError
from portmemo.core.packs import PackRequest

app = typer.Typer(add_completion=False, help="Portmemo — hand off your AI context without building another memory.")
mcp_app = typer.Typer(help="MCP server (stdio).")
app.add_typer(mcp_app, name="mcp")


def _fail(exc: Exception) -> None:
    typer.echo(f"Error: {exc}", err=True)
    raise typer.Exit(code=1)


def _ctx(home: str | None = None) -> AppContext:
    return build_context(load_settings(), home=home)


@app.command()
def serve(
    host: str = typer.Option("127.0.0.1", help="Bind host (default loopback)."),
    port: int = typer.Option(8765, help="Port."),
    no_mcp: bool = typer.Option(False, help="Disable the MCP endpoint."),
) -> None:
    """Run the local API + web UI + MCP endpoint (single worker)."""
    import uvicorn

    from portmemo.interfaces.mcp.server import build_http_mcp

    settings = load_settings()
    settings = Settings(**{**settings.__dict__, "host": host, "port": port, "home": settings.home})
    errors = validate_bind_settings(settings)
    if errors:
        for error in errors:
            typer.echo(f"Error: {error}", err=True)
        raise typer.Exit(code=1)
    if not settings.bind_is_loopback:
        typer.echo("Warning: remote/LAN exposure is enabled. Prefer a TLS tunnel or reverse proxy.", err=True)
    ctx = build_context(settings)
    mcp_asgi = lifespan = None
    if not no_mcp:
        mcp_asgi, lifespan = build_http_mcp(ctx)
    application = create_app(ctx, mcp_app=mcp_asgi, mcp_lifespan=lifespan)
    typer.echo(f"Portmemo: http://{host}:{port}  (Ctrl+C to stop)")
    uvicorn.run(application, host=host, port=port, workers=1, access_log=False, log_level="warning")


@app.command()
def init(demo: bool = typer.Option(False, "--demo", help="Seed a fictional demo transfer."), home: str | None = typer.Option(None, "--home")) -> None:
    """Create the local Portmemo workspace (optionally with fictional demo data)."""
    try:
        result = onboarding.initialize(_ctx(home), demo=demo)
    except PortmemoError as exc:
        _fail(exc)
        return
    typer.echo(json.dumps(result))


@app.command()
def status(home: str | None = typer.Option(None, "--home")) -> None:
    """Show local status and metrics (no network)."""
    data = onboarding.app_status(_ctx(home))
    typer.echo(json.dumps({"initialized": data["initialized"], "home": data["home"], "metrics": data["metrics"], "warnings": data["warnings"]}, indent=2))


@app.command("import")
def import_snapshot(
    file: Path = typer.Argument(..., exists=True, dir_okay=False, help="Markdown snapshot from the old assistant."),
    source: str = typer.Option("generic", "--from", help="Source assistant key: chatgpt, claude, gemini, meta-muse, copilot, generic."),
    destination: str = typer.Option("claude", "--to", help="Destination: chatgpt, claude, gemini, meta-muse, copilot, generic."),
    purpose: str = typer.Option("New work project", "--purpose"),
    pack_type: str = typer.Option("work", "--type", help="work or personal."),
    budget: int = typer.Option(1500, "--budget"),
    accept: bool = typer.Option(False, "--accept-ready", help="Persist the transfer with default-checked candidates and build the handoff."),
    title: str | None = typer.Option(None, "--title"),
    home: str | None = typer.Option(None, "--home"),
) -> None:
    """Parse a snapshot; with --accept-ready build a transfer + first handoff (explicit choice)."""
    ctx = _ctx(home)
    raw = file.read_text(encoding="utf-8")
    try:
        parsed = transfers.parse_preview(ctx, raw, source)
        if not accept:
            typer.echo(json.dumps({"candidates": len(parsed["candidates"]), "ready": parsed["stats"]["default_checked"], "needs_review": parsed["stats"]["needs_review"], "warnings": parsed["warnings"], "note": "Dry run: nothing saved. Re-run with --accept-ready or use the web UI to review."}, indent=2))
            return
        accepted = [AcceptedCandidate.model_validate({**c, "source": "inferred" if c["inferred"] else "assistant"}) for c in parsed["candidates"] if c["default_checked"]]
        request = PackRequest(destination=destination, purpose=purpose, pack_type=pack_type, budget_value=budget)
        result = transfers.build_transfer(ctx, raw_markdown=raw, source_assistant=source, accepted=accepted, handoff=request, title=title, actor="cli")
    except Exception as exc:  # noqa: BLE001
        _fail(exc)
        return
    pack = result["packs"][0]
    typer.echo(f"Built transfer {result['id']} with {len(result['items'])} items and handoff {pack['id']} (~{pack['estimated_tokens']} tokens).")
    typer.echo("--- handoff ---")
    typer.echo(pack["content"])


@app.command()
def handoff(
    transfer_id: str = typer.Argument(..., help="Transfer id (tr_...)."),
    destination: str = typer.Option("generic", "--to"),
    purpose: str = typer.Option("New work project", "--purpose"),
    pack_type: str = typer.Option("work", "--type"),
    budget: int = typer.Option(1500, "--budget"),
    allow_sensitive: bool = typer.Option(False, "--allow-sensitive"),
    out: Path | None = typer.Option(None, "--out", help="Write the handoff Markdown to this file."),
    save: bool = typer.Option(False, "--save", help="Also save the handoff in the transfer session."),
    home: str | None = typer.Option(None, "--home"),
) -> None:
    """Generate a fresh handoff pack from an existing transfer session."""
    ctx = _ctx(home)
    request = PackRequest(destination=destination, purpose=purpose, pack_type=pack_type, budget_value=budget, allow_sensitive=allow_sensitive)
    try:
        if save:
            pack = transfers.create_handoff(ctx, transfer_id, request, source="cli", actor="cli")
            content = pack["content"]
            typer.echo(f"Saved handoff {pack['id']} (~{pack['estimated_tokens']} tokens).")
        else:
            preview = transfers.preview_handoff(ctx, transfer_id, request)
            content = preview["content"]
            typer.echo(f"~{preview['estimated_tokens']} tokens", err=True)
    except Exception as exc:  # noqa: BLE001
        _fail(exc)
        return
    if out is not None:
        out.write_text(content, encoding="utf-8", newline="\n")
        typer.echo(f"Wrote {out}")
    else:
        typer.echo(content)


@app.command("export")
def export_cmd(
    out: Path = typer.Option(Path("portmemo-export"), "--out", help="Output file or directory."),
    fmt: str = typer.Option("json", "--format", help="json or markdown"),
    home: str | None = typer.Option(None, "--home"),
) -> None:
    """Export all transfer sessions (JSON or readable Markdown)."""
    try:
        filename, _media, body = export.export_transfers(_ctx(home), "markdown" if fmt in ("md", "markdown") else "json", actor="cli")
    except Exception as exc:  # noqa: BLE001
        _fail(exc)
        return
    target = out if out.suffix else out / filename
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(body, encoding="utf-8", newline="\n")
    typer.echo(f"Wrote {target}")


@app.command()
def backup_cmd(
    out: Path = typer.Option(..., "--out"),
    password_env: str = typer.Option("PORTMEMO_BACKUP_PASSWORD", "--password-env"),
    home: str | None = typer.Option(None, "--home"),
) -> None:
    """Write a password-encrypted backup of all transfer sessions."""
    password = os.environ.get(password_env, "")
    try:
        _filename, _media, body = backup.create_backup(_ctx(home), password, actor="cli")
    except Exception as exc:  # noqa: BLE001
        _fail(exc)
        return
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(body, encoding="utf-8", newline="\n")
    typer.echo(f"Wrote encrypted backup {out}")


@app.command()
def restore(
    file: Path = typer.Argument(..., exists=True, dir_okay=False),
    password_env: str = typer.Option("PORTMEMO_BACKUP_PASSWORD", "--password-env"),
    confirm: str = typer.Option("", "--confirm", help="Must be 'replace'."),
    home: str | None = typer.Option(None, "--home"),
) -> None:
    """Restore an encrypted backup over all current transfer sessions (revokes tokens, resets AI settings)."""
    password = os.environ.get(password_env, "")
    try:
        result = backup.restore_backup(_ctx(home), file.read_text(encoding="utf-8"), password, confirm=confirm, actor="cli")
    except Exception as exc:  # noqa: BLE001
        _fail(exc)
        return
    typer.echo(json.dumps(result, indent=2))


@app.command()
def doctor(home: str | None = typer.Option(None, "--home")) -> None:
    """Check Python, workspace, index and build presence."""
    ctx = _ctx(home)
    info = onboarding.app_status(ctx)
    typer.echo(json.dumps({"python": sys.version.split()[0], "version": info["version"], "home": info["home"], "initialized": info["initialized"], "warnings": len(info["warnings"])}, indent=2))


@app.command("reindex")
def reindex_cmd(home: str | None = typer.Option(None, "--home")) -> None:
    """Rebuild the disposable SQLite index from files."""
    typer.echo(json.dumps(_ctx(home).workspace.reindex(), indent=2))


@mcp_app.command("stdio")
def mcp_stdio(
    transfer: str | None = typer.Option(None, "--transfer", help="Transfer id (default: most recently built)."),
    allow_sensitive: bool = typer.Option(False, "--allow-sensitive", help="Allow sensitive (never private) items when searching."),
    home: str | None = typer.Option(None, "--home"),
) -> None:
    """Run the MCP server over stdio for Claude Desktop/Code, Cursor or Codex."""
    import anyio

    from portmemo.interfaces.mcp.server import build_mcp_server, stdio_principal_from_args

    ctx = _ctx(home)
    try:
        principal = stdio_principal_from_args(ctx, transfer, allow_sensitive=allow_sensitive)
    except Exception as exc:  # noqa: BLE001
        _fail(exc)
        return
    server = build_mcp_server(ctx, stdio_principal=principal)
    anyio.run(server.run_stdio_async)


def main() -> None:
    app()


__all__ = ["app", "main"]
