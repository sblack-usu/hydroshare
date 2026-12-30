from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.search_document_creativeworkstatus import SearchDocumentCreativeworkstatus


T = TypeVar("T", bound="SearchDocument")


@_attrs_define
class SearchDocument:
    """
    Attributes:
        name (str):
        identifier (list[str]):
        creative_work_status (SearchDocumentCreativeworkstatus):
    """

    name: str
    identifier: list[str]
    creative_work_status: SearchDocumentCreativeworkstatus
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        identifier = self.identifier

        creative_work_status = self.creative_work_status.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "name": name,
                "identifier": identifier,
                "creativeWorkStatus": creative_work_status,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.search_document_creativeworkstatus import SearchDocumentCreativeworkstatus

        d = dict(src_dict)
        name = d.pop("name")

        identifier = cast(list[str], d.pop("identifier"))

        creative_work_status = SearchDocumentCreativeworkstatus.from_dict(d.pop("creativeWorkStatus"))

        search_document = cls(
            name=name,
            identifier=identifier,
            creative_work_status=creative_work_status,
        )

        search_document.additional_properties = d
        return search_document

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
