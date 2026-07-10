"""User repository — async MongoDB CRUD."""

from datetime import UTC, datetime
from typing import Any

from motor.motor_asyncio import AsyncIOMotorDatabase

from shared.exceptions import NotFoundError
from users.models import UserDocument


class UserRepository:
    def __init__(self, db: AsyncIOMotorDatabase[dict[str, Any]]):
        self.collection = db["users"]

    async def create(self, user: UserDocument) -> UserDocument:
        await self.collection.insert_one(user.model_dump_for_mongo())
        return user

    async def get_by_id(self, user_id: str) -> UserDocument:
        doc = await self.collection.find_one({"_id": user_id})
        if doc is None:
            raise NotFoundError("User", user_id)
        return UserDocument(**doc)

    async def get_by_email(self, email: str) -> UserDocument | None:
        doc = await self.collection.find_one({"email": email.lower()})
        if doc is None:
            return None
        return UserDocument(**doc)

    async def update(
        self,
        user_id: str,
        updates: dict[str, Any],
        *,
        expected_version: int | None = None,
    ) -> UserDocument | None:
        filt: dict[str, Any] = {"_id": user_id}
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
        return UserDocument(**result)
