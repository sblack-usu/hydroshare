from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.configuration_doimode import ConfigurationDoimode
from ..models.configuration_profile import ConfigurationProfile

if TYPE_CHECKING:
    from ..models.configuration_fileschemas import ConfigurationFileschemas
    from ..models.configuration_schema import ConfigurationSchema


T = TypeVar("T", bound="Configuration")


@_attrs_define
class Configuration:
    """
    Attributes:
        profile (ConfigurationProfile):
        doi_mode (ConfigurationDoimode):
        types (list[str]):
        schema (ConfigurationSchema):
        file_schemas (ConfigurationFileschemas):
    """

    profile: ConfigurationProfile
    doi_mode: ConfigurationDoimode
    types: list[str]
    schema: ConfigurationSchema
    file_schemas: ConfigurationFileschemas
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        profile = self.profile.value

        doi_mode = self.doi_mode.value

        types = self.types

        schema = self.schema.to_dict()

        file_schemas = self.file_schemas.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "profile": profile,
                "doiMode": doi_mode,
                "types": types,
                "schema": schema,
                "fileSchemas": file_schemas,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.configuration_fileschemas import ConfigurationFileschemas
        from ..models.configuration_schema import ConfigurationSchema

        d = dict(src_dict)
        profile = ConfigurationProfile(d.pop("profile"))

        doi_mode = ConfigurationDoimode(d.pop("doiMode"))

        types = cast(list[str], d.pop("types"))

        schema = ConfigurationSchema.from_dict(d.pop("schema"))

        file_schemas = ConfigurationFileschemas.from_dict(d.pop("fileSchemas"))

        configuration = cls(
            profile=profile,
            doi_mode=doi_mode,
            types=types,
            schema=schema,
            file_schemas=file_schemas,
        )

        configuration.additional_properties = d
        return configuration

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
