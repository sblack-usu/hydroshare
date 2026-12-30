from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.has_part_type import HasPartType
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.data_download import DataDownload
    from ..models.media_object import MediaObject
    from ..models.video_object import VideoObject


T = TypeVar("T", bound="HasPart")


@_attrs_define
class HasPart:
    """
    Attributes:
        type_ (HasPartType | Unset): Submission type can include various forms of content, such as datasets, software
            source code, digital documents, etc. Default: HasPartType.CREATIVEWORK.
        description (str | Unset): Information about a related resource that is part of this resource.
        associated_media (DataDownload | list[DataDownload | MediaObject | VideoObject] | MediaObject | Unset |
            VideoObject): A media object that encodes this CreativeWork. This property is a synonym for encoding.
        name (str | Unset): Submission's name or title
        url (str | Unset): The URL address to the data resource.
    """

    type_: HasPartType | Unset = HasPartType.CREATIVEWORK
    description: str | Unset = UNSET
    associated_media: (
        DataDownload | list[DataDownload | MediaObject | VideoObject] | MediaObject | Unset | VideoObject
    ) = UNSET
    name: str | Unset = UNSET
    url: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.data_download import DataDownload
        from ..models.media_object import MediaObject
        from ..models.video_object import VideoObject

        type_: str | Unset = UNSET
        if not isinstance(self.type_, Unset):
            type_ = self.type_.value

        description = self.description

        associated_media: dict[str, Any] | list[dict[str, Any]] | Unset
        if isinstance(self.associated_media, Unset):
            associated_media = UNSET
        elif isinstance(self.associated_media, MediaObject):
            associated_media = self.associated_media.to_dict()
        elif isinstance(self.associated_media, DataDownload):
            associated_media = self.associated_media.to_dict()
        elif isinstance(self.associated_media, VideoObject):
            associated_media = self.associated_media.to_dict()
        else:
            associated_media = []
            for associated_media_type_3_item_data in self.associated_media:
                associated_media_type_3_item: dict[str, Any]
                if isinstance(associated_media_type_3_item_data, MediaObject):
                    associated_media_type_3_item = associated_media_type_3_item_data.to_dict()
                elif isinstance(associated_media_type_3_item_data, DataDownload):
                    associated_media_type_3_item = associated_media_type_3_item_data.to_dict()
                else:
                    associated_media_type_3_item = associated_media_type_3_item_data.to_dict()

                associated_media.append(associated_media_type_3_item)

        name = self.name

        url = self.url

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if type_ is not UNSET:
            field_dict["@type"] = type_
        if description is not UNSET:
            field_dict["description"] = description
        if associated_media is not UNSET:
            field_dict["associatedMedia"] = associated_media
        if name is not UNSET:
            field_dict["name"] = name
        if url is not UNSET:
            field_dict["url"] = url

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.data_download import DataDownload
        from ..models.media_object import MediaObject
        from ..models.video_object import VideoObject

        d = dict(src_dict)
        _type_ = d.pop("@type", UNSET)
        type_: HasPartType | Unset
        if isinstance(_type_, Unset):
            type_ = UNSET
        else:
            type_ = HasPartType(_type_)

        description = d.pop("description", UNSET)

        def _parse_associated_media(
            data: object,
        ) -> DataDownload | list[DataDownload | MediaObject | VideoObject] | MediaObject | Unset | VideoObject:
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                associated_media_type_0 = MediaObject.from_dict(data)

                return associated_media_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                associated_media_type_1 = DataDownload.from_dict(data)

                return associated_media_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                associated_media_type_2 = VideoObject.from_dict(data)

                return associated_media_type_2
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            if not isinstance(data, list):
                raise TypeError()
            associated_media_type_3 = []
            _associated_media_type_3 = data
            for associated_media_type_3_item_data in _associated_media_type_3:

                def _parse_associated_media_type_3_item(data: object) -> DataDownload | MediaObject | VideoObject:
                    try:
                        if not isinstance(data, dict):
                            raise TypeError()
                        associated_media_type_3_item_type_0 = MediaObject.from_dict(data)

                        return associated_media_type_3_item_type_0
                    except (TypeError, ValueError, AttributeError, KeyError):
                        pass
                    try:
                        if not isinstance(data, dict):
                            raise TypeError()
                        associated_media_type_3_item_type_1 = DataDownload.from_dict(data)

                        return associated_media_type_3_item_type_1
                    except (TypeError, ValueError, AttributeError, KeyError):
                        pass
                    if not isinstance(data, dict):
                        raise TypeError()
                    associated_media_type_3_item_type_2 = VideoObject.from_dict(data)

                    return associated_media_type_3_item_type_2

                associated_media_type_3_item = _parse_associated_media_type_3_item(associated_media_type_3_item_data)

                associated_media_type_3.append(associated_media_type_3_item)

            return associated_media_type_3

        associated_media = _parse_associated_media(d.pop("associatedMedia", UNSET))

        name = d.pop("name", UNSET)

        url = d.pop("url", UNSET)

        has_part = cls(
            type_=type_,
            description=description,
            associated_media=associated_media,
            name=name,
            url=url,
        )

        has_part.additional_properties = d
        return has_part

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
