"""Pydantic request models for the transfer-first HTTP API."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from portmemo.application.transfers import AcceptedCandidate
from portmemo.core.packs import PackRequest


class OnboardingRequest(BaseModel):
    demo: bool = False


class ParseRequest(BaseModel):
    raw_markdown: str
    assistant: str | None = None


class BuildTransferRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    raw_markdown: str
    source_assistant: str
    accepted: list[AcceptedCandidate] = Field(default_factory=list)
    handoff: PackRequest
    title: str | None = None


class RenameRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str


class BackupRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    password: str


class RestoreRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    envelope: dict[str, Any] | str
    password: str
    confirm: str | None = None
