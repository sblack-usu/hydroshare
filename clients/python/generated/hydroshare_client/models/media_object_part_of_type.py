from enum import Enum


class MediaObjectPartOfType(str, Enum):
    CREATIVEWORK = "CreativeWork"

    def __str__(self) -> str:
        return str(self.value)
