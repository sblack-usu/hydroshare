from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.settings_privacy import SettingsPrivacy
from ..types import UNSET, Unset

T = TypeVar("T", bound="Settings")


@_attrs_define
class Settings:
    """
    Attributes:
        description (str):
        purpose (str | Unset):  Default: ''.
        privacy (SettingsPrivacy | Unset):  Default: SettingsPrivacy.PRIVATE.
        auto_approve (bool | Unset):  Default: False.
        requires_explanation (bool | Unset):  Default: False.
        shareable (bool | Unset):  Default: True.
    """

    description: str
    purpose: str | Unset = ""
    privacy: SettingsPrivacy | Unset = SettingsPrivacy.PRIVATE
    auto_approve: bool | Unset = False
    requires_explanation: bool | Unset = False
    shareable: bool | Unset = True

    def to_dict(self) -> dict[str, Any]:
        description = self.description

        purpose = self.purpose

        privacy: str | Unset = UNSET
        if not isinstance(self.privacy, Unset):
            privacy = self.privacy.value

        auto_approve = self.auto_approve

        requires_explanation = self.requires_explanation

        shareable = self.shareable

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "description": description,
            }
        )
        if purpose is not UNSET:
            field_dict["purpose"] = purpose
        if privacy is not UNSET:
            field_dict["privacy"] = privacy
        if auto_approve is not UNSET:
            field_dict["auto_approve"] = auto_approve
        if requires_explanation is not UNSET:
            field_dict["requires_explanation"] = requires_explanation
        if shareable is not UNSET:
            field_dict["shareable"] = shareable

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        description = d.pop("description")

        purpose = d.pop("purpose", UNSET)

        _privacy = d.pop("privacy", UNSET)
        privacy: SettingsPrivacy | Unset
        if isinstance(_privacy, Unset):
            privacy = UNSET
        else:
            privacy = SettingsPrivacy(_privacy)

        auto_approve = d.pop("auto_approve", UNSET)

        requires_explanation = d.pop("requires_explanation", UNSET)

        shareable = d.pop("shareable", UNSET)

        settings = cls(
            description=description,
            purpose=purpose,
            privacy=privacy,
            auto_approve=auto_approve,
            requires_explanation=requires_explanation,
            shareable=shareable,
        )

        return settings
