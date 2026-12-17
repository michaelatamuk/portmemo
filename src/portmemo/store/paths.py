"""Fixed home layout for transfer sessions. Request values never become path components."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from portmemo.core.ids import validate_id

MANAGED_STATE_FILES = (
    "profile.json",
    "tokens.json",
    "settings.json",
    "audit.jsonl",
    "revision.json",
)


def _chmod(path: Path, mode: int) -> None:
    try:
        os.chmod(path, mode)
    except OSError:  # pragma: no cover
        pass


@dataclass(frozen=True)
class HomePaths:
    home: Path

    @classmethod
    def at(cls, home: str | Path) -> HomePaths:
        return cls(Path(home).expanduser().resolve())

    @property
    def state(self) -> Path:
        return self.home / "state"

    @property
    def vault(self) -> Path:
        return self.home / "vault"

    @property
    def transfers(self) -> Path:
        return self.vault / "transfers"

    @property
    def index_dir(self) -> Path:
        return self.home / "index"

    @property
    def index_file(self) -> Path:
        return self.index_dir / "portmemo.sqlite3"

    @property
    def journal(self) -> Path:
        return self.state / "journal.json"

    @property
    def lock(self) -> Path:
        return self.state / ".lock"

    def state_file(self, name: str) -> Path:
        if name not in MANAGED_STATE_FILES:
            raise ValueError(f"not a managed state file: {name}")
        return self.state / name

    def transfer_file(self, transfer_id: str) -> Path:
        return self.transfers / f"{validate_id(transfer_id, 'tr')}.json"

    def ensure_dirs(self) -> None:
        for directory in (self.home, self.state, self.vault, self.transfers, self.index_dir):
            directory.mkdir(parents=True, exist_ok=True)
            _chmod(directory, 0o700)

    def resolve_rel(self, rel_path: str) -> Path:
        if not isinstance(rel_path, str) or not rel_path or "\\" in rel_path or rel_path.startswith("/"):
            raise ValueError("invalid relative path")
        parts = rel_path.split("/")
        if any(part in ("", ".", "..") for part in parts) or ":" in rel_path:
            raise ValueError("invalid relative path")
        if not ((parts[0] == "state" and len(parts) == 2) or (parts[0] == "vault" and len(parts) == 3)):
            raise ValueError("path outside managed directories")
        target = (self.home / Path(*parts)).resolve()
        if self.home.resolve() not in target.parents:
            raise ValueError("path escapes home")
        return target
