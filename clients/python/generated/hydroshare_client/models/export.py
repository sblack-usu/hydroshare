from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, Literal, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.export_creativeworkstatus import ExportCreativeworkstatus
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.export_has_part_item import ExportHasPartItem
    from ..models.export_subject_of_item_type_1 import ExportSubjectOfItemType1
    from ..models.inventory_link import InventoryLink
    from ..models.reference import Reference


T = TypeVar("T", bound="Export")


@_attrs_define
class Export:
    """
    Attributes:
        context (list[Any] | str):
        type_ (Literal['Dataset']):
        identifier (str):
        name (str):
        subject_of (list[ExportSubjectOfItemType1 | InventoryLink]):
        hsfile_count (int):
        creative_work_status (ExportCreativeworkstatus):
        has_part (list[ExportHasPartItem]):
        hsgeneration (None | str | Unset):
        hsmanifest (None | Reference | Unset):
    """

    context: list[Any] | str
    type_: Literal["Dataset"]
    identifier: str
    name: str
    subject_of: list[ExportSubjectOfItemType1 | InventoryLink]
    hsfile_count: int
    creative_work_status: ExportCreativeworkstatus
    has_part: list[ExportHasPartItem]
    hsgeneration: None | str | Unset = UNSET
    hsmanifest: None | Reference | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.inventory_link import InventoryLink
        from ..models.reference import Reference

        context: list[Any] | str
        if isinstance(self.context, list):
            context = self.context

        else:
            context = self.context

        type_ = self.type_

        identifier = self.identifier

        name = self.name

        subject_of = []
        for subject_of_item_data in self.subject_of:
            subject_of_item: dict[str, Any]
            if isinstance(subject_of_item_data, InventoryLink):
                subject_of_item = subject_of_item_data.to_dict()
            else:
                subject_of_item = subject_of_item_data.to_dict()

            subject_of.append(subject_of_item)

        hsfile_count = self.hsfile_count

        creative_work_status = self.creative_work_status.value

        has_part = []
        for has_part_item_data in self.has_part:
            has_part_item = has_part_item_data.to_dict()
            has_part.append(has_part_item)

        hsgeneration: None | str | Unset
        if isinstance(self.hsgeneration, Unset):
            hsgeneration = UNSET
        else:
            hsgeneration = self.hsgeneration

        hsmanifest: dict[str, Any] | None | Unset
        if isinstance(self.hsmanifest, Unset):
            hsmanifest = UNSET
        elif isinstance(self.hsmanifest, Reference):
            hsmanifest = self.hsmanifest.to_dict()
        else:
            hsmanifest = self.hsmanifest

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "@context": context,
                "@type": type_,
                "identifier": identifier,
                "name": name,
                "subjectOf": subject_of,
                "hs:fileCount": hsfile_count,
                "creativeWorkStatus": creative_work_status,
                "hasPart": has_part,
            }
        )
        if hsgeneration is not UNSET:
            field_dict["hs:generation"] = hsgeneration
        if hsmanifest is not UNSET:
            field_dict["hs:manifest"] = hsmanifest

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.export_has_part_item import ExportHasPartItem
        from ..models.export_subject_of_item_type_1 import ExportSubjectOfItemType1
        from ..models.inventory_link import InventoryLink
        from ..models.reference import Reference

        d = dict(src_dict)

        def _parse_context(data: object) -> list[Any] | str:
            try:
                if not isinstance(data, list):
                    raise TypeError()
                context_type_1 = cast(list[Any], data)

                return context_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(list[Any] | str, data)

        context = _parse_context(d.pop("@context"))

        type_ = cast(Literal["Dataset"], d.pop("@type"))
        if type_ != "Dataset":
            raise ValueError(f"@type must match const 'Dataset', got '{type_}'")

        identifier = d.pop("identifier")

        name = d.pop("name")

        subject_of = []
        _subject_of = d.pop("subjectOf")
        for subject_of_item_data in _subject_of:

            def _parse_subject_of_item(data: object) -> ExportSubjectOfItemType1 | InventoryLink:
                try:
                    if not isinstance(data, dict):
                        raise TypeError()
                    subject_of_item_type_0 = InventoryLink.from_dict(data)

                    return subject_of_item_type_0
                except (TypeError, ValueError, AttributeError, KeyError):
                    pass
                if not isinstance(data, dict):
                    raise TypeError()
                subject_of_item_type_1 = ExportSubjectOfItemType1.from_dict(data)

                return subject_of_item_type_1

            subject_of_item = _parse_subject_of_item(subject_of_item_data)

            subject_of.append(subject_of_item)

        hsfile_count = d.pop("hs:fileCount")

        creative_work_status = ExportCreativeworkstatus(d.pop("creativeWorkStatus"))

        has_part = []
        _has_part = d.pop("hasPart")
        for has_part_item_data in _has_part:
            has_part_item = ExportHasPartItem.from_dict(has_part_item_data)

            has_part.append(has_part_item)

        def _parse_hsgeneration(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        hsgeneration = _parse_hsgeneration(d.pop("hs:generation", UNSET))

        def _parse_hsmanifest(data: object) -> None | Reference | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                hsmanifest_type_0 = Reference.from_dict(data)

                return hsmanifest_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Reference | Unset, data)

        hsmanifest = _parse_hsmanifest(d.pop("hs:manifest", UNSET))

        export = cls(
            context=context,
            type_=type_,
            identifier=identifier,
            name=name,
            subject_of=subject_of,
            hsfile_count=hsfile_count,
            creative_work_status=creative_work_status,
            has_part=has_part,
            hsgeneration=hsgeneration,
            hsmanifest=hsmanifest,
        )

        export.additional_properties = d
        return export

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
