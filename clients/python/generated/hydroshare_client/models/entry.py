from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.entry_privilege import EntryPrivilege

T = TypeVar("T", bound="Entry")


@_attrs_define
class Entry:
    """
    Attributes:
        id (int):
        user (int):
        grantor (int):
        resource (str):
        privilege (EntryPrivilege):
    """

    id: int
    user: int
    grantor: int
    resource: str
    privilege: EntryPrivilege
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        user = self.user

        grantor = self.grantor

        resource = self.resource

        privilege = self.privilege.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "user": user,
                "grantor": grantor,
                "resource": resource,
                "privilege": privilege,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = d.pop("id")

        user = d.pop("user")

        grantor = d.pop("grantor")

        resource = d.pop("resource")

        privilege = EntryPrivilege(d.pop("privilege"))

        entry = cls(
            id=id,
            user=user,
            grantor=grantor,
            resource=resource,
            privilege=privilege,
        )

        entry.additional_properties = d
        return entry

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
