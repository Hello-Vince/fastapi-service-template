"""MongoDB connection management using Motor async driver."""

from typing import Any

import structlog
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from pymongo import ASCENDING, IndexModel

logger = structlog.get_logger(__name__)

_client: AsyncIOMotorClient[dict[str, Any]] | None = None
_db: AsyncIOMotorDatabase[dict[str, Any]] | None = None

MANAGED_INDEX_PREFIX = "idx_"

INDEX_DEFINITIONS: dict[str, list[IndexModel]] = {
    "users": [
        IndexModel(
            [("email", ASCENDING)],
            name="idx_users_email_unique",
            unique=True,
        ),
        IndexModel(
            [("tenant_id", ASCENDING)],
            name="idx_users_tenant",
        ),
    ],
    "items": [
        IndexModel(
            [
                ("tenant_id", ASCENDING),
                ("status", ASCENDING),
                ("created_at", ASCENDING),
            ],
            name="idx_items_tenant_status_created",
        ),
        IndexModel(
            [("tenant_id", ASCENDING), ("name", ASCENDING)],
            name="idx_items_tenant_name",
        ),
    ],
}


async def init_db(mongodb_url: str, db_name: str) -> None:
    """Initialize the MongoDB connection."""
    global _client, _db
    _client = AsyncIOMotorClient(mongodb_url)
    _db = _client[db_name]
    logger.info("mongodb_connected", db_name=db_name)


async def close_db() -> None:
    """Close the MongoDB connection."""
    global _client, _db
    if _client is not None:
        _client.close()
        _client = None
        _db = None
        logger.info("mongodb_disconnected")


async def ensure_indexes(db: AsyncIOMotorDatabase[dict[str, Any]]) -> None:
    """Sync MongoDB indexes to the desired state defined in INDEX_DEFINITIONS."""
    for collection_name, desired_indexes in INDEX_DEFINITIONS.items():
        collection = db[collection_name]
        existing = await collection.index_information()

        desired_names = {idx.document["name"] for idx in desired_indexes}

        for name in list(existing.keys()):
            if name.startswith(MANAGED_INDEX_PREFIX) and name not in desired_names:
                await collection.drop_index(name)
                logger.info("index_dropped", collection=collection_name, index=name)

        for idx in desired_indexes:
            name = idx.document["name"]
            if name in existing:
                existing_key = existing[name]["key"]
                desired_key = idx.document["key"]
                if existing_key != desired_key:
                    await collection.drop_index(name)
                    await collection.create_indexes([idx])
                    logger.info(
                        "index_recreated", collection=collection_name, index=name
                    )
            else:
                await collection.create_indexes([idx])
                logger.info("index_created", collection=collection_name, index=name)


def get_database() -> AsyncIOMotorDatabase[dict[str, Any]]:
    """Return the active database instance (raises if not initialized)."""
    if _db is None:
        raise RuntimeError("Database not initialized. Call init_db() first.")
    return _db


async def get_db() -> AsyncIOMotorDatabase[dict[str, Any]]:
    """FastAPI dependency that returns the active MongoDB database."""
    return get_database()
