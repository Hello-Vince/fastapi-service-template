"""Rate limiting — Redis-backed, hybrid wiring.

Two independently-tunable tiers plus a master kill switch
(``RATE_LIMIT_ENABLED``):

1. **Per-IP middleware floor** — SlowAPIMiddleware enforces
   ``RATE_LIMIT_PER_IP_PER_MINUTE`` on every request.
2. **Per-tenant Depends** — ``enforce_tenant_rate_limit`` runs after
   ``get_auth_context``, keyed by ``tenant_id``.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from typing import Any

import structlog
from fastapi import Depends, FastAPI, Request
from fastapi.responses import JSONResponse
from limits import RateLimitItem, parse
from slowapi import Limiter
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

from shared.auth import AuthContext, get_auth_context
from shared.config import get_settings
from shared.exceptions.rate_limit import RateLimitExceededError

logger = structlog.get_logger(__name__)

_limiter: Limiter | None = None


def _build_limiter() -> Limiter:
    settings = get_settings()
    storage_uri = settings.rate_limit_redis_url or settings.redis_url or "memory://"
    application_limits: list[str | Callable[..., str]] = []
    if settings.rate_limit_enabled and settings.rate_limit_per_ip_per_minute > 0:
        application_limits.append(f"{settings.rate_limit_per_ip_per_minute}/minute")
    return Limiter(
        key_func=get_remote_address,
        storage_uri=storage_uri,
        application_limits=application_limits,
        enabled=settings.rate_limit_enabled,
        headers_enabled=False,
    )


def get_limiter() -> Limiter:
    """Return the lazily-built Limiter singleton."""
    global _limiter
    if _limiter is None:
        _limiter = _build_limiter()
    return _limiter


def _reset_limiter_for_tests() -> None:
    global _limiter
    _limiter = None


def _retry_after_seconds(
    limit_obj: RateLimitItem, *args: str, default: int = 60
) -> int:
    try:
        stats = get_limiter().limiter.get_window_stats(limit_obj, *args)
        return max(1, int(stats.reset_time - time.time()))
    except Exception:
        return default


def _hit_or_raise(
    *,
    request: Request,
    key: str,
    rpm: int,
    log_extra: dict[str, Any],
) -> None:
    limit_obj = parse(f"{rpm}/minute")
    allowed = get_limiter().limiter.hit(limit_obj, key)
    if allowed:
        return
    retry_after = _retry_after_seconds(limit_obj, key)
    logger.warning(
        "rate_limit_exceeded",
        key=key,
        path=request.url.path,
        method=request.method,
        limit=f"{rpm}/minute",
        window_seconds=60,
        retry_after_seconds=retry_after,
        **log_extra,
    )
    raise RateLimitExceededError(
        message=f"Rate limit exceeded. Retry after {retry_after} seconds.",
        retry_after_seconds=retry_after,
    )


async def enforce_tenant_rate_limit(
    request: Request,
    auth: AuthContext = Depends(get_auth_context),
) -> None:
    """Per-tenant rate limit, dispatched by HTTP method."""
    settings = get_settings()
    if not settings.rate_limit_enabled:
        return
    is_read = request.method == "GET"
    rpm = (
        settings.rate_limit_authenticated_read_per_minute
        if is_read
        else settings.rate_limit_authenticated_write_per_minute
    )
    if rpm <= 0:
        return
    tier = "read" if is_read else "write"
    _hit_or_raise(
        request=request,
        key=f"tenant:{auth.tenant_id}:{tier}",
        rpm=rpm,
        log_extra={"tenant_id": auth.tenant_id, "tier": tier},
    )


def _slowapi_rate_limit_handler(
    request: Request, exc: RateLimitExceeded
) -> JSONResponse:
    """Translate slowapi's RateLimitExceeded to our envelope. MUST stay sync."""
    retry_after = 60
    view_rate_limit = getattr(request.state, "view_rate_limit", None)
    if view_rate_limit is not None:
        rate_limit_item, args = view_rate_limit
        retry_after = _retry_after_seconds(rate_limit_item, *args)

    logger.warning(
        "rate_limit_exceeded",
        key=str(exc.limit) if exc.limit else None,
        path=request.url.path,
        method=request.method,
        limit=str(exc.limit.limit) if exc.limit else None,
        window_seconds=60,
        retry_after_seconds=retry_after,
        tier="per_ip_floor",
    )
    return JSONResponse(
        status_code=429,
        content={
            "error": "RATE_LIMIT_EXCEEDED",
            "message": f"Rate limit exceeded. Retry after {retry_after} seconds.",
        },
        headers={"Retry-After": str(retry_after)},
    )


def register_rate_limit_handlers(app: FastAPI) -> None:
    """Wire the limiter onto ``app.state`` and register the slowapi handler."""
    app.state.limiter = get_limiter()
    app.add_exception_handler(
        RateLimitExceeded,
        _slowapi_rate_limit_handler,  # type: ignore[arg-type, unused-ignore]  # mypy: Starlette wants Exception-typed handler
    )
