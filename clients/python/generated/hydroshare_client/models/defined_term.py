from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.defined_term_type import DefinedTermType
from ..types import UNSET, Unset

T = TypeVar("T", bound="DefinedTerm")


@_attrs_define
class DefinedTerm:
    """
    Attributes:
        description (str): The description of the item being defined.
        name (str): The name of the term or item being defined.
        type_ (DefinedTermType | Unset):  Default: DefinedTermType.DEFINEDTERM.
    """

    description: str
    name: str
    type_: DefinedTermType | Unset = DefinedTermType.DEFINEDTERM
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        description = self.description

        name = self.name

        type_: str | Unset = UNSET
        if not isinstance(self.type_, Unset):
            type_ = self.type_.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "description": description,
                "name": name,
            }
        )
        if type_ is not UNSET:
            field_dict["@type"] = type_

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        description = d.pop("description")

        name = d.pop("name")

        _type_ = d.pop("@type", UNSET)
        type_: DefinedTermType | Unset
        if isinstance(_type_, Unset):
            type_ = UNSET
        else:
            type_ = DefinedTermType(_type_)

        defined_term = cls(
            description=description,
            name=name,
            type_=type_,
        )

        defined_term.additional_properties = d
        return defined_term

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
