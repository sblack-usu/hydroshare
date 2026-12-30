from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.transferred_metadata import TransferredMetadata

T = TypeVar("T", bound="Transferred")


@_attrs_define
class Transferred:
    """
    Attributes:
        destination (str):
        etag (str):
        metadata (TransferredMetadata):
    """

    destination: str
    etag: str
    metadata: TransferredMetadata
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        destination = self.destination

        etag = self.etag

        metadata = self.metadata.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "destination": destination,
                "etag": etag,
                "metadata": metadata,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        destination = d.pop("destination")

        etag = d.pop("etag")

        metadata = TransferredMetadata(d.pop("metadata"))

        transferred = cls(
            destination=destination,
            etag=etag,
            metadata=metadata,
        )

        transferred.additional_properties = d
        return transferred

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
