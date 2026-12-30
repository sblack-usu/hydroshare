from enum import Enum


class ConfigurationProfile(str, Enum):
    GENERIC = "generic"
    SCIENTIFIC = "scientific"

    def __str__(self) -> str:
        return str(self.value)
