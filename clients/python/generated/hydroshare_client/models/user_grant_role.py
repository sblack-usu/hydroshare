from enum import Enum


class UserGrantRole(str, Enum):
    CHANGE = "Change"
    OWNER = "Owner"
    VIEW = "View"

    def __str__(self) -> str:
        return str(self.value)
