from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.subject_of_type import SubjectOfType
from ..types import UNSET, Unset

T = TypeVar("T", bound="SubjectOf")


@_attrs_define
class SubjectOf:
    """
    Attributes:
        type_ (SubjectOfType | Unset): Submission type can include various forms of content, such as datasets, software
            source code, digital documents, etc. Default: SubjectOfType.CREATIVEWORK.
        description (str | Unset): Information about a related resource that is about or describes this resource - e.g.,
            a related metadata document describing the resource.
        name (str | Unset): Submission's name or title
        url (str | Unset): The URL address that serves as a reference to access additional details related to the
            record. It is important to note that this type of metadata solely pertains to the record itself and may not
            necessarily be an integral component of the record, unlike the HasPart metadata.
    """

    type_: SubjectOfType | Unset = SubjectOfType.CREATIVEWORK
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
        type_: SubjectOfType | Unset
        if isinstance(_type_, Unset):
            type_ = UNSET
        else:
            type_ = SubjectOfType(_type_)

        description = d.pop("description", UNSET)

        name = d.pop("name", UNSET)

        url = d.pop("url", UNSET)

        subject_of = cls(
            type_=type_,
            description=description,
            name=name,
            url=url,
        )

        subject_of.additional_properties = d
        return subject_of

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
