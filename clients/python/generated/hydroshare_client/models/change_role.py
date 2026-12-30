from enum import Enum


class ChangeRole(str, Enum):
    MANAGER = "Manager"
    MEMBER = "Member"
    OWNER = "Owner"

    def __str__(self) -> str:
        return str(self.value)
