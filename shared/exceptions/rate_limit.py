"""Rate-limit exception."""

from .base import ServiceError


class RateLimitExceededError(ServiceError):
    """Raised when a request exceeds the configured rate limit."""

    def __init__(self, message: str, retry_after_seconds: int) -> None:
        super().__init__(message=message, code="RATE_LIMIT_EXCEEDED")
        self.retry_after_seconds = retry_after_seconds
