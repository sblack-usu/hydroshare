from enum import Enum


class RelationType(str, Enum):
    CREATIVEWORK = "CreativeWork"

    def __str__(self) -> str:
        return str(self.value)
