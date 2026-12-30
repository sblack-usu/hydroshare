from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.detail_role_type_0 import DetailRoleType0

if TYPE_CHECKING:
    from ..models.person import Person
    from ..models.request_info import RequestInfo


T = TypeVar("T", bound="Detail")


@_attrs_define
class Detail:
    """
    Attributes:
        id (int):
        name (str):
        description (str):
        purpose (str):
        privacy (str):
        role (DetailRoleType0 | None):
        invited (bool):
        requested (bool):
        members (list[Person] | None):
        pending (list[RequestInfo]):
        auto_approve (bool):
        requires_explanation (bool):
        shareable (bool):
    """

    id: int
    name: str
    description: str
    purpose: str
    privacy: str
    role: DetailRoleType0 | None
    invited: bool
    requested: bool
    members: list[Person] | None
    pending: list[RequestInfo]
    auto_approve: bool
    requires_explanation: bool
    shareable: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        name = self.name

        description = self.description

        purpose = self.purpose

        privacy = self.privacy

        role: None | str
        if isinstance(self.role, DetailRoleType0):
            role = self.role.value
        else:
            role = self.role

        invited = self.invited

        requested = self.requested

        members: list[dict[str, Any]] | None
        if isinstance(self.members, list):
            members = []
            for members_type_0_item_data in self.members:
                members_type_0_item = members_type_0_item_data.to_dict()
                members.append(members_type_0_item)

        else:
            members = self.members

        pending = []
        for pending_item_data in self.pending:
            pending_item = pending_item_data.to_dict()
            pending.append(pending_item)

        auto_approve = self.auto_approve

        requires_explanation = self.requires_explanation

        shareable = self.shareable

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
                "members": members,
                "pending": pending,
                "auto_approve": auto_approve,
                "requires_explanation": requires_explanation,
                "shareable": shareable,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.person import Person
        from ..models.request_info import RequestInfo

        d = dict(src_dict)
        id = d.pop("id")

        name = d.pop("name")

        description = d.pop("description")

        purpose = d.pop("purpose")

        privacy = d.pop("privacy")

        def _parse_role(data: object) -> DetailRoleType0 | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                role_type_0 = DetailRoleType0(data)

                return role_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(DetailRoleType0 | None, data)

        role = _parse_role(d.pop("role"))

        invited = d.pop("invited")

        requested = d.pop("requested")

        def _parse_members(data: object) -> list[Person] | None:
            if data is None:
                return data
            try:
                if not isinstance(data, list):
                    raise TypeError()
                members_type_0 = []
                _members_type_0 = data
                for members_type_0_item_data in _members_type_0:
                    members_type_0_item = Person.from_dict(members_type_0_item_data)

                    members_type_0.append(members_type_0_item)

                return members_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(list[Person] | None, data)

        members = _parse_members(d.pop("members"))

        pending = []
        _pending = d.pop("pending")
        for pending_item_data in _pending:
            pending_item = RequestInfo.from_dict(pending_item_data)

            pending.append(pending_item)

        auto_approve = d.pop("auto_approve")

        requires_explanation = d.pop("requires_explanation")

        shareable = d.pop("shareable")

        detail = cls(
            id=id,
            name=name,
            description=description,
            purpose=purpose,
            privacy=privacy,
            role=role,
            invited=invited,
            requested=requested,
            members=members,
            pending=pending,
            auto_approve=auto_approve,
            requires_explanation=requires_explanation,
            shareable=shareable,
        )

        detail.additional_properties = d
        return detail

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
