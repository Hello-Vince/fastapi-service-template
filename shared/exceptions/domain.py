"""Domain-level exception classes."""

from .base import ServiceError


class NotFoundError(ServiceError):
    """Raised when a requested resource does not exist."""

    def __init__(self, resource: str, identifier: str | int):
        super().__init__(
            message=f"{resource} with id '{identifier}' not found",
            code="NOT_FOUND",
        )
        self.resource = resource
        self.identifier = identifier


class ConflictError(ServiceError):
    """Raised when an operation conflicts with the current state of a resource."""

    def __init__(self, message: str):
        super().__init__(message=message, code="CONFLICT")


class ValidationError(ServiceError):
    """Raised when input data fails domain validation rules."""

    def __init__(self, message: str, field: str | None = None):
        super().__init__(message=message, code="VALIDATION_ERROR")
        self.field = field


class UnauthorizedError(ServiceError):
    """Raised when the caller is not authenticated."""

    def __init__(self, message: str = "Authentication required"):
        super().__init__(message=message, code="UNAUTHORIZED")


class ForbiddenError(ServiceError):
    """Raised when the caller does not have permission to perform the action."""

    def __init__(self, message: str = "Insufficient permissions"):
        super().__init__(message=message, code="FORBIDDEN")


class InvalidStatusTransitionError(ServiceError):
    """Raised when a status transition is not allowed."""

    def __init__(self, resource: str, from_status: str, to_status: str):
        msg = f"Cannot transition {resource} from '{from_status}' to '{to_status}'"
        super().__init__(message=msg, code="INVALID_STATUS_TRANSITION")
        self.from_status = from_status
        self.to_status = to_status
