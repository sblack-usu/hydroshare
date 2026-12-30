from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="Join")


@_attrs_define
class Join:
    """
    Attributes:
        invite (int | None | Unset): Owner only. Omit to request your own membership.
        explanation (str | Unset):  Default: ''.
    """

    invite: int | None | Unset = UNSET
    explanation: str | Unset = ""

    def to_dict(self) -> dict[str, Any]:
        invite: int | None | Unset
        if isinstance(self.invite, Unset):
            invite = UNSET
        else:
            invite = self.invite

        explanation = self.explanation

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if invite is not UNSET:
            field_dict["invite"] = invite
        if explanation is not UNSET:
            field_dict["explanation"] = explanation

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)

        def _parse_invite(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        invite = _parse_invite(d.pop("invite", UNSET))

        explanation = d.pop("explanation", UNSET)

        join = cls(
            invite=invite,
            explanation=explanation,
        )

        return join
