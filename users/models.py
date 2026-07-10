"""User document model."""

from shared.models import DocumentModel


class UserDocument(DocumentModel):
    """Local user account (password-hashed, tenant-scoped)."""

    email: str
    password_hash: str
    tenant_id: str
    is_active: bool = True
    version: int = 0
