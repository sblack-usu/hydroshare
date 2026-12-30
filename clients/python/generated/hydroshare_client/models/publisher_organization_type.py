from enum import Enum


class PublisherOrganizationType(str, Enum):
    ORGANIZATION = "Organization"

    def __str__(self) -> str:
        return str(self.value)
