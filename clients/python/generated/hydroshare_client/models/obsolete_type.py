from enum import Enum


class ObsoleteType(str, Enum):
    DEFINEDTERM = "DefinedTerm"

    def __str__(self) -> str:
        return str(self.value)
