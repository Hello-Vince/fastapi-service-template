"""Custom exception classes and FastAPI handlers."""

import structlog
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from .base import ServiceError
from .domain import (
    ConflictError,
    ForbiddenError,
    InvalidStatusTransitionError,
    NotFoundError,
    UnauthorizedError,
    ValidationError,
)
from .external import ExternalServiceError
from .rate_limit import RateLimitExceededError

logger = structlog.get_logger(__name__)

__all__ = [
    "ConflictError",
    "ExternalServiceError",
    "ForbiddenError",
    "InvalidStatusTransitionError",
    "NotFoundError",
    "RateLimitExceededError",
    "ServiceError",
    "UnauthorizedError",
    "ValidationError",
    "register_exception_handlers",
]

_STATUS_MAP = {
    NotFoundError: 404,
    ConflictError: 409,
    ValidationError: 422,
    InvalidStatusTransitionError: 422,
    UnauthorizedError: 401,
    ForbiddenError: 403,
    ExternalServiceError: 502,
    RateLimitExceededError: 429,
}


def register_exception_handlers(app: FastAPI) -> None:
    """Register domain exception handlers on the FastAPI application."""

    @app.exception_handler(ServiceError)
    async def service_error_handler(
        request: Request, exc: ServiceError
    ) -> JSONResponse:
        status_code = _STATUS_MAP.get(type(exc), 500)
        if isinstance(exc, ExternalServiceError):
            logger.warning(
                "external_error",
                error_type=type(exc).__name__,
                message=exc.message,
            )
        headers: dict[str, str] | None = None
        if isinstance(exc, RateLimitExceededError):
            headers = {"Retry-After": str(exc.retry_after_seconds)}
        content: dict[str, str | None] = {"error": exc.code, "message": exc.message}
        return JSONResponse(
            status_code=status_code,
            content=content,
            headers=headers,
        )
