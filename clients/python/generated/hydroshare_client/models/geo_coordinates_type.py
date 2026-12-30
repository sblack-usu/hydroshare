from enum import Enum


class GeoCoordinatesType(str, Enum):
    GEOCOORDINATES = "GeoCoordinates"

    def __str__(self) -> str:
        return str(self.value)
