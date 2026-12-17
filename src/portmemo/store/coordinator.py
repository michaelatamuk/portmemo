"""Cross-process coordinator: OS lock, journaled transactions, recovery, and disposable index."""

from __future__ import annotations

import json
import os
import re
import threading
import time
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from portmemo.core.clock import Clock, iso
from portmemo.core.errors import IntegrityError, LockTimeoutError
from portmemo.core.models import AppSettings, Profile, TokenRecord, Transfer
from portmemo.store import index as index_mod
from portmemo.store.audit import make_event
from portmemo.store.files import atomic_write_text, safe_delete
from portmemo.store.paths import HomePaths
from portmemo.store.serialize import DurableState, load_state, serialize_state

_MAX_JOURNAL_BYTES = 48 * 1024 * 1024
_OP_PATHS = (
    re.compile(r"^state/(?:profile|tokens|settings|revision)\.json$"),
    re.compile(r"^state/audit\.jsonl$"),
    re.compile(r"^vault/transfers/tr_[a-f0-9]{12,32}\.json$"),
)
_PROCESS_LOCKS: dict[str, threading.RLock] = {}
_PROCESS_LOCKS_GUARD = threading.Lock()


def _thread_lock_for(home: Path) -> threading.RLock:
    key = str(home.resolve())
    with _PROCESS_LOCKS_GUARD:
        if key not in _PROCESS_LOCKS:
            _PROCESS_LOCKS[key] = threading.RLock()
        return _PROCESS_LOCKS[key]


