from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.contributor_type import ContributorType
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.affiliation import Affiliation


T = TypeVar("T", bound="Contributor")


@_attrs_define
class Contributor:
    """
    Attributes:
        name (str): A string containing the full name of the person. Personal name format: Family Name, Given Name.
        type_ (ContributorType | Unset): A person. Default: ContributorType.PERSON.
        affiliation (Affiliation | Unset):
        email (str | Unset): A string containing an email address for the contributor.
        identifier (str | Unset): ORCID identifier for contributor.
    """

    name: str
    type_: ContributorType | Unset = ContributorType.PERSON
    affiliation: Affiliation | Unset = UNSET
    email: str | Unset = UNSET
    identifier: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        type_: str | Unset = UNSET
        if not isinstance(self.type_, Unset):
            type_ = self.type_.value

        affiliation: dict[str, Any] | Unset = UNSET
        if not isinstance(self.affiliation, Unset):
            affiliation = self.affiliation.to_dict()

        email = self.email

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
        if affiliation is not UNSET:
            field_dict["affiliation"] = affiliation
        if email is not UNSET:
            field_dict["email"] = email
        if identifier is not UNSET:
            field_dict["identifier"] = identifier

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.affiliation import Affiliation

        d = dict(src_dict)
        name = d.pop("name")

        _type_ = d.pop("@type", UNSET)
        type_: ContributorType | Unset
        if isinstance(_type_, Unset):
            type_ = UNSET
        else:
            type_ = ContributorType(_type_)

        _affiliation = d.pop("affiliation", UNSET)
        affiliation: Affiliation | Unset
        if isinstance(_affiliation, Unset):
            affiliation = UNSET
        else:
            affiliation = Affiliation.from_dict(_affiliation)

        email = d.pop("email", UNSET)

        identifier = d.pop("identifier", UNSET)

        contributor = cls(
            name=name,
            type_=type_,
            affiliation=affiliation,
            email=email,
            identifier=identifier,
        )

        contributor.additional_properties = d
        return contributor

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
