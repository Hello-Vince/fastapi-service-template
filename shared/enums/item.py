"""Item status enum."""

from enum import Enum


class ItemStatus(str, Enum):
    ACTIVE = "active"
    ARCHIVED = "archived"
    DELETED = "deleted"

    @property
    def is_terminal(self) -> bool:
        return self in (ItemStatus.DELETED,)
