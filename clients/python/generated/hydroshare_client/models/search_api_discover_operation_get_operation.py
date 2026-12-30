from enum import Enum


class SearchApiDiscoverOperationGetOperation(str, Enum):
    FACETS = "facets"
    SEARCH = "search"
    TYPEAHEAD = "typeahead"

    def __str__(self) -> str:
        return str(self.value)
