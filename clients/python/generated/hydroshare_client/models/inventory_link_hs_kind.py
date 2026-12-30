from enum import Enum


class InventoryLinkHsKind(str, Enum):
    FILES = "files"
    TYPES = "types"

    def __str__(self) -> str:
        return str(self.value)
