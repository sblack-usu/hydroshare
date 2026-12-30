from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.file_facts_subject_of_type_0 import FileFactsSubjectOfType0
    from ..models.selected_value import SelectedValue


T = TypeVar("T", bound="FileFacts")


@_attrs_define
class FileFacts:
    """
    Attributes:
        name (str):
        sha256 (str):
        etag (None | str | Unset):
        hsfile_identity (None | str | Unset):
        subject_of (FileFactsSubjectOfType0 | None | Unset):
        hssources (list[SelectedValue] | Unset):
    """

    name: str
    sha256: str
    etag: None | str | Unset = UNSET
    hsfile_identity: None | str | Unset = UNSET
    subject_of: FileFactsSubjectOfType0 | None | Unset = UNSET
    hssources: list[SelectedValue] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.file_facts_subject_of_type_0 import FileFactsSubjectOfType0

        name = self.name

        sha256 = self.sha256

        etag: None | str | Unset
        if isinstance(self.etag, Unset):
            etag = UNSET
        else:
            etag = self.etag

        hsfile_identity: None | str | Unset
        if isinstance(self.hsfile_identity, Unset):
            hsfile_identity = UNSET
        else:
            hsfile_identity = self.hsfile_identity

        subject_of: dict[str, Any] | None | Unset
        if isinstance(self.subject_of, Unset):
            subject_of = UNSET
        elif isinstance(self.subject_of, FileFactsSubjectOfType0):
            subject_of = self.subject_of.to_dict()
        else:
            subject_of = self.subject_of

        hssources: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.hssources, Unset):
            hssources = []
            for hssources_item_data in self.hssources:
                hssources_item = hssources_item_data.to_dict()
                hssources.append(hssources_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "name": name,
                "sha256": sha256,
            }
        )
        if etag is not UNSET:
            field_dict["etag"] = etag
        if hsfile_identity is not UNSET:
            field_dict["hs:fileIdentity"] = hsfile_identity
        if subject_of is not UNSET:
            field_dict["subjectOf"] = subject_of
        if hssources is not UNSET:
            field_dict["hs:sources"] = hssources

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.file_facts_subject_of_type_0 import FileFactsSubjectOfType0
        from ..models.selected_value import SelectedValue

        d = dict(src_dict)
        name = d.pop("name")

        sha256 = d.pop("sha256")

        def _parse_etag(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        etag = _parse_etag(d.pop("etag", UNSET))

        def _parse_hsfile_identity(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        hsfile_identity = _parse_hsfile_identity(d.pop("hs:fileIdentity", UNSET))

        def _parse_subject_of(data: object) -> FileFactsSubjectOfType0 | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                subject_of_type_0 = FileFactsSubjectOfType0.from_dict(data)

                return subject_of_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(FileFactsSubjectOfType0 | None | Unset, data)

        subject_of = _parse_subject_of(d.pop("subjectOf", UNSET))

        _hssources = d.pop("hs:sources", UNSET)
        hssources: list[SelectedValue] | Unset = UNSET
        if _hssources is not UNSET:
            hssources = []
            for hssources_item_data in _hssources:
                hssources_item = SelectedValue.from_dict(hssources_item_data)

                hssources.append(hssources_item)

        file_facts = cls(
            name=name,
            sha256=sha256,
            etag=etag,
            hsfile_identity=hsfile_identity,
            subject_of=subject_of,
            hssources=hssources,
        )

        file_facts.additional_properties = d
        return file_facts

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
