"""External service exception classes."""

from .base import ServiceError


class ExternalServiceError(ServiceError):
    """Raised when an external service returns an unexpected error.

    Use ``logger.warning`` for these — they are expected external failures
    and should NOT trigger Sentry alerts.
    """

    def __init__(self, service: str, message: str, status_code: int | None = None):
        super().__init__(
            message=f"External service '{service}' error: {message}",
            code="EXTERNAL_SERVICE_ERROR",
        )
        self.service = service
        self.status_code = status_code
