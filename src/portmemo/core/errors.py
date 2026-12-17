"""Domain errors shared by every layer. No layer imports anything above core."""

from __future__ import annotations

from typing import Any


class PortmemoError(Exception):
    """Base error carrying the stable API shape {code, message, details}."""

    status_code = 400
    code = "portmemo_error"

    def __init__(self, message: str, *, details: dict[str, Any] | None = None, code: str | None = None):
        super().__init__(message)
        self.message = message
        self.details = details or {}
        if code:
            self.code = code


class NotFoundError(PortmemoError):
    status_code = 404
    code = "not_found"


class ConflictError(PortmemoError):
    status_code = 409
    code = "conflict"


class DomainValidationError(PortmemoError):
    status_code = 422
    code = "validation_error"


class PolicyError(PortmemoError):
    status_code = 403
    code = "policy_denied"


class AuthError(PortmemoError):
    status_code = 401
    code = "unauthorized"


class RateLimitError(PortmemoError):
    status_code = 429
    code = "rate_limited"


class BudgetError(PortmemoError):
    status_code = 422
    code = "budget_error"


class SecretDetectedError(PortmemoError):
    status_code = 422
    code = "secret_detected"


class LockTimeoutError(PortmemoError):
    status_code = 503
    code = "vault_busy"


class IntegrityError(PortmemoError):
    status_code = 500
    code = "integrity_error"


class EgressBlockedError(PortmemoError):
    status_code = 422
    code = "egress_blocked"
