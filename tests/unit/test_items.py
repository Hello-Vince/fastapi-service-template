"""Unit tests for items CRUD + version CAS."""

from typing import Any

import pytest

from items.schemas import CreateItemRequest, UpdateItemRequest
from items.service import ItemService
from shared.auth import AuthContext
from shared.enums import ItemStatus
from shared.exceptions import ConflictError, NotFoundError
from shared.models import PaginationParams
from tests.conftest import TENANT_ID, USER_ID


@pytest.fixture
def auth() -> AuthContext:
    return AuthContext(user_id=USER_ID, tenant_id=TENANT_ID, token="t")


@pytest.mark.asyncio
async def test_create_and_get_item(mock_db: Any, auth: AuthContext) -> None:
    service = ItemService(mock_db)
    created = await service.create(
        CreateItemRequest(name="Widget", description="A widget"),
        auth,
    )
    assert created.name == "Widget"
    assert created.tenant_id == TENANT_ID
    assert created.version == 0

    fetched = await service.get(created.id, auth)
    assert fetched.id == created.id


@pytest.mark.asyncio
async def test_list_items(mock_db: Any, auth: AuthContext) -> None:
    service = ItemService(mock_db)
    await service.create(CreateItemRequest(name="A"), auth)
    await service.create(CreateItemRequest(name="B"), auth)
    page = await service.list(auth, PaginationParams(page=1, page_size=10))
    assert page.total == 2
    assert len(page.items) == 2


@pytest.mark.asyncio
async def test_update_with_version_cas(mock_db: Any, auth: AuthContext) -> None:
    service = ItemService(mock_db)
    created = await service.create(CreateItemRequest(name="Original"), auth)

    updated = await service.update(
        created.id,
        UpdateItemRequest(name="Renamed", expected_version=0),
        auth,
    )
    assert updated.name == "Renamed"
    assert updated.version == 1

    with pytest.raises(ConflictError, match="modified by another request"):
        await service.update(
            created.id,
            UpdateItemRequest(name="Stale", expected_version=0),
            auth,
        )


@pytest.mark.asyncio
async def test_tenant_isolation(mock_db: Any, auth: AuthContext) -> None:
    service = ItemService(mock_db)
    created = await service.create(CreateItemRequest(name="Secret"), auth)
    other = AuthContext(user_id="other", tenant_id="other-tenant", token="t")
    with pytest.raises(NotFoundError):
        await service.get(created.id, other)


@pytest.mark.asyncio
async def test_soft_delete(mock_db: Any, auth: AuthContext) -> None:
    service = ItemService(mock_db)
    created = await service.create(CreateItemRequest(name="Doomed"), auth)
    deleted = await service.delete(created.id, auth)
    assert deleted.status == ItemStatus.DELETED

    page = await service.list(auth, PaginationParams())
    assert page.total == 0
