from enum import Enum


class ProviderType(str, Enum):
    PERSON = "Person"

    def __str__(self) -> str:
        return str(self.value)
