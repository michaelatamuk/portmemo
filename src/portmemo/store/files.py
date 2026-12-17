"""Filesystem primitives: UTF-8 reads, atomic 0600 writes, retrying replace, safe deletes."""

from __future__ import annotations

import os
import tempfile
import time
from pathlib import Path

from portmemo.core.errors import IntegrityError

_REPLACE_RETRIES = 8
_UTF8_BOM = b"\xef\xbb\xbf"


def normalize_lf(text: str) -> str:
    return (text or "").replace("\r\n", "\n").replace("\r", "\n")


def read_text(path: Path) -> str:
    """Read UTF-8 text, stripping a BOM if present."""
    data = path.read_bytes()
    if data.startswith(_UTF8_BOM):
        data = data[len(_UTF8_BOM) :]
    return data.decode("utf-8")


def _fsync_dir(directory: Path) -> None:
    try:
        fd = os.open(str(directory), os.O_RDONLY)
    except OSError:
        return
    try:
        os.fsync(fd)
    except OSError:
        pass
    finally:
        os.close(fd)


def replace_with_retry(source: Path, target: Path) -> None:
    last: Exception | None = None
    for attempt in range(_REPLACE_RETRIES):
        try:
            os.replace(source, target)
            return
        except PermissionError as exc:  # Windows AV / open handle
            last = exc
            time.sleep(0.02 * (attempt + 1))
    raise IntegrityError("Could not replace file; it may be open in another program.", details={"file": target.name}) from last


def atomic_write_text(path: Path, text: str, *, mode: int = 0o600) -> None:
    """Write a temp file in the same folder, fsync, then atomically replace the target."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(prefix=".tmp-", dir=str(path.parent))
    temp_path = Path(temp_name)
    try:
        if hasattr(os, "fchmod"):
            try:
                os.fchmod(fd, mode)
            except OSError:
                pass
        with os.fdopen(fd, "wb") as handle:
            handle.write(text.encode("utf-8"))
            handle.flush()
            os.fsync(handle.fileno())
        replace_with_retry(temp_path, path)
        _fsync_dir(path.parent)
    except Exception:
        try:
            temp_path.unlink(missing_ok=True)
        except OSError:
            pass
        raise


def safe_delete(path: Path) -> None:
    """Delete a managed file if present; idempotent."""
    if not path.exists():
        return
    last: Exception | None = None
    for attempt in range(_REPLACE_RETRIES):
        try:
            path.unlink()
            _fsync_dir(path.parent)
            return
        except FileNotFoundError:
            return
        except PermissionError as exc:
            last = exc
            time.sleep(0.02 * (attempt + 1))
    raise IntegrityError("Could not delete file; it may be open in another program.", details={"file": path.name}) from last
