from enum import Enum


class ExportCreativeworkstatus(str, Enum):
    PRIVATE = "Private"
    PUBLISHED = "Published"

    def __str__(self) -> str:
        return str(self.value)
