"""Local JWT authentication and AuthContext extraction."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

import jwt
import structlog
from fastapi import Header, Request
from fastapi.security import HTTPBearer
from pydantic import BaseModel

from shared.config import get_settings
from shared.exceptions.domain import UnauthorizedError

logger = structlog.get_logger(__name__)

# Intentionally not env-configurable — audience is a security boundary.
_JWT_AUDIENCE = "Api"
_JWT_ALGORITHM = "HS256"

_bearer_scheme = HTTPBearer(auto_error=False)


class AuthContext(BaseModel):
    """Validated caller context attached to each authenticated request."""

    user_id: str
    tenant_id: str
    token: str
    permission: str | None = None


def create_access_token(
    *,
    user_id: str,
    tenant_id: str,
    expires_minutes: int | None = None,
) -> str:
    """Issue a signed JWT for the given user / tenant."""
    settings = get_settings()
    if not settings.jwt_secret:
        raise RuntimeError("JWT_SECRET is not configured")
    expire = datetime.now(tz=UTC) + timedelta(
        minutes=expires_minutes or settings.jwt_expire_minutes
    )
    payload: dict[str, Any] = {
        "sub": user_id,
        "tenant_id": tenant_id,
        "aud": _JWT_AUDIENCE,
        "exp": expire,
        "iat": datetime.now(tz=UTC),
    }
    return jwt.encode(
        payload,
        settings.jwt_secret,
        algorithm=settings.jwt_algorithm or _JWT_ALGORITHM,
    )


async def _extract_bearer_token(request: Request) -> str:
    credentials = await _bearer_scheme(request)
    if credentials is None or not credentials.credentials:
        raise UnauthorizedError("Missing or empty Authorization Bearer token")
    return credentials.credentials


def _verify_token(token: str) -> dict[str, Any]:
    settings = get_settings()
    if not settings.jwt_secret:
        raise UnauthorizedError("JWT_SECRET is not configured")
    try:
        payload: dict[str, Any] = jwt.decode(
            token,
            settings.jwt_secret,
            algorithms=[settings.jwt_algorithm or _JWT_ALGORITHM],
            audience=_JWT_AUDIENCE,
        )
    except jwt.ExpiredSignatureError:
        logger.warning("auth.token.expired")
        raise UnauthorizedError("Token has expired") from None
    except jwt.InvalidAudienceError:
        logger.warning("auth.token.invalid_audience")
        raise UnauthorizedError("Invalid token audience") from None
    except jwt.InvalidSignatureError:
        logger.warning("auth.token.invalid_signature")
        raise UnauthorizedError("Invalid token signature") from None
    except jwt.PyJWTError as exc:
        logger.warning("auth.token.invalid", error=str(exc))
        raise UnauthorizedError("Invalid token") from None
    return payload


async def get_auth_context(
    request: Request,
    x_permission: str | None = Header(default=None, alias="X-Permission"),
) -> AuthContext:
    """FastAPI dependency: Bearer → verify JWT → AuthContext."""
    token = await _extract_bearer_token(request)
    payload = _verify_token(token)
    user_id = payload.get("sub")
    tenant_id = payload.get("tenant_id")
    if not user_id or not tenant_id:
        raise UnauthorizedError("Token missing required claims (sub, tenant_id)")
    logger.info("auth.token.verified", user_id=user_id, tenant_id=tenant_id)
    return AuthContext(
        user_id=str(user_id),
        tenant_id=str(tenant_id),
        token=token,
        permission=x_permission,
    )
