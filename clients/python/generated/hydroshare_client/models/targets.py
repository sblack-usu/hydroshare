from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.local_name import LocalName
    from ..models.local_user import LocalUser


T = TypeVar("T", bound="Targets")


@_attrs_define
class Targets:
    """
    Attributes:
        current (int):
        role (str):
        protected (int | None):
        published (bool):
        users (list[LocalUser]):
        groups (list[LocalName]):
        eligible (list[int]):
    """

    current: int
    role: str
    protected: int | None
    published: bool
    users: list[LocalUser]
    groups: list[LocalName]
    eligible: list[int]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        current = self.current

        role = self.role

        protected: int | None
        protected = self.protected

        published = self.published

        users = []
        for users_item_data in self.users:
            users_item = users_item_data.to_dict()
            users.append(users_item)

        groups = []
        for groups_item_data in self.groups:
            groups_item = groups_item_data.to_dict()
            groups.append(groups_item)

        eligible = self.eligible

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "current": current,
                "role": role,
                "protected": protected,
                "published": published,
                "users": users,
                "groups": groups,
                "eligible": eligible,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.local_name import LocalName
        from ..models.local_user import LocalUser

        d = dict(src_dict)
        current = d.pop("current")

        role = d.pop("role")

        def _parse_protected(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        protected = _parse_protected(d.pop("protected"))

        published = d.pop("published")

        users = []
        _users = d.pop("users")
        for users_item_data in _users:
            users_item = LocalUser.from_dict(users_item_data)

            users.append(users_item)

        groups = []
        _groups = d.pop("groups")
        for groups_item_data in _groups:
            groups_item = LocalName.from_dict(groups_item_data)

            groups.append(groups_item)

        eligible = cast(list[int], d.pop("eligible"))

        targets = cls(
            current=current,
            role=role,
            protected=protected,
            published=published,
            users=users,
            groups=groups,
            eligible=eligible,
        )

        targets.additional_properties = d
        return targets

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
