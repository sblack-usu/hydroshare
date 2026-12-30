from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.incomplete_type import IncompleteType
from ..types import UNSET, Unset

T = TypeVar("T", bound="Incomplete")


@_attrs_define
class Incomplete:
    """
    Attributes:
        type_ (IncompleteType | Unset):  Default: IncompleteType.DEFINEDTERM.
        description (str | Unset): The description of the item being defined. Default: 'Data collection is ongoing or
            the resource is not completed'.
        name (str | Unset):  Default: 'Incomplete'.
    """

    type_: IncompleteType | Unset = IncompleteType.DEFINEDTERM
    description: str | Unset = "Data collection is ongoing or the resource is not completed"
    name: str | Unset = "Incomplete"
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        type_: str | Unset = UNSET
        if not isinstance(self.type_, Unset):
            type_ = self.type_.value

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
        _type_ = d.pop("@type", UNSET)
        type_: IncompleteType | Unset
        if isinstance(_type_, Unset):
            type_ = UNSET
        else:
            type_ = IncompleteType(_type_)

        description = d.pop("description", UNSET)

        name = d.pop("name", UNSET)

        incomplete = cls(
            type_=type_,
            description=description,
            name=name,
        )

        incomplete.additional_properties = d
        return incomplete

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
