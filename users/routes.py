"""Auth routes — register / login / me."""

from typing import Any

from fastapi import APIRouter, Depends
from motor.motor_asyncio import AsyncIOMotorDatabase

from shared.auth import AuthContext, get_auth_context
from shared.database import get_db
from users.schemas import LoginRequest, RegisterRequest, TokenResponse, UserResponse
from users.service import UserService

router = APIRouter()


def _service(
    db: AsyncIOMotorDatabase[dict[str, Any]] = Depends(get_db),
) -> UserService:
    return UserService(db)


@router.post("/register", response_model=TokenResponse, status_code=201)
async def register(
    body: RegisterRequest,
    service: UserService = Depends(_service),
) -> TokenResponse:
    return await service.register(body)


@router.post("/login", response_model=TokenResponse)
async def login(
    body: LoginRequest,
    service: UserService = Depends(_service),
) -> TokenResponse:
    return await service.login(body)


@router.get("/me", response_model=UserResponse)
async def me(
    auth: AuthContext = Depends(get_auth_context),
    service: UserService = Depends(_service),
) -> UserResponse:
    return await service.get_me(auth.user_id)
