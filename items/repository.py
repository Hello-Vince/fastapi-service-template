"""Item repository — tenant-scoped async MongoDB CRUD."""

from datetime import UTC, datetime
from typing import Any

from motor.motor_asyncio import AsyncIOMotorDatabase

from items.models import ItemDocument
from shared.enums import ItemStatus
from shared.exceptions import NotFoundError
from shared.models import PaginationParams


class ItemRepository:
    def __init__(self, db: AsyncIOMotorDatabase[dict[str, Any]]):
        self.collection = db["items"]

    async def create(self, item: ItemDocument) -> ItemDocument:
        await self.collection.insert_one(item.model_dump_for_mongo())
        return item

    async def get_by_id(self, item_id: str, tenant_id: str) -> ItemDocument:
        doc = await self.collection.find_one({"_id": item_id, "tenant_id": tenant_id})
        if doc is None:
            raise NotFoundError("Item", item_id)
        return ItemDocument(**doc)

    async def list_by_tenant(
        self,
        tenant_id: str,
        pagination: PaginationParams,
    ) -> tuple[list[ItemDocument], int]:
        filt = {"tenant_id": tenant_id, "status": {"$ne": ItemStatus.DELETED.value}}
        total = await self.collection.count_documents(filt)
        cursor = (
            self.collection.find(filt)
            .sort("created_at", -1)
            .skip(pagination.skip)
            .limit(pagination.limit)
        )
        docs = await cursor.to_list(length=pagination.limit)
        return [ItemDocument(**d) for d in docs], total

    async def update(
        self,
        item_id: str,
        tenant_id: str,
        updates: dict[str, Any],
        *,
        expected_version: int | None = None,
    ) -> ItemDocument | None:
        filt: dict[str, Any] = {"_id": item_id, "tenant_id": tenant_id}
        if expected_version is not None:
            filt["version"] = expected_version
        updates = {**updates, "updated_at": datetime.now(tz=UTC)}
        result: dict[str, Any] | None = await self.collection.find_one_and_update(
            filt,
            {"$set": updates, "$inc": {"version": 1}},
            return_document=True,
        )
        if result is None:
            return None
        return ItemDocument(**result)

    async def soft_delete(self, item_id: str, tenant_id: str) -> ItemDocument | None:
        return await self.update(
            item_id,
            tenant_id,
            {"status": ItemStatus.DELETED.value},
        )
