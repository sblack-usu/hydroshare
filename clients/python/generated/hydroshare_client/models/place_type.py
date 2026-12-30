from enum import Enum


class PlaceType(str, Enum):
    PLACE = "Place"

    def __str__(self) -> str:
        return str(self.value)
