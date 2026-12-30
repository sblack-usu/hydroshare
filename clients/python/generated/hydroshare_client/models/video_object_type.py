from enum import Enum


class VideoObjectType(str, Enum):
    VIDEOOBJECT = "VideoObject"

    def __str__(self) -> str:
        return str(self.value)
