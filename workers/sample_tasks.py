"""Sample Celery tasks demonstrating the _async_compat pattern."""

from typing import Any

import structlog
from celery import Task

from shared.config import get_settings
from shared.database import get_database, init_db
from workers._async_compat import run_async as _run_async
from workers.celery_app import celery_app

logger = structlog.get_logger(__name__)


async def _ping_item_async(item_id: str, tenant_id: str) -> dict[str, Any]:
    """Look up an item and log a ping — demonstrates Motor from a worker."""
    settings = get_settings()
    try:
        get_database()
    except RuntimeError:
        await init_db(settings.mongodb_url, settings.mongodb_db_name)

    db = get_database()
    doc = await db["items"].find_one({"_id": item_id, "tenant_id": tenant_id})
    if doc is None:
        logger.warning("ping_item_not_found", item_id=item_id, tenant_id=tenant_id)
        return {"status": "skipped", "reason": "not_found"}

    logger.info(
        "ping_item",
        item_id=item_id,
        tenant_id=tenant_id,
        name=doc.get("name"),
        status=doc.get("status"),
    )
    return {"status": "ok", "item_id": item_id, "name": doc.get("name")}


@celery_app.task(  # type: ignore[untyped-decorator]  # mypy: celery_app.task is Any-typed (no celery stubs); .delay() dispatch is intentionally untyped
    name="workers.sample_tasks.ping_item",
    queue="default_queue",
    bind=True,
    max_retries=3,
    default_retry_delay=30,
)
def ping_item(self: Task, item_id: str, tenant_id: str) -> dict[str, Any]:
    """Sample task: ping an item by id (tenant-scoped)."""
    return _run_async(_ping_item_async(item_id, tenant_id))


async def _sample_heartbeat_async() -> dict[str, Any]:
    logger.info("sample_heartbeat")
    return {"status": "ok"}


@celery_app.task(  # type: ignore[untyped-decorator]  # mypy: celery_app.task is Any-typed (no celery stubs); .delay() dispatch is intentionally untyped
    name="workers.sample_tasks.sample_heartbeat",
    queue="scheduler_queue",
    bind=True,
    max_retries=3,
    default_retry_delay=30,
)
def sample_heartbeat(self: Task) -> dict[str, Any]:
    """Beat-driven noop heartbeat."""
    return _run_async(_sample_heartbeat_async())
