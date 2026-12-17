"""Encrypted backup envelope and bounded vault-archive validation.

Envelope: scrypt(password, 16-byte salt, N=32768, r=8, p=1 -> 32 bytes) + AES-256-GCM.
Plaintext: gzip(JSON archive). AAD binds format, version, created_at, KDF and cipher name.
"""

from __future__ import annotations

import base64
import gzip
import io
import json
import re
import zlib
from typing import Any

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt

from portmemo.core.errors import DomainValidationError
from portmemo.version import ARCHIVE_FORMAT, BACKUP_FORMAT, SCHEMA_VERSION

KDF_N = 32768
KDF_R = 8
KDF_P = 1
DK_LEN = 32
SALT_BYTES = 16
NONCE_BYTES = 12
MIN_PASSWORD_LENGTH = 12
MAX_COMPRESSED = 32 * 1024 * 1024
MAX_UNCOMPRESSED = 128 * 1024 * 1024
MAX_ENTRIES = 6000
MAX_FILE_BYTES = 8 * 1024 * 1024
MAX_RATIO = 100
MAX_FRONTMATTER = 16 * 1024

_ALLOWED_PATHS = (
    re.compile(r"^state/(?:profile|tokens|settings)\.json$"),
    re.compile(r"^vault/transfers/tr_[a-f0-9]{12,32}\.json$"),
)
_RESERVED = {"CON", "PRN", "AUX", "NUL", *(f"COM{i}" for i in range(1, 10)), *(f"LPT{i}" for i in range(1, 10))}
_B64_RE = re.compile(r"^[A-Za-z0-9+/]*={0,2}$")


def _b64e(data: bytes) -> str:
    return base64.b64encode(data).decode("ascii")


def _b64d(value: Any, *, exact: int | None = None, maximum: int | None = None) -> bytes:
    if not isinstance(value, str) or len(value) > 64 * 1024 * 1024 or not _B64_RE.match(value):
        raise _invalid()
    try:
        raw = base64.b64decode(value, validate=True)
    except Exception as exc:  # noqa: BLE001
        raise _invalid() from exc
    if exact is not None and len(raw) != exact:
        raise _invalid()
    if maximum is not None and len(raw) > maximum:
        raise _invalid()
    return raw


def _invalid() -> DomainValidationError:
    return DomainValidationError("Wrong password or corrupted backup.", code="invalid_password_or_corrupt_backup")


def validate_archive_path(path: Any) -> str:
    if not isinstance(path, str) or not path or len(path) > 160:
        raise _invalid()
    if "\\" in path or path.startswith("/") or ":" in path or "\x00" in path:
        raise _invalid()
    parts = path.split("/")
    for part in parts:
        if not part or part in (".", "..") or part.endswith((" ", ".")):
            raise _invalid()
        stem = part.split(".", 1)[0].upper()
        if stem in _RESERVED:
            raise _invalid()
    if not any(pattern.match(path) for pattern in _ALLOWED_PATHS):
        raise _invalid()
    return path


