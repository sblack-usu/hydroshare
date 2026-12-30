from enum import Enum


class CreativeWorkType(str, Enum):
    CREATIVEWORK = "CreativeWork"

    def __str__(self) -> str:
        return str(self.value)
