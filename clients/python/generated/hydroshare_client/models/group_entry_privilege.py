from enum import Enum


class GroupEntryPrivilege(str, Enum):
    CHANGE = "Change"
    VIEW = "View"

    def __str__(self) -> str:
        return str(self.value)
