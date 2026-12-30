from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.local_group import LocalGroup
    from ..models.local_user import LocalUser
    from ..models.my_record import MyRecord


T = TypeVar("T", bound="MyResources")


@_attrs_define
class MyResources:
    """
    Attributes:
        current (int):
        groups (list[LocalGroup]):
        users (list[LocalUser]):
        resources (list[MyRecord]):
    """

    current: int
    groups: list[LocalGroup]
    users: list[LocalUser]
    resources: list[MyRecord]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        current = self.current

        groups = []
        for groups_item_data in self.groups:
            groups_item = groups_item_data.to_dict()
            groups.append(groups_item)

        users = []
        for users_item_data in self.users:
            users_item = users_item_data.to_dict()
            users.append(users_item)

        resources = []
        for resources_item_data in self.resources:
            resources_item = resources_item_data.to_dict()
            resources.append(resources_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "current": current,
                "groups": groups,
                "users": users,
                "resources": resources,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.local_group import LocalGroup
        from ..models.local_user import LocalUser
        from ..models.my_record import MyRecord

        d = dict(src_dict)
        current = d.pop("current")

        groups = []
        _groups = d.pop("groups")
        for groups_item_data in _groups:
            groups_item = LocalGroup.from_dict(groups_item_data)

            groups.append(groups_item)

        users = []
        _users = d.pop("users")
        for users_item_data in _users:
            users_item = LocalUser.from_dict(users_item_data)

            users.append(users_item)

        resources = []
        _resources = d.pop("resources")
        for resources_item_data in _resources:
            resources_item = MyRecord.from_dict(resources_item_data)

            resources.append(resources_item)

        my_resources = cls(
            current=current,
            groups=groups,
            users=users,
            resources=resources,
        )

        my_resources.additional_properties = d
        return my_resources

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
