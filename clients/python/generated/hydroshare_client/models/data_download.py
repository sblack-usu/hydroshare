from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.data_download_type import DataDownloadType
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.defined_term import DefinedTerm
    from ..models.media_object_part_of import MediaObjectPartOf


T = TypeVar("T", bound="DataDownload")


@_attrs_define
class DataDownload:
    """
    Attributes:
        content_size (str): Represents the file size, expressed in bytes, kilobytes, megabytes, or another unit of
            measurement.
        content_url (str): The direct URL link to access or download the actual content of the media object.
        name (str): The name of the media object (file).
        type_ (DataDownloadType | Unset): All or part of a Dataset in downloadable form. Default:
            DataDownloadType.DATADOWNLOAD.
        encoding_format (str | Unset): Represents the specific file format in which the media is encoded.
        is_part_of (list[MediaObjectPartOf] | Unset): Link to or citation for a related metadata document that this
            media object is a part of
        measurement_method (DefinedTerm | str | Unset): A subproperty of measurementTechnique that can be used for
            specifying specific methods, in particular via MeasurementMethodEnum.
        measurement_technique (DefinedTerm | str | Unset): A technique, method or technology used in an Observation,
            StatisticalVariable or Dataset (or DataDownload, DataCatalog), corresponding to the method used for
                measuring
            the corresponding variable(s) (for datasets, described using variableMeasured; for Observation, a
            StatisticalVariable). Often but not necessarily each variableMeasured will have an explicit representation
                as
            (or mapping to) an property such as those defined in Schema.org, or other RDF vocabularies and 'knowledge
            graphs'. In that case the subproperty of variableMeasured called measuredProperty is applicable.
        sha256 (str | Unset): The SHA-256 hash of the media object.
    """

    content_size: str
    content_url: str
    name: str
    type_: DataDownloadType | Unset = DataDownloadType.DATADOWNLOAD
    encoding_format: str | Unset = UNSET
    is_part_of: list[MediaObjectPartOf] | Unset = UNSET
    measurement_method: DefinedTerm | str | Unset = UNSET
    measurement_technique: DefinedTerm | str | Unset = UNSET
    sha256: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.defined_term import DefinedTerm

        content_size = self.content_size

        content_url = self.content_url

        name = self.name

        type_: str | Unset = UNSET
        if not isinstance(self.type_, Unset):
            type_ = self.type_.value

        encoding_format = self.encoding_format

        is_part_of: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.is_part_of, Unset):
            is_part_of = []
            for is_part_of_item_data in self.is_part_of:
                is_part_of_item = is_part_of_item_data.to_dict()
                is_part_of.append(is_part_of_item)

        measurement_method: dict[str, Any] | str | Unset
        if isinstance(self.measurement_method, Unset):
            measurement_method = UNSET
        elif isinstance(self.measurement_method, DefinedTerm):
            measurement_method = self.measurement_method.to_dict()
        else:
            measurement_method = self.measurement_method

        measurement_technique: dict[str, Any] | str | Unset
        if isinstance(self.measurement_technique, Unset):
            measurement_technique = UNSET
        elif isinstance(self.measurement_technique, DefinedTerm):
            measurement_technique = self.measurement_technique.to_dict()
        else:
            measurement_technique = self.measurement_technique

        sha256 = self.sha256

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "contentSize": content_size,
                "contentUrl": content_url,
                "name": name,
            }
        )
        if type_ is not UNSET:
            field_dict["@type"] = type_
        if encoding_format is not UNSET:
            field_dict["encodingFormat"] = encoding_format
        if is_part_of is not UNSET:
            field_dict["isPartOf"] = is_part_of
        if measurement_method is not UNSET:
            field_dict["measurementMethod"] = measurement_method
        if measurement_technique is not UNSET:
            field_dict["measurementTechnique"] = measurement_technique
        if sha256 is not UNSET:
            field_dict["sha256"] = sha256

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.defined_term import DefinedTerm
        from ..models.media_object_part_of import MediaObjectPartOf

        d = dict(src_dict)
        content_size = d.pop("contentSize")

        content_url = d.pop("contentUrl")

        name = d.pop("name")

        _type_ = d.pop("@type", UNSET)
        type_: DataDownloadType | Unset
        if isinstance(_type_, Unset):
            type_ = UNSET
        else:
            type_ = DataDownloadType(_type_)

        encoding_format = d.pop("encodingFormat", UNSET)

        _is_part_of = d.pop("isPartOf", UNSET)
        is_part_of: list[MediaObjectPartOf] | Unset = UNSET
        if _is_part_of is not UNSET:
            is_part_of = []
            for is_part_of_item_data in _is_part_of:
                is_part_of_item = MediaObjectPartOf.from_dict(is_part_of_item_data)

                is_part_of.append(is_part_of_item)

        def _parse_measurement_method(data: object) -> DefinedTerm | str | Unset:
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                measurement_method_type_0 = DefinedTerm.from_dict(data)

                return measurement_method_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(DefinedTerm | str | Unset, data)

        measurement_method = _parse_measurement_method(d.pop("measurementMethod", UNSET))

        def _parse_measurement_technique(data: object) -> DefinedTerm | str | Unset:
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                measurement_technique_type_0 = DefinedTerm.from_dict(data)

                return measurement_technique_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(DefinedTerm | str | Unset, data)

        measurement_technique = _parse_measurement_technique(d.pop("measurementTechnique", UNSET))

        sha256 = d.pop("sha256", UNSET)

        data_download = cls(
            content_size=content_size,
            content_url=content_url,
            name=name,
            type_=type_,
            encoding_format=encoding_format,
            is_part_of=is_part_of,
            measurement_method=measurement_method,
            measurement_technique=measurement_technique,
            sha256=sha256,
        )

        data_download.additional_properties = d
        return data_download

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