def _canonical(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def _header_aad(created_at: str) -> bytes:
    return _canonical(
        {
            "format": BACKUP_FORMAT,
            "version": SCHEMA_VERSION,
            "created_at": created_at,
            "kdf": {"name": "scrypt", "n": KDF_N, "r": KDF_R, "p": KDF_P},
            "cipher": {"name": "AES-256-GCM"},
        }
    )


def build_archive(files: dict[str, str], created_at: str) -> bytes:
    """Pack validated durable files into gzip(JSON)."""
    entries = []
    seen: set[str] = set()
    for path in sorted(files):
        validate_archive_path(path)
        folded = path.casefold()
        if folded in seen:
            raise _invalid()
        seen.add(folded)
        content = files[path]
        if len(content.encode("utf-8")) > MAX_FILE_BYTES:
            raise DomainValidationError("A file in the archive is too large.")
        entries.append({"path": path, "content": content})
    if len(entries) > MAX_ENTRIES:
        raise DomainValidationError("Too many files in the archive.")
    payload = json.dumps(
        {"format": ARCHIVE_FORMAT, "version": SCHEMA_VERSION, "created_at": created_at, "files": entries},
        ensure_ascii=False,
    ).encode("utf-8")
    if len(payload) > MAX_UNCOMPRESSED:
        raise DomainValidationError("Archive payload is too large.")
    return gzip.compress(payload, compresslevel=6, mtime=0)


def parse_archive(blob: bytes) -> tuple[dict[str, str], str]:
    """Bounded gzip/JSON/archive validation. Raises the generic backup error on any problem."""
    if not isinstance(blob, (bytes, bytearray)) or not blob:
        raise _invalid()
    decompressor = zlib.decompressobj(16 + zlib.MAX_WBITS)
    try:
        out = decompressor.decompress(blob, MAX_UNCOMPRESSED + 1)
        if len(out) > MAX_UNCOMPRESSED or decompressor.unconsumed_tail:
            raise _invalid()
        out += decompressor.flush(MAX_UNCOMPRESSED + 1 - len(out))
    except DomainValidationError:
        raise
    except Exception as exc:  # noqa: BLE001
        raise _invalid() from exc
    if len(out) > MAX_UNCOMPRESSED or not decompressor.eof:
        raise _invalid()
    if len(blob) > 0 and len(out) / max(1, len(blob)) > MAX_RATIO:
        raise _invalid()
    try:
        data = json.loads(out.decode("utf-8"))
    except Exception as exc:  # noqa: BLE001
        raise _invalid() from exc
    if not isinstance(data, dict) or data.get("format") != ARCHIVE_FORMAT or data.get("version") != SCHEMA_VERSION:
        raise _invalid()
    created_at = data.get("created_at")
    if not isinstance(created_at, str) or not created_at or len(created_at) > 64:
        raise _invalid()
    entries = data.get("files")
    if not isinstance(entries, list) or len(entries) > MAX_ENTRIES:
        raise _invalid()
    files: dict[str, str] = {}
    seen: set[str] = set()
    total = 0
    for entry in entries:
        if not isinstance(entry, dict) or set(entry) != {"path", "content"}:
            raise _invalid()
        path = validate_archive_path(entry["path"])
        if path.casefold() in seen:
            raise _invalid()
        seen.add(path.casefold())
        content = entry["content"]
        if not isinstance(content, str):
            raise _invalid()
        size = len(content.encode("utf-8"))
        if size > MAX_FILE_BYTES:
            raise _invalid()
        total += size
        if total > MAX_UNCOMPRESSED:
            raise _invalid()
        files[path] = content
    return files, created_at


def encrypt_backup(files: dict[str, str], password: str, created_at: str) -> dict[str, Any]:
    if not isinstance(password, str) or len(password) < MIN_PASSWORD_LENGTH:
        raise DomainValidationError(f"Backup password must be at least {MIN_PASSWORD_LENGTH} characters.")
    archive = build_archive(files, created_at)
    if len(archive) > MAX_COMPRESSED:
        raise DomainValidationError("Backup is too large.")
    salt = __import__("os").urandom(SALT_BYTES)
    nonce = __import__("os").urandom(NONCE_BYTES)
    key = Scrypt(salt=salt, length=DK_LEN, n=KDF_N, r=KDF_R, p=KDF_P).derive(password.encode("utf-8"))
    ciphertext = AESGCM(key).encrypt(nonce, archive, _header_aad(created_at))
    return {
        "format": BACKUP_FORMAT,
        "version": SCHEMA_VERSION,
        "created_at": created_at,
        "kdf": {"name": "scrypt", "n": KDF_N, "r": KDF_R, "p": KDF_P, "salt": _b64e(salt)},
        "cipher": {"name": "AES-256-GCM", "nonce": _b64e(nonce)},
        "ciphertext": _b64e(ciphertext),
    }


def decrypt_backup(envelope: dict[str, Any] | str, password: str) -> tuple[dict[str, str], str]:
    try:
        if isinstance(envelope, str):
            if len(envelope) > MAX_COMPRESSED * 2:
                raise _invalid()
            envelope = json.loads(envelope)
        if not isinstance(envelope, dict) or set(envelope) != {
            "format",
            "version",
            "created_at",
            "kdf",
            "cipher",
            "ciphertext",
        }:
            raise _invalid()
        if envelope["format"] != BACKUP_FORMAT or envelope["version"] != SCHEMA_VERSION:
            raise _invalid()
        created_at = envelope["created_at"]
        if not isinstance(created_at, str) or not created_at or len(created_at) > 64:
            raise _invalid()
        kdf = envelope["kdf"]
        if not isinstance(kdf, dict) or set(kdf) != {"name", "n", "r", "p", "salt"}:
            raise _invalid()
        if kdf["name"] != "scrypt" or kdf["n"] != KDF_N or kdf["r"] != KDF_R or kdf["p"] != KDF_P:
            raise _invalid()
        salt = _b64d(kdf["salt"], maximum=SALT_BYTES)
        if len(salt) != SALT_BYTES:
            raise _invalid()
        cipher = envelope["cipher"]
        if not isinstance(cipher, dict) or set(cipher) != {"name", "nonce"} or cipher["name"] != "AES-256-GCM":
            raise _invalid()
        nonce = _b64d(cipher["nonce"], exact=NONCE_BYTES)
        ciphertext = _b64d(envelope["ciphertext"], maximum=MAX_COMPRESSED + 16)
        if len(ciphertext) < 17:
            raise _invalid()
        if not isinstance(password, str) or not password:
            raise _invalid()
        key = Scrypt(salt=salt, length=DK_LEN, n=KDF_N, r=KDF_R, p=KDF_P).derive(password.encode("utf-8"))
        try:
            archive = AESGCM(key).decrypt(nonce, ciphertext, _header_aad(created_at))
        except InvalidTag as exc:
            raise _invalid() from exc
    except DomainValidationError:
        raise
    except Exception as exc:  # noqa: BLE001
        raise _invalid() from exc
    files, _archive_created = parse_archive(archive)
    return files, created_at


def backup_to_json(envelope: dict[str, Any]) -> str:
    return json.dumps(envelope, ensure_ascii=False, indent=2)


def archive_summary(files: dict[str, str], *, transfer_count: int = 0) -> dict[str, int]:
    return {
        "files": len(files),
        "transfers": transfer_count,
        "transfer_files": sum(1 for p in files if p.startswith("vault/transfers/")),
    }


__all__ = [
    "MAX_FRONTMATTER",
    "archive_summary",
    "backup_to_json",
    "build_archive",
    "decrypt_backup",
    "encrypt_backup",
    "parse_archive",
    "validate_archive_path",
]
