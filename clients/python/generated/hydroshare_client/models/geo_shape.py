from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.geo_shape_type import GeoShapeType
from ..types import UNSET, Unset

T = TypeVar("T", bound="GeoShape")


@_attrs_define
class GeoShape:
    """
    Attributes:
        box (str): A box is a rectangular region defined by a pair of coordinates representing the southwest and
            northeast corners of the box.
        type_ (GeoShapeType | Unset): A structured representation that describes the coordinates of a geographic
            feature. Default: GeoShapeType.GEOSHAPE.
        validate_bbox (bool | Unset): Flag to turn on/off bounding box validation Default: True.
    """

    box: str
    type_: GeoShapeType | Unset = GeoShapeType.GEOSHAPE
    validate_bbox: bool | Unset = True
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        box = self.box

        type_: str | Unset = UNSET
        if not isinstance(self.type_, Unset):
            type_ = self.type_.value

        validate_bbox = self.validate_bbox

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "box": box,
            }
        )
        if type_ is not UNSET:
            field_dict["@type"] = type_
        if validate_bbox is not UNSET:
            field_dict["validate_bbox"] = validate_bbox

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        box = d.pop("box")

        _type_ = d.pop("@type", UNSET)
        type_: GeoShapeType | Unset
        if isinstance(_type_, Unset):
            type_ = UNSET
        else:
            type_ = GeoShapeType(_type_)

        validate_bbox = d.pop("validate_bbox", UNSET)

        geo_shape = cls(
            box=box,
            type_=type_,
            validate_bbox=validate_bbox,
        )

        geo_shape.additional_properties = d
        return geo_shape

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
