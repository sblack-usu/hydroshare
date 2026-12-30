from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="Discoverable")


@_attrs_define
class Discoverable:
    """
    Attributes:
        type_ (str | Unset):  Default: 'DefinedTerm'.
        description (str | Unset): The description of the item being defined. Default: 'The resource is discoverable and
            can be found through search engines or other discovery mechanisms'.
        name (str | Unset):  Default: 'Discoverable'.
    """

    type_: str | Unset = "DefinedTerm"
    description: str | Unset = (
        "The resource is discoverable and can be found through search engines or other discovery mechanisms"
    )
    name: str | Unset = "Discoverable"
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        type_ = self.type_

        description = self.description

        name = self.name

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if type_ is not UNSET:
            field_dict["@type"] = type_
        if description is not UNSET:
            field_dict["description"] = description
        if name is not UNSET:
            field_dict["name"] = name

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        type_ = d.pop("@type", UNSET)

        description = d.pop("description", UNSET)

        name = d.pop("name", UNSET)

        discoverable = cls(
            type_=type_,
            description=description,
            name=name,
        )

        discoverable.additional_properties = d
        return discoverable

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> Any:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: Any) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
