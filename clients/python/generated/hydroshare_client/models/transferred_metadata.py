from enum import Enum


class TransferredMetadata(str, Enum):
    ABSENT = "absent"
    COPIED = "copied"
    PRESERVED = "preserved"

    def __str__(self) -> str:
        return str(self.value)
