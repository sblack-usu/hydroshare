from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

from ..models.raster_edits_clear_item import RasterEditsClearItem
from ..types import UNSET, Unset

T = TypeVar("T", bound="RasterEdits")


@_attrs_define
class RasterEdits:
    """
    Attributes:
        name (str | Unset):
        description (str | Unset):
        band_name (str | Unset):
        unit (str | Unset):
        keywords (list[str] | Unset):
        suppress (list[str] | Unset):
        clear (list[RasterEditsClearItem] | Unset):
    """

    name: str | Unset = UNSET
    description: str | Unset = UNSET
    band_name: str | Unset = UNSET
    unit: str | Unset = UNSET
    keywords: list[str] | Unset = UNSET
    suppress: list[str] | Unset = UNSET
    clear: list[RasterEditsClearItem] | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        description = self.description

        band_name = self.band_name

        unit = self.unit

        keywords: list[str] | Unset = UNSET
        if not isinstance(self.keywords, Unset):
            keywords = self.keywords

        suppress: list[str] | Unset = UNSET
        if not isinstance(self.suppress, Unset):
            suppress = self.suppress

        clear: list[str] | Unset = UNSET
        if not isinstance(self.clear, Unset):
            clear = []
            for clear_item_data in self.clear:
                clear_item = clear_item_data.value
                clear.append(clear_item)

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if name is not UNSET:
            field_dict["name"] = name
        if description is not UNSET:
            field_dict["description"] = description
        if band_name is not UNSET:
            field_dict["bandName"] = band_name
        if unit is not UNSET:
            field_dict["unit"] = unit
        if keywords is not UNSET:
            field_dict["keywords"] = keywords
        if suppress is not UNSET:
            field_dict["suppress"] = suppress
        if clear is not UNSET:
            field_dict["clear"] = clear

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name", UNSET)

        description = d.pop("description", UNSET)

        band_name = d.pop("bandName", UNSET)

        unit = d.pop("unit", UNSET)

        keywords = cast(list[str], d.pop("keywords", UNSET))

        suppress = cast(list[str], d.pop("suppress", UNSET))

        _clear = d.pop("clear", UNSET)
        clear: list[RasterEditsClearItem] | Unset = UNSET
        if _clear is not UNSET:
            clear = []
            for clear_item_data in _clear:
                clear_item = RasterEditsClearItem(clear_item_data)

                clear.append(clear_item)

        raster_edits = cls(
            name=name,
            description=description,
            band_name=band_name,
            unit=unit,
            keywords=keywords,
            suppress=suppress,
            clear=clear,
        )

        return raster_edits
