from enum import Enum


class RasterEditsClearItem(str, Enum):
    DESCRIPTION = "description"
    UNIT = "unit"

    def __str__(self) -> str:
        return str(self.value)
