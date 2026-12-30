from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.transfer_action import TransferAction

T = TypeVar("T", bound="Transfer")


@_attrs_define
class Transfer:
    """
    Attributes:
        action (TransferAction):
        destination (str): New relative file path. Rename is a move within a folder.
    """

    action: TransferAction
    destination: str

    def to_dict(self) -> dict[str, Any]:
        action = self.action.value

        destination = self.destination

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "action": action,
                "destination": destination,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        action = TransferAction(d.pop("action"))

        destination = d.pop("destination")

        transfer = cls(
            action=action,
            destination=destination,
        )

        return transfer
