"""Time helpers. Application code takes a Clock so tests can freeze time."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime


def utc_now() -> datetime:
    return datetime.now(UTC)


def iso(dt: datetime) -> str:
    return dt.astimezone(UTC).isoformat()


def parse_iso(value: str) -> datetime:
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=UTC)
    return parsed.astimezone(UTC)


class Clock:
    def now(self) -> datetime:  # pragma: no cover - interface
        return utc_now()


@dataclass
class FixedClock(Clock):
    """Deterministic clock for tests and fixtures."""

    current: datetime

    def __init__(self, current: datetime | str):
        self.current = parse_iso(current) if isinstance(current, str) else current.astimezone(UTC)

    def now(self) -> datetime:
        return self.current

    def advance(self, **kwargs: int) -> None:
        from datetime import timedelta

        self.current = self.current + timedelta(**kwargs)

    def iso(self) -> str:
        return iso(self.current)
