"""Item request / response DTOs."""

from pydantic import BaseModel, Field

from shared.enums import ItemStatus
from shared.schemas import UtcDatetime


class CreateItemRequest(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=2000)


class UpdateItemRequest(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=2000)
    status: ItemStatus | None = None
    expected_version: int | None = None


class ItemResponse(BaseModel):
    id: str
    tenant_id: str
    name: str
    description: str | None
    status: ItemStatus
    version: int
    created_at: UtcDatetime
    updated_at: UtcDatetime
