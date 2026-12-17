"""Environment configuration for Portmemo (the only module that reads os.environ)."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 8765
MIN_AUTH_TOKEN_LENGTH = 24


@dataclass(frozen=True)
class Settings:
    home: Path
    host: str = DEFAULT_HOST
    port: int = DEFAULT_PORT
    auth_token: str | None = None
    allowed_hosts: tuple[str, ...] = ()
    allowed_origins: tuple[str, ...] = ()
    tls_terminated: bool = False
    allow_insecure_lan: bool = False
    ai_api_key: str | None = None
    rate_limit_per_minute: int = 60
    lock_timeout_seconds: float = 8.0
    extra: dict[str, str] = field(default_factory=dict)

    @property
    def bind_is_loopback(self) -> bool:
        return self.host in ("127.0.0.1", "localhost", "::1")

    @property
    def api_auth_required(self) -> bool:
        return bool(self.auth_token)

    def effective_origins(self) -> tuple[str, ...]:
        """Origins allowed for browser writes."""
        origins = {
            f"http://127.0.0.1:{self.port}",
            f"http://localhost:{self.port}",
            f"http://[::1]:{self.port}",
        }
        origins.update(o.rstrip("/") for o in self.allowed_origins)
        if self.port == 80:
            origins.update({"http://127.0.0.1", "http://localhost", "http://[::1]"})
        return tuple(sorted(origins))

    def host_allowlist(self) -> tuple[str, ...]:
        """Host header values allowed (with optional port)."""
        if self.bind_is_loopback:
            names = ["127.0.0.1", "localhost", "[::1]"]
        else:
            names = [self.host]
        names.extend(self.allowed_hosts)
        out: list[str] = []
        for name in names:
            name = name.strip().lower()
            if not name:
                continue
            if ":" in name and not name.startswith("["):
                # IPv4 or hostname with explicit port: use as given; hostname only gets both forms
                out.append(name)
                host_part = name.rsplit(":", 1)[0]
                if host_part not in ("127.0.0.1", "localhost"):
                    out.append(f"{host_part}:{self.port}")
                continue
            out.append(f"{name}:{self.port}")
            if name.startswith("["):
                out.append(f"{name}:{self.port}")
            elif self.port == 80:
                out.append(name)
        return tuple(dict.fromkeys(out))


def _split_csv(value: str | None) -> tuple[str, ...]:
    if not value:
        return ()
    return tuple(part.strip() for part in value.split(",") if part.strip())


def load_settings(environ: dict[str, str] | None = None) -> Settings:
    env = os.environ if environ is None else environ
    home_raw = env.get("PORTMEMO_HOME") or str(Path.home() / ".portmemo")
    home = Path(home_raw).expanduser().resolve()
    host = env.get("PORTMEMO_HOST", DEFAULT_HOST).strip() or DEFAULT_HOST
    try:
        port = int(env.get("PORTMEMO_PORT", str(DEFAULT_PORT)))
    except ValueError:
        port = DEFAULT_PORT
    if not (1 <= port <= 65535):
        port = DEFAULT_PORT
    token = (env.get("PORTMEMO_AUTH_TOKEN") or "").strip() or None
    return Settings(
        home=home,
        host=host,
        port=port,
        auth_token=token,
        allowed_hosts=_split_csv(env.get("PORTMEMO_ALLOWED_HOSTS")),
        allowed_origins=_split_csv(env.get("PORTMEMO_ALLOWED_ORIGINS")),
        tls_terminated=env.get("PORTMEMO_TLS_TERMINATED", "").strip() == "1",
        allow_insecure_lan=env.get("PORTMEMO_ALLOW_INSECURE_LAN", "").strip() == "1",
        ai_api_key=(env.get("PORTMEMO_AI_API_KEY") or "").strip() or None,
        rate_limit_per_minute=max(1, int(env.get("PORTMEMO_RATE_LIMIT", "60") or 60)),
        lock_timeout_seconds=float(env.get("PORTMEMO_LOCK_TIMEOUT", "8") or 8),
    )


def validate_bind_settings(settings: Settings) -> list[str]:
    """Return human-readable configuration errors that must block serving."""
    errors: list[str] = []
    if settings.host in ("0.0.0.0", "::", "[::]"):
        errors.append(
            "Binding to a wildcard address is not supported; bind to a specific interface such as 127.0.0.1."
        )
    if not settings.bind_is_loopback:
        if not settings.auth_token or len(settings.auth_token) < MIN_AUTH_TOKEN_LENGTH:
            errors.append(
                f"Remote/LAN binding requires PORTMEMO_AUTH_TOKEN with at least {MIN_AUTH_TOKEN_LENGTH} characters."
            )
        if not settings.allowed_hosts:
            errors.append("Remote/LAN binding requires an explicit PORTMEMO_ALLOWED_HOSTS list.")
        if not settings.tls_terminated and not settings.allow_insecure_lan:
            errors.append(
                "Remote/LAN binding requires TLS termination in front of Portmemo "
                "(PORTMEMO_TLS_TERMINATED=1) or an explicit PORTMEMO_ALLOW_INSECURE_LAN=1 acknowledgement."
            )
    return errors
