"""Application errors.

Raise these from services; ``error_handlers`` turns them into the standard
JSON error body, so endpoints never build error responses by hand.
"""

from typing import Any


class AppError(Exception):
    """Base class for all expected application errors."""

    status_code: int = 500
    code: str = "internal_error"

    def __init__(self, message: str, *, details: Any = None) -> None:
        super().__init__(message)
        self.message = message
        self.details = details


class NotFoundError(AppError):
    """The requested resource does not exist."""

    status_code = 404
    code = "not_found"


class ConflictError(AppError):
    """The request conflicts with the current state."""

    status_code = 409
    code = "conflict"


class DomainValidationError(AppError):
    """The request is well-formed but breaks a business rule."""

    status_code = 422
    code = "validation_error"


class DependencyUnavailableError(AppError):
    """A required dependency (for example the database) is not available."""

    status_code = 503
    code = "dependency_unavailable"