class _OsFileLock:
    def __init__(self, path: Path, timeout: float):
        self.path = path
        self.timeout = max(0.1, timeout)
        self.fd: int | None = None

    def acquire(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.fd = os.open(str(self.path), os.O_RDWR | os.O_CREAT, 0o600)
        if os.fstat(self.fd).st_size == 0:
            os.write(self.fd, b"0")
        deadline = time.monotonic() + self.timeout
        while True:
            try:
                self._try_lock()
                return
            except OSError:
                if time.monotonic() >= deadline:
                    os.close(self.fd)
                    self.fd = None
                    raise LockTimeoutError("Portmemo is busy in another process. Try again in a moment.") from None
                time.sleep(0.04)

    def _try_lock(self) -> None:
        assert self.fd is not None
        if os.name == "nt":  # pragma: no cover
            import msvcrt

            os.lseek(self.fd, 0, os.SEEK_SET)
            getattr(msvcrt, "locking")(self.fd, getattr(msvcrt, "LK_NBLCK"), 1)
        else:
            import fcntl

            getattr(fcntl, "flock")(self.fd, getattr(fcntl, "LOCK_EX") | getattr(fcntl, "LOCK_NB"))

    def release(self) -> None:
        if self.fd is None:
            return
        try:
            if os.name == "nt":  # pragma: no cover
                import msvcrt

                os.lseek(self.fd, 0, os.SEEK_SET)
                getattr(msvcrt, "locking")(self.fd, getattr(msvcrt, "LK_UNLCK"), 1)
            else:
                import fcntl

                getattr(fcntl, "flock")(self.fd, getattr(fcntl, "LOCK_UN"))
        except OSError:
            pass
        finally:
            os.close(self.fd)
            self.fd = None


def _validate_op_path(path: str) -> str:
    if not isinstance(path, str) or "\\" in path or ".." in path or path.startswith("/") or ":" in path:
        raise IntegrityError("Journal contains an invalid path.")
    if not any(pattern.match(path) for pattern in _OP_PATHS):
        raise IntegrityError("Journal contains an unsupported path.")
    return path


def _original_managed_files(paths: HomePaths) -> dict[str, str]:
    original: dict[str, str] = {}
    for name in ("profile.json", "tokens.json", "settings.json", "audit.jsonl"):
        file = paths.state_file(name)
        if file.exists():
            original[f"state/{name}"] = file.read_text(encoding="utf-8", errors="replace")
    if paths.transfers.is_dir():
        for file in sorted(paths.transfers.glob("*.json")):
            rel = f"vault/transfers/{file.name}"
            try:
                _validate_op_path(rel)
            except IntegrityError:
                continue
            original[rel] = file.read_text(encoding="utf-8", errors="replace")
    return original


class Session:
    """Unit-of-work bound to one lock acquisition."""

    def __init__(self, workspace: Workspace, state: DurableState, original: dict[str, str]):
        self.ws = workspace
        self.state = state
        self._original = original
        self.dirty = False

    def save_transfer(self, transfer: Transfer) -> None:
        self.state.transfers[transfer.id] = transfer
        self.dirty = True

    def delete_transfer(self, transfer_id: str) -> None:
        if transfer_id in self.state.transfers:
            del self.state.transfers[transfer_id]
            self.dirty = True

    def set_tokens(self, tokens: list[TokenRecord]) -> None:
        self.state.tokens = list(tokens)
        self.dirty = True

    def set_profile(self, profile: Profile) -> None:
        self.state.profile = profile
        self.dirty = True

    def set_settings(self, settings: AppSettings) -> None:
        self.state.settings = settings
        self.dirty = True

    def add_audit(self, event_type: str, actor: str, data: dict[str, Any] | None = None) -> None:
        previous = self.state.audit[-1] if self.state.audit else None
        event = make_event(previous, event_type=event_type, actor=actor, at=iso(self.ws.clock.now()), data=data or {})
        self.state.audit.append(event)
        self.dirty = True


class Workspace:
    def __init__(
        self,
        home: str | Path,
        clock: Clock | None = None,
        *,
        lock_timeout: float = 8.0,
        fault_after_op: int | None = None,
    ):
        self.paths = HomePaths.at(home)
        self.clock = clock or Clock()
        self.lock_timeout = lock_timeout
        self.fault_after_op = fault_after_op
        self._thread_lock = _thread_lock_for(self.paths.home)
        self.paths.ensure_dirs()

    @contextmanager
    def _locked(self) -> Iterator[None]:
        with self._thread_lock:
            os_lock = _OsFileLock(self.paths.lock, self.lock_timeout)
            os_lock.acquire()
            try:
                yield
            finally:
                os_lock.release()

    @contextmanager
    def session(self) -> Iterator[Session]:
        with self._locked():
            self._recover_locked()
            state = load_state(self.paths)
            self._ensure_index_locked(state)
            session = Session(self, state, _original_managed_files(self.paths))
            yield session
            if session.dirty:
                self._commit_locked(session)

    def _rebuild_index(self, state: DurableState) -> None:
        index_mod.rebuild_index(self.paths, state.transfers, data_revision=state.revision, warnings=state.warnings)

    def _ensure_index_locked(self, state: DurableState) -> None:
        if index_mod.index_revision(self.paths) != state.revision:
            self._rebuild_index(state)

    def reindex(self) -> dict[str, Any]:
        with self._locked():
            self._recover_locked()
            state = load_state(self.paths)
            self._rebuild_index(state)
            return {"revision": state.revision, "transfers": len(state.transfers), "warnings": state.warnings}

    def _journal_ops(self, session: Session) -> list[dict[str, Any]]:
        new_files = serialize_state(session.state)
        new_revision = session.state.revision + 1
        new_files["state/revision.json"] = (
            json.dumps({"revision": new_revision, "updated_at": iso(self.clock.now())}, sort_keys=True) + "\n"
        )
        ops: list[dict[str, Any]] = []
        for path in sorted(set(session._original) | set(new_files)):
            if path in new_files:
                if session._original.get(path) != new_files[path]:
                    ops.append({"action": "write", "path": path, "content": new_files[path]})
            else:
                ops.append({"action": "delete", "path": path})
        return ops

    def _commit_locked(self, session: Session) -> None:
        ops = self._journal_ops(session)
        if not ops:
            session.dirty = False
            return
        new_revision = session.state.revision + 1
        journal = {"version": 1, "revision": new_revision, "ops": ops}
        journal_text = json.dumps(journal, ensure_ascii=False)
        if len(journal_text.encode("utf-8")) > _MAX_JOURNAL_BYTES:
            raise IntegrityError("Transaction is too large to journal.")
        atomic_write_text(self.paths.journal, journal_text)
        self._apply_journal_ops(ops, use_fault=True)
        fresh = load_state(self.paths)
        index_mod.rebuild_index(self.paths, fresh.transfers, data_revision=new_revision, warnings=fresh.warnings)
        safe_delete(self.paths.journal)
        session.state.revision = new_revision
        session.dirty = False

    def _apply_journal_ops(self, ops: list[dict[str, Any]], *, use_fault: bool) -> None:
        for number, op in enumerate(ops, start=1):
            rel = _validate_op_path(op.get("path", ""))
            target = self.paths.resolve_rel(rel)
            action = op.get("action")
            if action == "write":
                content = op.get("content")
                if not isinstance(content, str):
                    raise IntegrityError("Journal write op has no content.")
                atomic_write_text(target, content)
            elif action == "delete":
                safe_delete(target)
            else:
                raise IntegrityError("Journal op has an unknown action.")
            if use_fault and self.fault_after_op is not None and number >= self.fault_after_op:
                raise RuntimeError(f"injected fault after journal op {number}")

    def _recover_locked(self) -> bool:
        journal_path = self.paths.journal
        if not journal_path.exists():
            return False
        raw = journal_path.read_text(encoding="utf-8", errors="replace")
        if len(raw.encode("utf-8")) > _MAX_JOURNAL_BYTES:
            raise IntegrityError("Recovery journal is too large.")
        try:
            journal = json.loads(raw)
        except ValueError as exc:
            raise IntegrityError("Recovery journal is corrupted.") from exc
        if not isinstance(journal, dict) or journal.get("version") != 1 or not isinstance(journal.get("ops"), list):
            raise IntegrityError("Recovery journal has an unsupported shape.")
        ops = journal["ops"]
        if len(ops) > 20000:
            raise IntegrityError("Recovery journal has too many operations.")
        self._apply_journal_ops(ops, use_fault=False)
        state = load_state(self.paths)
        index_mod.rebuild_index(self.paths, state.transfers, data_revision=state.revision, warnings=state.warnings)
        safe_delete(journal_path)
        return True

    def has_journal(self) -> bool:
        return self.paths.journal.exists()


__all__ = ["Session", "Workspace"]
