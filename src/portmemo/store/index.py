"""Disposable SQLite index of transfer sessions, rebuilt after every committed mutation."""

from __future__ import annotations

import json
import os
import sqlite3
from pathlib import Path

from portmemo.core.models import Transfer
from portmemo.store.paths import HomePaths

INDEX_VERSION = 2


def _connect(path: Path) -> sqlite3.Connection:
    conn = sqlite3.connect(str(path), timeout=10)
    conn.row_factory = sqlite3.Row
    return conn


def index_revision(paths: HomePaths) -> int | None:
    if not paths.index_file.exists():
        return None
    try:
        conn = _connect(paths.index_file)
        try:
            version = conn.execute("SELECT value FROM meta WHERE key='index_version'").fetchone()
            revision = conn.execute("SELECT value FROM meta WHERE key='data_revision'").fetchone()
        finally:
            conn.close()
    except sqlite3.Error:
        return None
    if version is None or revision is None or int(version["value"]) != INDEX_VERSION:
        return None
    try:
        return int(revision["value"])
    except (TypeError, ValueError):
        return None


def rebuild_index(
    paths: HomePaths,
    transfers: dict[str, Transfer],
    *,
    data_revision: int,
    warnings: list[dict[str, str]] | None = None,
) -> None:
    paths.index_dir.mkdir(parents=True, exist_ok=True)
    temp = paths.index_dir / f".tmp-index-{os.getpid()}.sqlite3"
    if temp.exists():
        temp.unlink()
    conn = _connect(temp)
    try:
        conn.executescript(
            """
            PRAGMA journal_mode=OFF;
            PRAGMA synchronous=OFF;
            CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
            CREATE TABLE transfers (
              id TEXT PRIMARY KEY, title TEXT NOT NULL, source TEXT NOT NULL, status TEXT NOT NULL,
              items INTEGER NOT NULL, packs INTEGER NOT NULL, created_at TEXT NOT NULL, updated_at TEXT NOT NULL
            );
            CREATE TABLE items (
              id TEXT PRIMARY KEY, transfer_id TEXT NOT NULL, kind TEXT NOT NULL, scope TEXT NOT NULL,
              sensitivity TEXT NOT NULL, subject TEXT NOT NULL, statement TEXT NOT NULL, tags TEXT NOT NULL
            );
            """
        )
        for transfer in sorted(transfers.values(), key=lambda t: t.id):
            conn.execute(
                "INSERT INTO transfers VALUES (?,?,?,?,?,?,?,?)",
                (
                    transfer.id,
                    transfer.title,
                    transfer.source_assistant.value,
                    transfer.status.value,
                    len(transfer.items),
                    len(transfer.packs),
                    transfer.created_at,
                    transfer.updated_at,
                ),
            )
            for item in transfer.items:
                conn.execute(
                    "INSERT OR REPLACE INTO items VALUES (?,?,?,?,?,?,?,?)",
                    (
                        item.id,
                        transfer.id,
                        item.kind.value,
                        item.scope,
                        item.sensitivity.value,
                        item.subject,
                        item.statement,
                        json.dumps(item.tags, ensure_ascii=False),
                    ),
                )
        conn.executemany(
            "INSERT INTO meta VALUES (?, ?)",
            [
                ("index_version", str(INDEX_VERSION)),
                ("data_revision", str(data_revision)),
                ("warnings", json.dumps(warnings or [], ensure_ascii=False)),
            ],
        )
        conn.commit()
    finally:
        conn.close()
    os.replace(temp, paths.index_file)
    for suffix in ("-wal", "-shm", "-journal"):
        sidecar = Path(str(paths.index_file) + suffix)
        if sidecar.exists():
            try:
                sidecar.unlink()
            except OSError:
                pass


def index_warnings(paths: HomePaths) -> list[dict[str, str]]:
    if not paths.index_file.exists():
        return []
    try:
        conn = _connect(paths.index_file)
        try:
            row = conn.execute("SELECT value FROM meta WHERE key='warnings'").fetchone()
        finally:
            conn.close()
        return json.loads(row["value"]) if row else []
    except (sqlite3.Error, ValueError, TypeError):
        return []


def query_transfer_ids(paths: HomePaths, *, status: str | None = None, q: str = "") -> list[str]:
    """Indexed listing/filter (transfers are still loaded from files for full content)."""
    if not paths.index_file.exists():
        return []
    clauses: list[str] = []
    params: list[object] = []
    if status:
        clauses.append("status = ?")
        params.append(status)
    sql = "SELECT id FROM transfers"
    if clauses:
        sql += " WHERE " + " AND ".join(clauses)
    sql += " ORDER BY updated_at DESC, id DESC"
    try:
        conn = _connect(paths.index_file)
        try:
            rows = conn.execute(sql, params).fetchall()
        finally:
            conn.close()
    except sqlite3.Error:
        return []
    ids = [row["id"] for row in rows]
    if q.strip():
        wanted = q.strip().lower()
        conn = _connect(paths.index_file)
        try:
            rows = conn.execute("SELECT DISTINCT transfer_id FROM items").fetchall()
            item_ids = {row["transfer_id"] for row in rows}
        finally:
            conn.close()
        return [tid for tid in ids if tid in item_ids]
    return ids
