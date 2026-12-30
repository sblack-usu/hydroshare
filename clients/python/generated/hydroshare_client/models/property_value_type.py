from enum import Enum


class PropertyValueType(str, Enum):
    PROPERTYVALUE = "PropertyValue"

    def __str__(self) -> str:
        return str(self.value)
