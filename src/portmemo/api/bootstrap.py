"""Composition helpers exposed to interfaces (CLI / MCP) without leaking lower layers."""

from __future__ import annotations

from portmemo.application.context import AppContext
from portmemo.application.context import build_context as _build_context
from portmemo.config import Settings, load_settings


def build_context(settings: Settings | None = None, *, clock=None, home: str | None = None) -> AppContext:
    return _build_context(settings or load_settings(), clock=clock, home=home)


__all__ = ["AppContext", "Settings", "build_context", "load_settings"]
