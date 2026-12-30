from enum import Enum


class SpatialReferenceType(str, Enum):
    SPATIALREFERENCE = "SpatialReference"

    def __str__(self) -> str:
        return str(self.value)
