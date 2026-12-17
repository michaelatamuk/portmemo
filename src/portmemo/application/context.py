"""Composition root: one AppContext per process, carrying settings, workspace, clock and nonces."""

from __future__ import annotations

import hashlib
import json
import secrets
import threading
import time
from dataclasses import dataclass, field
from datetime import UTC, date, datetime

from portmemo.config import Settings, load_settings
from portmemo.core.clock import Clock, FixedClock, iso
from portmemo.core.models import Profile
from portmemo.store.coordinator import Workspace

PRIVATE_NONCE_TTL_SECONDS = 600


@dataclass(frozen=True)
class _NonceEntry:
    request_hash: str
    private_ids: frozenset[str]
    expires_at: float


class ConfirmationStore:
    """In-memory, single-use, short-lived nonces for including private memories in personal packs."""

    def __init__(self, ttl: int = PRIVATE_NONCE_TTL_SECONDS, max_entries: int = 256):
        self.ttl = ttl
        self.max_entries = max_entries
        self._entries: dict[str, _NonceEntry] = {}
        self._lock = threading.Lock()

    def _purge(self, now: float) -> None:
        expired = [key for key, entry in self._entries.items() if entry.expires_at <= now]
        for key in expired:
            self._entries.pop(key, None)
        while len(self._entries) > self.max_entries:
            self._entries.pop(next(iter(self._entries)))

    def issue(self, request_hash: str, private_ids: list[str]) -> str:
        nonce = secrets.token_urlsafe(24)
        now = time.monotonic()
        with self._lock:
            self._purge(now)
            self._entries[nonce] = _NonceEntry(
                request_hash=request_hash, private_ids=frozenset(private_ids), expires_at=now + self.ttl
            )
        return nonce

    def consume(self, nonce: str | None, request_hash: str, private_ids: list[str]) -> bool:
        if not nonce:
            return False
        now = time.monotonic()
        with self._lock:
            self._purge(now)
            entry = self._entries.get(nonce)
            if entry is None or entry.expires_at <= now:
                return False
            if entry.request_hash != request_hash or entry.private_ids != frozenset(private_ids):
                return False
            self._entries.pop(nonce, None)
            return True

    def clear(self) -> None:
        with self._lock:
            self._entries.clear()


def request_fingerprint(payload: dict[str, object]) -> str:
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


@dataclass
class AppContext:
    settings: Settings
    workspace: Workspace
    clock: Clock = field(default_factory=Clock)
    nonces: ConfirmationStore = field(default_factory=ConfirmationStore)

    def now(self) -> datetime:
        return self.clock.now().astimezone(UTC)

    def now_iso(self) -> str:
        return iso(self.clock.now())

    def today(self) -> date:
        return self.clock.now().astimezone(UTC).date()


def build_context(
    settings: Settings | None = None,
    *,
    clock: Clock | None = None,
    home: str | None = None,
) -> AppContext:
    resolved = settings or load_settings()
    if home is not None:
        resolved = Settings(**{**resolved.__dict__, "home": __import__("pathlib").Path(home).expanduser().resolve()})
    workspace = Workspace(resolved.home, clock or Clock(), lock_timeout=resolved.lock_timeout_seconds)
    return AppContext(settings=resolved, workspace=workspace, clock=clock or Clock())


def ensure_initialized(profile: Profile) -> None:
    from portmemo.core.errors import ConflictError

    if not profile.initialized:
        raise ConflictError("Create your Portmemo passport first.", code="not_initialized")


__all__ = [
    "AppContext",
    "ConfirmationStore",
    "FixedClock",
    "build_context",
    "ensure_initialized",
    "request_fingerprint",
]
