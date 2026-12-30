from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.group_entry_privilege import GroupEntryPrivilege

T = TypeVar("T", bound="GroupEntry")


@_attrs_define
class GroupEntry:
    """
    Attributes:
        id (int):
        group (int):
        grantor (int):
        resource (str):
        privilege (GroupEntryPrivilege):
    """

    id: int
    group: int
    grantor: int
    resource: str
    privilege: GroupEntryPrivilege
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        group = self.group

        grantor = self.grantor

        resource = self.resource

        privilege = self.privilege.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "group": group,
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

        group = d.pop("group")

        grantor = d.pop("grantor")

        resource = d.pop("resource")

        privilege = GroupEntryPrivilege(d.pop("privilege"))

        group_entry = cls(
            id=id,
            group=group,
            grantor=grantor,
            resource=resource,
            privilege=privilege,
        )

        group_entry.additional_properties = d
        return group_entry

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
