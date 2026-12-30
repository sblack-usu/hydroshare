from enum import Enum


class EffectivePermissionPermission(str, Enum):
    EDIT = "edit"
    NONE = "none"
    OWNER = "owner"
    VIEW = "view"

    def __str__(self) -> str:
        return str(self.value)
