from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.count import Count


T = TypeVar("T", bound="Facets")


@_attrs_define
class Facets:
    """
    Attributes:
        total (list[Count]):
        creative_work_status (list[Count]):
        content_types (list[Count]):
        keywords (list[Count]):
        people (list[Count]):
        funders (list[Count]):
    """

    total: list[Count]
    creative_work_status: list[Count]
    content_types: list[Count]
    keywords: list[Count]
    people: list[Count]
    funders: list[Count]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        total = []
        for total_item_data in self.total:
            total_item = total_item_data.to_dict()
            total.append(total_item)

        creative_work_status = []
        for creative_work_status_item_data in self.creative_work_status:
            creative_work_status_item = creative_work_status_item_data.to_dict()
            creative_work_status.append(creative_work_status_item)

        content_types = []
        for content_types_item_data in self.content_types:
            content_types_item = content_types_item_data.to_dict()
            content_types.append(content_types_item)

        keywords = []
        for keywords_item_data in self.keywords:
            keywords_item = keywords_item_data.to_dict()
            keywords.append(keywords_item)

        people = []
        for people_item_data in self.people:
            people_item = people_item_data.to_dict()
            people.append(people_item)

        funders = []
        for funders_item_data in self.funders:
            funders_item = funders_item_data.to_dict()
            funders.append(funders_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "total": total,
                "creativeWorkStatus": creative_work_status,
                "content_types": content_types,
                "keywords": keywords,
                "people": people,
                "funders": funders,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.count import Count

        d = dict(src_dict)
        total = []
        _total = d.pop("total")
        for total_item_data in _total:
            total_item = Count.from_dict(total_item_data)

            total.append(total_item)

        creative_work_status = []
        _creative_work_status = d.pop("creativeWorkStatus")
        for creative_work_status_item_data in _creative_work_status:
            creative_work_status_item = Count.from_dict(creative_work_status_item_data)

            creative_work_status.append(creative_work_status_item)

        content_types = []
        _content_types = d.pop("content_types")
        for content_types_item_data in _content_types:
            content_types_item = Count.from_dict(content_types_item_data)

            content_types.append(content_types_item)

        keywords = []
        _keywords = d.pop("keywords")
        for keywords_item_data in _keywords:
            keywords_item = Count.from_dict(keywords_item_data)

            keywords.append(keywords_item)

        people = []
        _people = d.pop("people")
        for people_item_data in _people:
            people_item = Count.from_dict(people_item_data)

            people.append(people_item)

        funders = []
        _funders = d.pop("funders")
        for funders_item_data in _funders:
            funders_item = Count.from_dict(funders_item_data)

            funders.append(funders_item)

        facets = cls(
            total=total,
            creative_work_status=creative_work_status,
            content_types=content_types,
            keywords=keywords,
            people=people,
            funders=funders,
        )

        facets.additional_properties = d
        return facets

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
