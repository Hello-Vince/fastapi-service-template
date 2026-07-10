"""Shared pytest fixtures and factory helpers."""

from typing import Any
from uuid import uuid4

import pytest
from mongomock_motor import AsyncMongoMockClient

from shared.auth import AuthContext

TENANT_ID = "tenant-demo"
USER_ID = "550e8400-e29b-41d4-a716-446655440000"


def _uid() -> str:
    return str(uuid4())


@pytest.fixture
def mock_db() -> Any:
    client: Any = AsyncMongoMockClient()
    return client["test_db"]


@pytest.fixture
def auth_context() -> AuthContext:
    return AuthContext(
        user_id=USER_ID,
        tenant_id=TENANT_ID,
        token="test-token",
    )


def make_user(**overrides: Any) -> dict[str, Any]:
    defaults: dict[str, Any] = {
        "_id": _uid(),
        "email": "user@example.com",
        "password_hash": "$argon2id$placeholder",
        "tenant_id": TENANT_ID,
        "is_active": True,
        "version": 0,
    }
    defaults.update(overrides)
    return defaults


def make_item(**overrides: Any) -> dict[str, Any]:
    defaults: dict[str, Any] = {
        "_id": _uid(),
        "tenant_id": TENANT_ID,
        "name": "Sample Item",
        "description": "A demo item",
        "status": "active",
        "version": 0,
    }
    defaults.update(overrides)
    return defaults
