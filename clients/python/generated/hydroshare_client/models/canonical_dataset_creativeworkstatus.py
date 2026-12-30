from enum import Enum


class CanonicalDatasetCreativeworkstatus(str, Enum):
    PRIVATE = "Private"
    PUBLISHED = "Published"

    def __str__(self) -> str:
        return str(self.value)
