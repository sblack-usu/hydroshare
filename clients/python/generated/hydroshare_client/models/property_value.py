from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.property_value_type import PropertyValueType
from ..types import UNSET, Unset

T = TypeVar("T", bound="PropertyValue")


@_attrs_define
class PropertyValue:
    """
    Attributes:
        name (str): The name of the property.
        value (bool | float | str): The value of the property.
        type_ (PropertyValueType | Unset): A property-value pair. Default: PropertyValueType.PROPERTYVALUE.
        description (str | Unset): A description of the property.
        max_value (float | Unset): The maximum allowed value for the property.
        measurement_technique (str | Unset): A technique or technology used in a measurement.
        min_value (float | Unset): The minimum allowed value for the property.
        property_id (str | Unset): The ID of the property.
        unit_code (str | Unset): The unit of measurement for the value.
    """

    name: str
    value: bool | float | str
    type_: PropertyValueType | Unset = PropertyValueType.PROPERTYVALUE
    description: str | Unset = UNSET
    max_value: float | Unset = UNSET
    measurement_technique: str | Unset = UNSET
    min_value: float | Unset = UNSET
    property_id: str | Unset = UNSET
    unit_code: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        value: bool | float | str
        value = self.value

        type_: str | Unset = UNSET
        if not isinstance(self.type_, Unset):
            type_ = self.type_.value

        description = self.description

        max_value = self.max_value

        measurement_technique = self.measurement_technique

        min_value = self.min_value

        property_id = self.property_id

        unit_code = self.unit_code

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "name": name,
                "value": value,
            }
        )
        if type_ is not UNSET:
            field_dict["@type"] = type_
        if description is not UNSET:
            field_dict["description"] = description
        if max_value is not UNSET:
            field_dict["maxValue"] = max_value
        if measurement_technique is not UNSET:
            field_dict["measurementTechnique"] = measurement_technique
        if min_value is not UNSET:
            field_dict["minValue"] = min_value
        if property_id is not UNSET:
            field_dict["propertyID"] = property_id
        if unit_code is not UNSET:
            field_dict["unitCode"] = unit_code

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name")

        def _parse_value(data: object) -> bool | float | str:
            return cast(bool | float | str, data)

        value = _parse_value(d.pop("value"))

        _type_ = d.pop("@type", UNSET)
        type_: PropertyValueType | Unset
        if isinstance(_type_, Unset):
            type_ = UNSET
        else:
            type_ = PropertyValueType(_type_)

        description = d.pop("description", UNSET)

        max_value = d.pop("maxValue", UNSET)

        measurement_technique = d.pop("measurementTechnique", UNSET)

        min_value = d.pop("minValue", UNSET)

        property_id = d.pop("propertyID", UNSET)

        unit_code = d.pop("unitCode", UNSET)

        property_value = cls(
            name=name,
            value=value,
            type_=type_,
            description=description,
            max_value=max_value,
            measurement_technique=measurement_technique,
            min_value=min_value,
            property_id=property_id,
            unit_code=unit_code,
        )

        property_value.additional_properties = d
        return property_value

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
