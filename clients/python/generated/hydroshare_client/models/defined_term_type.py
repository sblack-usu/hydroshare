from enum import Enum


class DefinedTermType(str, Enum):
    DEFINEDTERM = "DefinedTerm"

    def __str__(self) -> str:
        return str(self.value)
