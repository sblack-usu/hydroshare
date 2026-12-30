from enum import Enum


class Language(str, Enum):
    ENG = "eng"
    ESP = "esp"

    def __str__(self) -> str:
        return str(self.value)
