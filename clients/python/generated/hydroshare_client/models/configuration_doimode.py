from enum import Enum


class ConfigurationDoimode(str, Enum):
    MOCK = "mock"
    TEST = "test"

    def __str__(self) -> str:
        return str(self.value)
