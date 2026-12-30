from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.spatial_reference_type import SpatialReferenceType
from ..types import UNSET, Unset

T = TypeVar("T", bound="SpatialReference")


@_attrs_define
class SpatialReference:
    """
    Attributes:
        name (str): Name of the spatial reference system.
        srs_type (str): Type of the spatial reference system, either Geographic or Projected.
        type_ (SpatialReferenceType | Unset): The spatial reference system associated with the Place's geographic
            representation. Default: SpatialReferenceType.SPATIALREFERENCE.
        code (str | Unset): Code of the spatial reference system.
        wkt_string (str | Unset): The string representation of the spatial reference system in Well-Known-Text format.
    """

    name: str
    srs_type: str
    type_: SpatialReferenceType | Unset = SpatialReferenceType.SPATIALREFERENCE
    code: str | Unset = UNSET
    wkt_string: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        srs_type = self.srs_type

        type_: str | Unset = UNSET
        if not isinstance(self.type_, Unset):
            type_ = self.type_.value

        code = self.code

        wkt_string = self.wkt_string

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "name": name,
                "srsType": srs_type,
            }
        )
        if type_ is not UNSET:
            field_dict["@type"] = type_
        if code is not UNSET:
            field_dict["code"] = code
        if wkt_string is not UNSET:
            field_dict["wktString"] = wkt_string

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name")

        srs_type = d.pop("srsType")

        _type_ = d.pop("@type", UNSET)
        type_: SpatialReferenceType | Unset
        if isinstance(_type_, Unset):
            type_ = UNSET
        else:
            type_ = SpatialReferenceType(_type_)

        code = d.pop("code", UNSET)

        wkt_string = d.pop("wktString", UNSET)

        spatial_reference = cls(
            name=name,
            srs_type=srs_type,
            type_=type_,
            code=code,
            wkt_string=wkt_string,
        )

        spatial_reference.additional_properties = d
        return spatial_reference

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
