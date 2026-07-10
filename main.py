"""FastAPI Service Template – application entry point."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any

import structlog
from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from slowapi.middleware import SlowAPIMiddleware

from items.routes import router as items_router
from shared.config import get_settings
from shared.database import close_db, ensure_indexes, get_database, init_db
from shared.exceptions import register_exception_handlers
from shared.logging_setup import configure_logging
from shared.rate_limit import (
    enforce_tenant_rate_limit,
    get_limiter,
    register_rate_limit_handlers,
)
from users.routes import router as auth_router

logger = structlog.get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Application lifespan: startup and shutdown."""
    settings = get_settings()
    configure_logging(settings.log_level)
    logger.info(
        "starting_up", service="fastapi-service-template", env=settings.environment
    )

    if not settings.jwt_secret and not settings.is_test:
        raise RuntimeError(
            "JWT_SECRET is not configured. Set JWT_SECRET in the environment "
            "(required for local JWT issue/verify)."
        )

    await init_db(settings.mongodb_url, settings.mongodb_db_name)
    logger.info("database_connected")

    await ensure_indexes(get_database())
    logger.info("indexes_ensured")

    yield

    await close_db()
    logger.info("shutting_down")


def create_app() -> FastAPI:
    settings = get_settings()

    app = FastAPI(
        title="FastAPI Service Template",
        version="0.1.0",
        description=(
            "Greenfield FastAPI + Motor + Celery template with local JWT auth.\n\n"
            "**Authentication**: Register via ``POST /auth/register``, then click "
            "'Authorize' (🔒) and paste the access token (without the 'Bearer ' prefix)."
        ),
        lifespan=lifespan,
        debug=settings.is_internal_env,
        docs_url=None if settings.is_production else "/docs",
        redoc_url=None if settings.is_production else "/redoc",
        openapi_url=None if settings.is_production else "/openapi.json",
    )

    def custom_openapi() -> dict[str, Any]:
        if app.openapi_schema:
            return app.openapi_schema
        from fastapi.openapi.utils import get_openapi

        schema = get_openapi(
            title=app.title,
            version=app.version,
            description=app.description,
            routes=app.routes,
        )
        schema.setdefault("components", {}).setdefault("securitySchemes", {})[
            "HTTPBearer"
        ] = {
            "type": "http",
            "scheme": "bearer",
            "bearerFormat": "JWT",
            "description": "Enter your Bearer token (without 'Bearer ' prefix)",
        }
        for path_data in schema.get("paths", {}).values():
            for operation in path_data.values():
                if isinstance(operation, dict):
                    operation.setdefault("security", [{"HTTPBearer": []}])
        app.openapi_schema = schema
        return app.openapi_schema

    app.openapi = custom_openapi  # type: ignore[method-assign, unused-ignore]  # mypy: FastAPI's documented OpenAPI override pattern

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_allowed_origins,
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    register_exception_handlers(app)
    register_rate_limit_handlers(app)
    app.add_middleware(SlowAPIMiddleware)

    tenant_deps = [Depends(enforce_tenant_rate_limit)]

    # Auth routes are public (register/login) except /me which uses get_auth_context.
    # Rate-limit dep is not attached here so unauthenticated register/login work.
    app.include_router(auth_router, prefix="/auth", tags=["auth"])
    app.include_router(
        items_router, prefix="/items", tags=["items"], dependencies=tenant_deps
    )

    limiter = get_limiter()

    @app.get("/health")
    @limiter.exempt  # type: ignore[untyped-decorator]  # mypy: limiter.exempt is Any-typed (no slowapi stubs)
    async def health_check() -> dict[str, Any]:
        mongo_ok = False
        try:
            await get_database().command("ping")
            mongo_ok = True
        except Exception as exc:
            logger.warning("health_mongo_failed", error=str(exc))
        overall = "ok" if mongo_ok else "degraded"
        return {
            "status": overall,
            "mongodb": "ok" if mongo_ok else "unavailable",
        }

    @app.get("/ready")
    @limiter.exempt  # type: ignore[untyped-decorator]  # mypy: limiter.exempt is Any-typed (no slowapi stubs)
    async def ready() -> dict[str, str]:
        return {"status": "ready"}

    @app.get("/live")
    @limiter.exempt  # type: ignore[untyped-decorator]  # mypy: limiter.exempt is Any-typed (no slowapi stubs)
    async def live() -> dict[str, str]:
        return {"status": "live"}

    return app


app = create_app()
