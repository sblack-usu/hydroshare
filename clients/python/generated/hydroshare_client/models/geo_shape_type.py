from enum import Enum


class GeoShapeType(str, Enum):
    GEOSHAPE = "GeoShape"

    def __str__(self) -> str:
        return str(self.value)
