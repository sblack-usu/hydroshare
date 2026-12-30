from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.grant_type import GrantType
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.funding_organization import FundingOrganization


T = TypeVar("T", bound="Grant")


@_attrs_define
class Grant:
    """
    Attributes:
        name (str): A text string indicating the name or title of the grant or financial assistance.
        type_ (GrantType | Unset): This metadata represents details about a grant or financial assistance provided to an
            individual(s) or organization(s) for supporting the work related to the record. Default: GrantType.GRANT.
        description (str | Unset): A text string describing the grant or financial assistance.
        funder (FundingOrganization | Unset):
        identifier (str | Unset): Grant award number or other identifier.
    """

    name: str
    type_: GrantType | Unset = GrantType.GRANT
    description: str | Unset = UNSET
    funder: FundingOrganization | Unset = UNSET
    identifier: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        type_: str | Unset = UNSET
        if not isinstance(self.type_, Unset):
            type_ = self.type_.value

        description = self.description

        funder: dict[str, Any] | Unset = UNSET
        if not isinstance(self.funder, Unset):
            funder = self.funder.to_dict()

        identifier = self.identifier

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "name": name,
            }
        )
        if type_ is not UNSET:
            field_dict["@type"] = type_
        if description is not UNSET:
            field_dict["description"] = description
        if funder is not UNSET:
            field_dict["funder"] = funder
        if identifier is not UNSET:
            field_dict["identifier"] = identifier

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.funding_organization import FundingOrganization

        d = dict(src_dict)
        name = d.pop("name")

        _type_ = d.pop("@type", UNSET)
        type_: GrantType | Unset
        if isinstance(_type_, Unset):
            type_ = UNSET
        else:
            type_ = GrantType(_type_)

        description = d.pop("description", UNSET)

        _funder = d.pop("funder", UNSET)
        funder: FundingOrganization | Unset
        if isinstance(_funder, Unset):
            funder = UNSET
        else:
            funder = FundingOrganization.from_dict(_funder)

        identifier = d.pop("identifier", UNSET)

        grant = cls(
            name=name,
            type_=type_,
            description=description,
            funder=funder,
            identifier=identifier,
        )

        grant.additional_properties = d
        return grant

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
