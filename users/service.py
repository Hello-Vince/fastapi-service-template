"""User / auth business logic."""

from typing import Any

import structlog
from motor.motor_asyncio import AsyncIOMotorDatabase
from pwdlib import PasswordHash
from pymongo.errors import DuplicateKeyError

from shared.auth import create_access_token
from shared.exceptions import ConflictError, UnauthorizedError, ValidationError
from users.models import UserDocument
from users.repository import UserRepository
from users.schemas import LoginRequest, RegisterRequest, TokenResponse, UserResponse

logger = structlog.get_logger(__name__)

_password_hash = PasswordHash.recommended()


class UserService:
    def __init__(self, db: AsyncIOMotorDatabase[dict[str, Any]]):
        self.repo = UserRepository(db)

    def _to_response(self, user: UserDocument) -> UserResponse:
        return UserResponse(
            id=user.id,
            email=user.email,
            tenant_id=user.tenant_id,
            is_active=user.is_active,
            version=user.version,
            created_at=user.created_at,
            updated_at=user.updated_at,
        )

    async def register(self, request: RegisterRequest) -> TokenResponse:
        existing = await self.repo.get_by_email(request.email)
        if existing is not None:
            raise ConflictError("A user with this email already exists")

        if len(request.password) < 8:
            raise ValidationError(
                "Password must be at least 8 characters", field="password"
            )

        user = UserDocument(
            email=request.email.lower(),
            password_hash=_password_hash.hash(request.password),
            tenant_id=request.tenant_id,
        )
        try:
            await self.repo.create(user)
        except DuplicateKeyError as exc:
            raise ConflictError("A user with this email already exists") from exc

        token = create_access_token(user_id=user.id, tenant_id=user.tenant_id)
        logger.info("user_registered", user_id=user.id, tenant_id=user.tenant_id)
        return TokenResponse(access_token=token)

    async def login(self, request: LoginRequest) -> TokenResponse:
        user = await self.repo.get_by_email(request.email)
        if user is None or not user.is_active:
            raise UnauthorizedError("Invalid email or password")
        if not _password_hash.verify(request.password, user.password_hash):
            raise UnauthorizedError("Invalid email or password")

        token = create_access_token(user_id=user.id, tenant_id=user.tenant_id)
        logger.info("user_logged_in", user_id=user.id, tenant_id=user.tenant_id)
        return TokenResponse(access_token=token)

    async def get_me(self, user_id: str) -> UserResponse:
        user = await self.repo.get_by_id(user_id)
        return self._to_response(user)
