from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.media_object_type import MediaObjectType
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.media_object_part_of import MediaObjectPartOf


T = TypeVar("T", bound="MediaObject")


@_attrs_define
class MediaObject:
    """
    Attributes:
        content_size (str): Represents the file size, expressed in bytes, kilobytes, megabytes, or another unit of
            measurement.
        content_url (str): The direct URL link to access or download the actual content of the media object.
        name (str): The name of the media object (file).
        type_ (MediaObjectType | Unset): An item that encodes the record. Default: MediaObjectType.MEDIAOBJECT.
        encoding_format (str | Unset): Represents the specific file format in which the media is encoded.
        is_part_of (list[MediaObjectPartOf] | Unset): Link to or citation for a related metadata document that this
            media object is a part of
        sha256 (str | Unset): The SHA-256 hash of the media object.
    """

    content_size: str
    content_url: str
    name: str
    type_: MediaObjectType | Unset = MediaObjectType.MEDIAOBJECT
    encoding_format: str | Unset = UNSET
    is_part_of: list[MediaObjectPartOf] | Unset = UNSET
    sha256: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        content_size = self.content_size

        content_url = self.content_url

        name = self.name

        type_: str | Unset = UNSET
        if not isinstance(self.type_, Unset):
            type_ = self.type_.value

        encoding_format = self.encoding_format

        is_part_of: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.is_part_of, Unset):
            is_part_of = []
            for is_part_of_item_data in self.is_part_of:
                is_part_of_item = is_part_of_item_data.to_dict()
                is_part_of.append(is_part_of_item)

        sha256 = self.sha256

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "contentSize": content_size,
                "contentUrl": content_url,
                "name": name,
            }
        )
        if type_ is not UNSET:
            field_dict["@type"] = type_
        if encoding_format is not UNSET:
            field_dict["encodingFormat"] = encoding_format
        if is_part_of is not UNSET:
            field_dict["isPartOf"] = is_part_of
        if sha256 is not UNSET:
            field_dict["sha256"] = sha256

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.media_object_part_of import MediaObjectPartOf

        d = dict(src_dict)
        content_size = d.pop("contentSize")

        content_url = d.pop("contentUrl")

        name = d.pop("name")

        _type_ = d.pop("@type", UNSET)
        type_: MediaObjectType | Unset
        if isinstance(_type_, Unset):
            type_ = UNSET
        else:
            type_ = MediaObjectType(_type_)

        encoding_format = d.pop("encodingFormat", UNSET)

        _is_part_of = d.pop("isPartOf", UNSET)
        is_part_of: list[MediaObjectPartOf] | Unset = UNSET
        if _is_part_of is not UNSET:
            is_part_of = []
            for is_part_of_item_data in _is_part_of:
                is_part_of_item = MediaObjectPartOf.from_dict(is_part_of_item_data)

                is_part_of.append(is_part_of_item)

        sha256 = d.pop("sha256", UNSET)

        media_object = cls(
            content_size=content_size,
            content_url=content_url,
            name=name,
            type_=type_,
            encoding_format=encoding_format,
            is_part_of=is_part_of,
            sha256=sha256,
        )

        media_object.additional_properties = d
        return media_object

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
