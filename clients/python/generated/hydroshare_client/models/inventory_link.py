from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, Literal, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.inventory_link_hs_kind import InventoryLinkHsKind

if TYPE_CHECKING:
    from ..models.reference import Reference


T = TypeVar("T", bound="InventoryLink")


@_attrs_define
class InventoryLink:
    """
    Attributes:
        id (str):
        type_ (Literal['MediaObject']):
        name (str):
        content_url (Reference):
        encoding_format (Literal['application/ld+json']):
        about (Reference):
        hskind (InventoryLinkHsKind):
        hsindex_digest (str):
        hsitem_count (int):
    """

    id: str
    type_: Literal["MediaObject"]
    name: str
    content_url: Reference
    encoding_format: Literal["application/ld+json"]
    about: Reference
    hskind: InventoryLinkHsKind
    hsindex_digest: str
    hsitem_count: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        type_ = self.type_

        name = self.name

        content_url = self.content_url.to_dict()

        encoding_format = self.encoding_format

        about = self.about.to_dict()

        hskind = self.hskind.value

        hsindex_digest = self.hsindex_digest

        hsitem_count = self.hsitem_count

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "@id": id,
                "@type": type_,
                "name": name,
                "contentUrl": content_url,
                "encodingFormat": encoding_format,
                "about": about,
                "hs:kind": hskind,
                "hs:indexDigest": hsindex_digest,
                "hs:itemCount": hsitem_count,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.reference import Reference

        d = dict(src_dict)
        id = d.pop("@id")

        type_ = cast(Literal["MediaObject"], d.pop("@type"))
        if type_ != "MediaObject":
            raise ValueError(f"@type must match const 'MediaObject', got '{type_}'")

        name = d.pop("name")

        content_url = Reference.from_dict(d.pop("contentUrl"))

        encoding_format = cast(Literal["application/ld+json"], d.pop("encodingFormat"))
        if encoding_format != "application/ld+json":
            raise ValueError(f"encodingFormat must match const 'application/ld+json', got '{encoding_format}'")

        about = Reference.from_dict(d.pop("about"))

        hskind = InventoryLinkHsKind(d.pop("hs:kind"))

        hsindex_digest = d.pop("hs:indexDigest")

        hsitem_count = d.pop("hs:itemCount")

        inventory_link = cls(
            id=id,
            type_=type_,
            name=name,
            content_url=content_url,
            encoding_format=encoding_format,
            about=about,
            hskind=hskind,
            hsindex_digest=hsindex_digest,
            hsitem_count=hsitem_count,
        )

        inventory_link.additional_properties = d
        return inventory_link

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
