"""Unit tests for auth (register / login / me)."""

from collections.abc import Iterator
from typing import Any

import pytest

from shared.auth import create_access_token
from shared.config import get_settings
from shared.exceptions import ConflictError, UnauthorizedError
from users.schemas import LoginRequest, RegisterRequest
from users.service import UserService


@pytest.fixture(autouse=True)
def _jwt_secret(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    monkeypatch.setenv("JWT_SECRET", "test-secret-for-unit-tests-32chars!!")
    monkeypatch.setenv("TESTING", "1")
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


@pytest.mark.asyncio
async def test_register_and_login(mock_db: Any) -> None:
    service = UserService(mock_db)
    token = await service.register(
        RegisterRequest(
            email="alice@example.com",
            password="password123",
            tenant_id="tenant-a",
        )
    )
    assert token.access_token
    assert token.token_type == "bearer"

    login = await service.login(
        LoginRequest(email="alice@example.com", password="password123")
    )
    assert login.access_token


@pytest.mark.asyncio
async def test_register_duplicate_email(mock_db: Any) -> None:
    service = UserService(mock_db)
    req = RegisterRequest(
        email="bob@example.com",
        password="password123",
        tenant_id="tenant-a",
    )
    await service.register(req)
    with pytest.raises(ConflictError):
        await service.register(req)


@pytest.mark.asyncio
async def test_login_bad_password(mock_db: Any) -> None:
    service = UserService(mock_db)
    await service.register(
        RegisterRequest(
            email="carol@example.com",
            password="password123",
            tenant_id="tenant-a",
        )
    )
    with pytest.raises(UnauthorizedError):
        await service.login(
            LoginRequest(email="carol@example.com", password="wrong-password")
        )


@pytest.mark.asyncio
async def test_get_me(mock_db: Any) -> None:
    service = UserService(mock_db)
    await service.register(
        RegisterRequest(
            email="dave@example.com",
            password="password123",
            tenant_id="tenant-a",
        )
    )
    user = await service.repo.get_by_email("dave@example.com")
    assert user is not None
    me = await service.get_me(user.id)
    assert me.email == "dave@example.com"
    assert me.tenant_id == "tenant-a"


def test_create_access_token_roundtrip() -> None:
    token = create_access_token(user_id="u1", tenant_id="t1")
    assert isinstance(token, str)
    assert len(token) > 20
