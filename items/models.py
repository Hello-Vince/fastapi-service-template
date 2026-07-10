"""Item document model."""

from shared.enums import ItemStatus
from shared.models import DocumentModel


class ItemDocument(DocumentModel):
    """Example tenant-scoped resource."""

    tenant_id: str
    name: str
    description: str | None = None
    status: ItemStatus = ItemStatus.ACTIVE
    version: int = 0
