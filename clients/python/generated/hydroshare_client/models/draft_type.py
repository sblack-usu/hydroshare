from enum import Enum


class DraftType(str, Enum):
    DEFINEDTERM = "DefinedTerm"

    def __str__(self) -> str:
        return str(self.value)
