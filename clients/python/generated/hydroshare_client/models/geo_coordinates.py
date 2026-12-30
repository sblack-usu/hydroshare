from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.geo_coordinates_type import GeoCoordinatesType
from ..types import UNSET, Unset

T = TypeVar("T", bound="GeoCoordinates")


@_attrs_define
class GeoCoordinates:
    """
    Attributes:
        latitude (float): Represents the angular distance of a location north or south of the equator, measured in
            degrees and ranges from -90 to +90 degrees.
        longitude (float): Represents the angular distance of a location east or west of the Prime Meridian, measured in
            degrees and ranges from -180 to +180 degrees.
        type_ (GeoCoordinatesType | Unset): Geographic coordinates that represent a specific location on the Earth's
            surface. GeoCoordinates typically consists of two components: latitude and longitude. Default:
            GeoCoordinatesType.GEOCOORDINATES.
    """

    latitude: float
    longitude: float
    type_: GeoCoordinatesType | Unset = GeoCoordinatesType.GEOCOORDINATES
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        latitude = self.latitude

        longitude = self.longitude

        type_: str | Unset = UNSET
        if not isinstance(self.type_, Unset):
            type_ = self.type_.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "latitude": latitude,
                "longitude": longitude,
            }
        )
        if type_ is not UNSET:
            field_dict["@type"] = type_

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        latitude = d.pop("latitude")

        longitude = d.pop("longitude")

        _type_ = d.pop("@type", UNSET)
        type_: GeoCoordinatesType | Unset
        if isinstance(_type_, Unset):
            type_ = UNSET
        else:
            type_ = GeoCoordinatesType(_type_)

        geo_coordinates = cls(
            latitude=latitude,
            longitude=longitude,
            type_=type_,
        )

        geo_coordinates.additional_properties = d
        return geo_coordinates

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
