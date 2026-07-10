"""Integration tests — real MongoDB via testcontainers."""

from collections.abc import AsyncIterator
from typing import Any

import pytest
import pytest_asyncio
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from testcontainers.mongodb import MongoDbContainer

from items.schemas import CreateItemRequest, UpdateItemRequest
from items.service import ItemService
from shared.auth import AuthContext
from shared.database import INDEX_DEFINITIONS, ensure_indexes
from shared.exceptions import ConflictError
from users.schemas import RegisterRequest
from users.service import UserService


@pytest.fixture(scope="module")
def mongo_url() -> Any:
    with MongoDbContainer("mongo:7.0") as mongo:
        yield mongo.get_connection_url()


@pytest_asyncio.fixture
async def db(mongo_url: str) -> AsyncIterator[AsyncIOMotorDatabase[dict[str, Any]]]:
    client: AsyncIOMotorClient[dict[str, Any]] = AsyncIOMotorClient(mongo_url)
    database = client["it_template"]
    await ensure_indexes(database)
    yield database
    for name in INDEX_DEFINITIONS:
        await database[name].delete_many({})
    client.close()


@pytest.fixture
def auth() -> AuthContext:
    return AuthContext(
        user_id="it-user",
        tenant_id="it-tenant",
        token="it-token",
    )


@pytest.mark.asyncio
async def test_item_crud_roundtrip(
    db: AsyncIOMotorDatabase[dict[str, Any]],
    auth: AuthContext,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("JWT_SECRET", "it-secret")
    monkeypatch.setenv("TESTING", "1")

    service = ItemService(db)
    created = await service.create(
        CreateItemRequest(name="IT Widget", description="integration"),
        auth,
    )
    fetched = await service.get(created.id, auth)
    assert fetched.name == "IT Widget"

    updated = await service.update(
        created.id,
        UpdateItemRequest(name="IT Widget v2", expected_version=0),
        auth,
    )
    assert updated.version == 1

    with pytest.raises(ConflictError):
        await service.update(
            created.id,
            UpdateItemRequest(name="stale", expected_version=0),
            auth,
        )


@pytest.mark.asyncio
async def test_user_register_unique_email(
    db: AsyncIOMotorDatabase[dict[str, Any]],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("JWT_SECRET", "it-secret")
    monkeypatch.setenv("TESTING", "1")
    from shared.config import get_settings

    get_settings.cache_clear()

    service = UserService(db)
    await service.register(
        RegisterRequest(
            email="it@example.com",
            password="password123",
            tenant_id="it-tenant",
        )
    )
    with pytest.raises(ConflictError):
        await service.register(
            RegisterRequest(
                email="it@example.com",
                password="password123",
                tenant_id="it-tenant",
            )
        )
    get_settings.cache_clear()
