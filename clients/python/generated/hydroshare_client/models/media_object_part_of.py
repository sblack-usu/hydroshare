from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.media_object_part_of_type import MediaObjectPartOfType
from ..types import UNSET, Unset

T = TypeVar("T", bound="MediaObjectPartOf")


@_attrs_define
class MediaObjectPartOf:
    """
    Attributes:
        type_ (MediaObjectPartOfType | Unset): Submission type can include various forms of content, such as datasets,
            software source code, digital documents, etc. Default: MediaObjectPartOfType.CREATIVEWORK.
        description (str | Unset): Information about a related metadata document.
        name (str | Unset): Submission's name or title
        url (str | Unset): The URL address to the related metadata document.
    """

    type_: MediaObjectPartOfType | Unset = MediaObjectPartOfType.CREATIVEWORK
    description: str | Unset = UNSET
    name: str | Unset = UNSET
    url: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        type_: str | Unset = UNSET
        if not isinstance(self.type_, Unset):
            type_ = self.type_.value

        description = self.description

        name = self.name

        url = self.url

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if type_ is not UNSET:
            field_dict["@type"] = type_
        if description is not UNSET:
            field_dict["description"] = description
        if name is not UNSET:
            field_dict["name"] = name
        if url is not UNSET:
            field_dict["url"] = url

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        _type_ = d.pop("@type", UNSET)
        type_: MediaObjectPartOfType | Unset
        if isinstance(_type_, Unset):
            type_ = UNSET
        else:
            type_ = MediaObjectPartOfType(_type_)

        description = d.pop("description", UNSET)

        name = d.pop("name", UNSET)

        url = d.pop("url", UNSET)

        media_object_part_of = cls(
            type_=type_,
            description=description,
            name=name,
            url=url,
        )

        media_object_part_of.additional_properties = d
        return media_object_part_of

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
