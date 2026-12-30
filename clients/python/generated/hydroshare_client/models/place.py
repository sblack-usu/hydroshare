from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.place_type import PlaceType
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.geo_coordinates import GeoCoordinates
    from ..models.geo_shape import GeoShape
    from ..models.property_value import PropertyValue
    from ..models.spatial_reference import SpatialReference


T = TypeVar("T", bound="Place")


@_attrs_define
class Place:
    """
    Attributes:
        type_ (PlaceType | Unset): Represents the focus area of the record's content. Default: PlaceType.PLACE.
        additional_property (list[PropertyValue] | Unset): Additional properties of the place.
        geo (GeoCoordinates | GeoShape | Unset): Specifies the geographic coordinates of the place in the form of a
            point location, line, or area coverage extent.
        name (str | Unset): Name of the place.
        srs (SpatialReference | Unset):
    """

    type_: PlaceType | Unset = PlaceType.PLACE
    additional_property: list[PropertyValue] | Unset = UNSET
    geo: GeoCoordinates | GeoShape | Unset = UNSET
    name: str | Unset = UNSET
    srs: SpatialReference | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.geo_coordinates import GeoCoordinates

        type_: str | Unset = UNSET
        if not isinstance(self.type_, Unset):
            type_ = self.type_.value

        additional_property: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.additional_property, Unset):
            additional_property = []
            for additional_property_item_data in self.additional_property:
                additional_property_item = additional_property_item_data.to_dict()
                additional_property.append(additional_property_item)

        geo: dict[str, Any] | Unset
        if isinstance(self.geo, Unset):
            geo = UNSET
        elif isinstance(self.geo, GeoCoordinates):
            geo = self.geo.to_dict()
        else:
            geo = self.geo.to_dict()

        name = self.name

        srs: dict[str, Any] | Unset = UNSET
        if not isinstance(self.srs, Unset):
            srs = self.srs.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if type_ is not UNSET:
            field_dict["@type"] = type_
        if additional_property is not UNSET:
            field_dict["additionalProperty"] = additional_property
        if geo is not UNSET:
            field_dict["geo"] = geo
        if name is not UNSET:
            field_dict["name"] = name
        if srs is not UNSET:
            field_dict["srs"] = srs

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.geo_coordinates import GeoCoordinates
        from ..models.geo_shape import GeoShape
        from ..models.property_value import PropertyValue
        from ..models.spatial_reference import SpatialReference

        d = dict(src_dict)
        _type_ = d.pop("@type", UNSET)
        type_: PlaceType | Unset
        if isinstance(_type_, Unset):
            type_ = UNSET
        else:
            type_ = PlaceType(_type_)

        _additional_property = d.pop("additionalProperty", UNSET)
        additional_property: list[PropertyValue] | Unset = UNSET
        if _additional_property is not UNSET:
            additional_property = []
            for additional_property_item_data in _additional_property:
                additional_property_item = PropertyValue.from_dict(additional_property_item_data)

                additional_property.append(additional_property_item)

        def _parse_geo(data: object) -> GeoCoordinates | GeoShape | Unset:
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                geo_type_0 = GeoCoordinates.from_dict(data)

                return geo_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            if not isinstance(data, dict):
                raise TypeError()
            geo_type_1 = GeoShape.from_dict(data)

            return geo_type_1

        geo = _parse_geo(d.pop("geo", UNSET))

        name = d.pop("name", UNSET)

        _srs = d.pop("srs", UNSET)
        srs: SpatialReference | Unset
        if isinstance(_srs, Unset):
            srs = UNSET
        else:
            srs = SpatialReference.from_dict(_srs)

        place = cls(
            type_=type_,
            additional_property=additional_property,
            geo=geo,
            name=name,
            srs=srs,
        )

        place.additional_properties = d
        return place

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
