from enum import Enum


class MediaObjectType(str, Enum):
    MEDIAOBJECT = "MediaObject"

    def __str__(self) -> str:
        return str(self.value)
