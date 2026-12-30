from enum import Enum


class GrantType(str, Enum):
    GRANT = "Grant"

    def __str__(self) -> str:
        return str(self.value)
