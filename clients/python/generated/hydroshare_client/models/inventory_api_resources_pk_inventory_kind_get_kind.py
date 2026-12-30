from enum import Enum


class InventoryApiResourcesPkInventoryKindGetKind(str, Enum):
    EXPORT = "export"
    FILES = "files"
    TYPES = "types"

    def __str__(self) -> str:
        return str(self.value)
