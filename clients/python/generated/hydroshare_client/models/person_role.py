from enum import Enum


class PersonRole(str, Enum):
    MANAGER = "Manager"
    MEMBER = "Member"
    OWNER = "Owner"

    def __str__(self) -> str:
        return str(self.value)
