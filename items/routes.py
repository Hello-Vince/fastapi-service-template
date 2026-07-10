"""Item CRUD routes."""

from typing import Any

from fastapi import APIRouter, Depends, Query
from motor.motor_asyncio import AsyncIOMotorDatabase

from items.schemas import CreateItemRequest, ItemResponse, UpdateItemRequest
from items.service import ItemService
from shared.auth import AuthContext, get_auth_context
from shared.database import get_db
from shared.models import PaginatedResponse, PaginationParams

router = APIRouter()


def _service(
    db: AsyncIOMotorDatabase[dict[str, Any]] = Depends(get_db),
) -> ItemService:
    return ItemService(db)


@router.post("", response_model=ItemResponse, status_code=201)
async def create_item(
    body: CreateItemRequest,
    auth: AuthContext = Depends(get_auth_context),
    service: ItemService = Depends(_service),
) -> ItemResponse:
    return await service.create(body, auth)


@router.get("", response_model=PaginatedResponse[ItemResponse])
async def list_items(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    auth: AuthContext = Depends(get_auth_context),
    service: ItemService = Depends(_service),
) -> PaginatedResponse[ItemResponse]:
    return await service.list(auth, PaginationParams(page=page, page_size=page_size))


@router.get("/{item_id}", response_model=ItemResponse)
async def get_item(
    item_id: str,
    auth: AuthContext = Depends(get_auth_context),
    service: ItemService = Depends(_service),
) -> ItemResponse:
    return await service.get(item_id, auth)


@router.put("/{item_id}", response_model=ItemResponse)
async def update_item(
    item_id: str,
    body: UpdateItemRequest,
    auth: AuthContext = Depends(get_auth_context),
    service: ItemService = Depends(_service),
) -> ItemResponse:
    return await service.update(item_id, body, auth)


@router.delete("/{item_id}", response_model=ItemResponse)
async def delete_item(
    item_id: str,
    auth: AuthContext = Depends(get_auth_context),
    service: ItemService = Depends(_service),
) -> ItemResponse:
    return await service.delete(item_id, auth)
