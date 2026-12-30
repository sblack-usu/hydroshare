from enum import Enum


class HasPartType(str, Enum):
    CREATIVEWORK = "CreativeWork"

    def __str__(self) -> str:
        return str(self.value)
