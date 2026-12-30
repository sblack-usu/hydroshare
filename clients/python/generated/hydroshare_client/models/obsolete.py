from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.obsolete_type import ObsoleteType
from ..types import UNSET, Unset

T = TypeVar("T", bound="Obsolete")


@_attrs_define
class Obsolete:
    """
    Attributes:
        type_ (ObsoleteType | Unset):  Default: ObsoleteType.DEFINEDTERM.
        description (str | Unset): The description of the item being defined. Default: 'The resource has been replaced
            by a newer version, or the resource is no longer considered applicable'.
        name (str | Unset):  Default: 'Obsolete'.
    """

    type_: ObsoleteType | Unset = ObsoleteType.DEFINEDTERM
    description: str | Unset = (
        "The resource has been replaced by a newer version, or the resource is no longer considered applicable"
    )
    name: str | Unset = "Obsolete"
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
        type_: ObsoleteType | Unset
        if isinstance(_type_, Unset):
            type_ = UNSET
        else:
            type_ = ObsoleteType(_type_)

        description = d.pop("description", UNSET)

        name = d.pop("name", UNSET)

        obsolete = cls(
            type_=type_,
            description=description,
            name=name,
        )

        obsolete.additional_properties = d
        return obsolete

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
