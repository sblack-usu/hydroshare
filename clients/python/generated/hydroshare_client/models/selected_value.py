from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.reference import Reference


T = TypeVar("T", bound="SelectedValue")


@_attrs_define
class SelectedValue:
    """
    Attributes:
        hsfield (str):
        hssource (list[str]):
        hsselection (str):
        provwas_derived_from (list[Reference]):
    """

    hsfield: str
    hssource: list[str]
    hsselection: str
    provwas_derived_from: list[Reference]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        hsfield = self.hsfield

        hssource = self.hssource

        hsselection = self.hsselection

        provwas_derived_from = []
        for provwas_derived_from_item_data in self.provwas_derived_from:
            provwas_derived_from_item = provwas_derived_from_item_data.to_dict()
            provwas_derived_from.append(provwas_derived_from_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "hs:field": hsfield,
                "hs:source": hssource,
                "hs:selection": hsselection,
                "prov:wasDerivedFrom": provwas_derived_from,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.reference import Reference

        d = dict(src_dict)
        hsfield = d.pop("hs:field")

        hssource = cast(list[str], d.pop("hs:source"))

        hsselection = d.pop("hs:selection")

        provwas_derived_from = []
        _provwas_derived_from = d.pop("prov:wasDerivedFrom")
        for provwas_derived_from_item_data in _provwas_derived_from:
            provwas_derived_from_item = Reference.from_dict(provwas_derived_from_item_data)

            provwas_derived_from.append(provwas_derived_from_item)

        selected_value = cls(
            hsfield=hsfield,
            hssource=hssource,
            hsselection=hsselection,
            provwas_derived_from=provwas_derived_from,
        )

        selected_value.additional_properties = d
        return selected_value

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
