from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.summary_role_type_0 import SummaryRoleType0

T = TypeVar("T", bound="Summary")


@_attrs_define
class Summary:
    """
    Attributes:
        id (int):
        name (str):
        description (str):
        purpose (str):
        privacy (str):
        role (None | SummaryRoleType0):
        invited (bool):
        requested (bool):
    """

    id: int
    name: str
    description: str
    purpose: str
    privacy: str
    role: None | SummaryRoleType0
    invited: bool
    requested: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        name = self.name

        description = self.description

        purpose = self.purpose

        privacy = self.privacy

        role: None | str
        if isinstance(self.role, SummaryRoleType0):
            role = self.role.value
        else:
            role = self.role

        invited = self.invited

        requested = self.requested

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "name": name,
                "description": description,
                "purpose": purpose,
                "privacy": privacy,
                "role": role,
                "invited": invited,
                "requested": requested,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = d.pop("id")

        name = d.pop("name")

        description = d.pop("description")

        purpose = d.pop("purpose")

        privacy = d.pop("privacy")

        def _parse_role(data: object) -> None | SummaryRoleType0:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                role_type_0 = SummaryRoleType0(data)

                return role_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SummaryRoleType0, data)

        role = _parse_role(d.pop("role"))

        invited = d.pop("invited")

        requested = d.pop("requested")

        summary = cls(
            id=id,
            name=name,
            description=description,
            purpose=purpose,
            privacy=privacy,
            role=role,
            invited=invited,
            requested=requested,
        )

        summary.additional_properties = d
        return summary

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
