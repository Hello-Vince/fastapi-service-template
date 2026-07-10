"""Item business logic."""

from typing import Any

import structlog
from motor.motor_asyncio import AsyncIOMotorDatabase

from items.models import ItemDocument
from items.repository import ItemRepository
from items.schemas import CreateItemRequest, ItemResponse, UpdateItemRequest
from shared.auth import AuthContext
from shared.enums import ItemStatus
from shared.exceptions import ConflictError, NotFoundError
from shared.models import PaginatedResponse, PaginationParams

logger = structlog.get_logger(__name__)


class ItemService:
    def __init__(self, db: AsyncIOMotorDatabase[dict[str, Any]]):
        self.repo = ItemRepository(db)

    def _to_response(self, item: ItemDocument) -> ItemResponse:
        return ItemResponse(
            id=item.id,
            tenant_id=item.tenant_id,
            name=item.name,
            description=item.description,
            status=item.status,
            version=item.version,
            created_at=item.created_at,
            updated_at=item.updated_at,
        )

    async def create(
        self, request: CreateItemRequest, auth: AuthContext
    ) -> ItemResponse:
        item = ItemDocument(
            tenant_id=auth.tenant_id,
            name=request.name,
            description=request.description,
        )
        await self.repo.create(item)
        logger.info(
            "item_created",
            item_id=item.id,
            tenant_id=auth.tenant_id,
        )
        return self._to_response(item)

    async def get(self, item_id: str, auth: AuthContext) -> ItemResponse:
        item = await self.repo.get_by_id(item_id, auth.tenant_id)
        return self._to_response(item)

    async def list(
        self,
        auth: AuthContext,
        pagination: PaginationParams,
    ) -> PaginatedResponse[ItemResponse]:
        items, total = await self.repo.list_by_tenant(auth.tenant_id, pagination)
        return PaginatedResponse.create(
            items=[self._to_response(i) for i in items],
            total=total,
            pagination=pagination,
        )

    async def update(
        self,
        item_id: str,
        request: UpdateItemRequest,
        auth: AuthContext,
    ) -> ItemResponse:
        existing = await self.repo.get_by_id(item_id, auth.tenant_id)
        if existing.status.is_terminal:
            raise ConflictError("Cannot update a deleted item")

        updates: dict[str, Any] = {}
        if request.name is not None:
            updates["name"] = request.name
        if request.description is not None:
            updates["description"] = request.description
        if request.status is not None:
            if request.status == ItemStatus.DELETED:
                raise ConflictError("Use DELETE /items/{id} to delete an item")
            updates["status"] = request.status.value

        if not updates:
            return self._to_response(existing)

        result = await self.repo.update(
            item_id,
            auth.tenant_id,
            updates,
            expected_version=request.expected_version,
        )
        if result is None:
            if request.expected_version is not None:
                raise ConflictError(
                    "Item was modified by another request. Please reload and retry."
                )
            raise NotFoundError("Item", item_id)

        logger.info("item_updated", item_id=item_id, tenant_id=auth.tenant_id)
        return self._to_response(result)

    async def delete(self, item_id: str, auth: AuthContext) -> ItemResponse:
        existing = await self.repo.get_by_id(item_id, auth.tenant_id)
        if existing.status.is_terminal:
            return self._to_response(existing)

        result = await self.repo.soft_delete(item_id, auth.tenant_id)
        if result is None:
            raise NotFoundError("Item", item_id)
        logger.info("item_deleted", item_id=item_id, tenant_id=auth.tenant_id)
        return self._to_response(result)
