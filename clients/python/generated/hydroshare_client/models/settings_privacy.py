from enum import Enum


class SettingsPrivacy(str, Enum):
    DISCOVERABLE = "discoverable"
    PRIVATE = "private"
    PUBLIC = "public"

    def __str__(self) -> str:
        return str(self.value)
