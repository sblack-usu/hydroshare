from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.publisher_organization_type import PublisherOrganizationType
from ..types import UNSET, Unset

T = TypeVar("T", bound="PublisherOrganization")


@_attrs_define
class PublisherOrganization:
    """
    Attributes:
        name (str): Name of the publishing organization.
        type_ (PublisherOrganizationType | Unset):  Default: PublisherOrganizationType.ORGANIZATION.
        address (str | Unset): Full address for the organization - e.g., “8200 Old Main Hill, Logan, UT 84322-8200”.
        url (str | Unset): A URL to the homepage for the publisher organization or repository.
    """

    name: str
    type_: PublisherOrganizationType | Unset = PublisherOrganizationType.ORGANIZATION
    address: str | Unset = UNSET
    url: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        type_: str | Unset = UNSET
        if not isinstance(self.type_, Unset):
            type_ = self.type_.value

        address = self.address

        url = self.url

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "name": name,
            }
        )
        if type_ is not UNSET:
            field_dict["@type"] = type_
        if address is not UNSET:
            field_dict["address"] = address
        if url is not UNSET:
            field_dict["url"] = url

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name")

        _type_ = d.pop("@type", UNSET)
        type_: PublisherOrganizationType | Unset
        if isinstance(_type_, Unset):
            type_ = UNSET
        else:
            type_ = PublisherOrganizationType(_type_)

        address = d.pop("address", UNSET)

        url = d.pop("url", UNSET)

        publisher_organization = cls(
            name=name,
            type_=type_,
            address=address,
            url=url,
        )

        publisher_organization.additional_properties = d
        return publisher_organization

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
