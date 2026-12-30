from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.contributor import Contributor
    from ..models.creative_work import CreativeWork
    from ..models.creator import Creator
    from ..models.grant import Grant
    from ..models.organization import Organization
    from ..models.place import Place
    from ..models.property_value import PropertyValue
    from ..models.relation import Relation
    from ..models.subject_of import SubjectOf
    from ..models.temporal_coverage import TemporalCoverage


T = TypeVar("T", bound="CoreMetadataEdit")


@_attrs_define
class CoreMetadataEdit:
    """A variant of the CoreMetadata class that marks all fields as read-only except for the ones that are editable.
    This is used for the resource edit page.

        Attributes:
            name (str): A text string with a descriptive name or title for the resource.
            additional_property (list[PropertyValue] | Unset): Additional properties of the place.
            contributor (list[Contributor | Organization] | Unset): Person or Organization that contributed to the
                resource.
            creator (list[Creator | Organization] | Unset): Person or Organization that created the resource.
            description (str | Unset): A text string containing a description/abstract for the resource.
            funding (list[Grant] | Unset): A Grant or monetary assistance that directly or indirectly provided funding
                or
                sponsorship for creation of the resource.
            keywords (list[str] | Unset): Keywords or tags used to describe the dataset, delimited by commas.
            license_ (CreativeWork | str | Unset): A license document that applies to the resource.
            relation (list[Relation] | Unset): All other types of relations
            spatial_coverage (Place | Unset):
            subject_of (list[SubjectOf] | Unset): Link to or citation for a related resource that is about or describes
                this
                resource - e.g., a journal paper that describes this resource or a related metadata document describing
                    the
                resource.
            temporal_coverage (TemporalCoverage | Unset):
    """

    name: str
    additional_property: list[PropertyValue] | Unset = UNSET
    contributor: list[Contributor | Organization] | Unset = UNSET
    creator: list[Creator | Organization] | Unset = UNSET
    description: str | Unset = UNSET
    funding: list[Grant] | Unset = UNSET
    keywords: list[str] | Unset = UNSET
    license_: CreativeWork | str | Unset = UNSET
    relation: list[Relation] | Unset = UNSET
    spatial_coverage: Place | Unset = UNSET
    subject_of: list[SubjectOf] | Unset = UNSET
    temporal_coverage: TemporalCoverage | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        from ..models.contributor import Contributor
        from ..models.creative_work import CreativeWork
        from ..models.creator import Creator

        name = self.name

        additional_property: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.additional_property, Unset):
            additional_property = []
            for additional_property_item_data in self.additional_property:
                additional_property_item = additional_property_item_data.to_dict()
                additional_property.append(additional_property_item)

        contributor: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.contributor, Unset):
            contributor = []
            for contributor_item_data in self.contributor:
                contributor_item: dict[str, Any]
                if isinstance(contributor_item_data, Contributor):
                    contributor_item = contributor_item_data.to_dict()
                else:
                    contributor_item = contributor_item_data.to_dict()

                contributor.append(contributor_item)

        creator: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.creator, Unset):
            creator = []
            for creator_item_data in self.creator:
                creator_item: dict[str, Any]
                if isinstance(creator_item_data, Creator):
                    creator_item = creator_item_data.to_dict()
                else:
                    creator_item = creator_item_data.to_dict()

                creator.append(creator_item)

        description = self.description

        funding: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.funding, Unset):
            funding = []
            for funding_item_data in self.funding:
                funding_item = funding_item_data.to_dict()
                funding.append(funding_item)

        keywords: list[str] | Unset = UNSET
        if not isinstance(self.keywords, Unset):
            keywords = self.keywords

        license_: dict[str, Any] | str | Unset
        if isinstance(self.license_, Unset):
            license_ = UNSET
        elif isinstance(self.license_, CreativeWork):
            license_ = self.license_.to_dict()
        else:
            license_ = self.license_

        relation: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.relation, Unset):
            relation = []
            for relation_item_data in self.relation:
                relation_item = relation_item_data.to_dict()
                relation.append(relation_item)

        spatial_coverage: dict[str, Any] | Unset = UNSET
        if not isinstance(self.spatial_coverage, Unset):
            spatial_coverage = self.spatial_coverage.to_dict()

        subject_of: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.subject_of, Unset):
            subject_of = []
            for subject_of_item_data in self.subject_of:
                subject_of_item = subject_of_item_data.to_dict()
                subject_of.append(subject_of_item)

        temporal_coverage: dict[str, Any] | Unset = UNSET
        if not isinstance(self.temporal_coverage, Unset):
            temporal_coverage = self.temporal_coverage.to_dict()

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "name": name,
            }
        )
        if additional_property is not UNSET:
            field_dict["additionalProperty"] = additional_property
        if contributor is not UNSET:
            field_dict["contributor"] = contributor
        if creator is not UNSET:
            field_dict["creator"] = creator
        if description is not UNSET:
            field_dict["description"] = description
        if funding is not UNSET:
            field_dict["funding"] = funding
        if keywords is not UNSET:
            field_dict["keywords"] = keywords
        if license_ is not UNSET:
            field_dict["license"] = license_
        if relation is not UNSET:
            field_dict["relation"] = relation
        if spatial_coverage is not UNSET:
            field_dict["spatialCoverage"] = spatial_coverage
        if subject_of is not UNSET:
            field_dict["subjectOf"] = subject_of
        if temporal_coverage is not UNSET:
            field_dict["temporalCoverage"] = temporal_coverage

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.contributor import Contributor
        from ..models.creative_work import CreativeWork
        from ..models.creator import Creator
        from ..models.grant import Grant
        from ..models.organization import Organization
        from ..models.place import Place
        from ..models.property_value import PropertyValue
        from ..models.relation import Relation
        from ..models.subject_of import SubjectOf
        from ..models.temporal_coverage import TemporalCoverage

        d = dict(src_dict)
        name = d.pop("name")

        _additional_property = d.pop("additionalProperty", UNSET)
        additional_property: list[PropertyValue] | Unset = UNSET
        if _additional_property is not UNSET:
            additional_property = []
            for additional_property_item_data in _additional_property:
                additional_property_item = PropertyValue.from_dict(additional_property_item_data)

                additional_property.append(additional_property_item)

        _contributor = d.pop("contributor", UNSET)
        contributor: list[Contributor | Organization] | Unset = UNSET
        if _contributor is not UNSET:
            contributor = []
            for contributor_item_data in _contributor:

                def _parse_contributor_item(data: object) -> Contributor | Organization:
                    try:
                        if not isinstance(data, dict):
                            raise TypeError()
                        contributor_item_type_0 = Contributor.from_dict(data)

                        return contributor_item_type_0
                    except (TypeError, ValueError, AttributeError, KeyError):
                        pass
                    if not isinstance(data, dict):
                        raise TypeError()
                    contributor_item_type_1 = Organization.from_dict(data)

                    return contributor_item_type_1

                contributor_item = _parse_contributor_item(contributor_item_data)

                contributor.append(contributor_item)

        _creator = d.pop("creator", UNSET)
        creator: list[Creator | Organization] | Unset = UNSET
        if _creator is not UNSET:
            creator = []
            for creator_item_data in _creator:

                def _parse_creator_item(data: object) -> Creator | Organization:
                    try:
                        if not isinstance(data, dict):
                            raise TypeError()
                        creator_item_type_0 = Creator.from_dict(data)

                        return creator_item_type_0
                    except (TypeError, ValueError, AttributeError, KeyError):
                        pass
                    if not isinstance(data, dict):
                        raise TypeError()
                    creator_item_type_1 = Organization.from_dict(data)

                    return creator_item_type_1

                creator_item = _parse_creator_item(creator_item_data)

                creator.append(creator_item)

        description = d.pop("description", UNSET)

        _funding = d.pop("funding", UNSET)
        funding: list[Grant] | Unset = UNSET
        if _funding is not UNSET:
            funding = []
            for funding_item_data in _funding:
                funding_item = Grant.from_dict(funding_item_data)

                funding.append(funding_item)

        keywords = cast(list[str], d.pop("keywords", UNSET))

        def _parse_license_(data: object) -> CreativeWork | str | Unset:
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                license_type_0 = CreativeWork.from_dict(data)

                return license_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(CreativeWork | str | Unset, data)

        license_ = _parse_license_(d.pop("license", UNSET))

        _relation = d.pop("relation", UNSET)
        relation: list[Relation] | Unset = UNSET
        if _relation is not UNSET:
            relation = []
            for relation_item_data in _relation:
                relation_item = Relation.from_dict(relation_item_data)

                relation.append(relation_item)

        _spatial_coverage = d.pop("spatialCoverage", UNSET)
        spatial_coverage: Place | Unset
        if isinstance(_spatial_coverage, Unset):
            spatial_coverage = UNSET
        else:
            spatial_coverage = Place.from_dict(_spatial_coverage)

        _subject_of = d.pop("subjectOf", UNSET)
        subject_of: list[SubjectOf] | Unset = UNSET
        if _subject_of is not UNSET:
            subject_of = []
            for subject_of_item_data in _subject_of:
                subject_of_item = SubjectOf.from_dict(subject_of_item_data)

                subject_of.append(subject_of_item)

        _temporal_coverage = d.pop("temporalCoverage", UNSET)
        temporal_coverage: TemporalCoverage | Unset
        if isinstance(_temporal_coverage, Unset):
            temporal_coverage = UNSET
        else:
            temporal_coverage = TemporalCoverage.from_dict(_temporal_coverage)

        core_metadata_edit = cls(
            name=name,
            additional_property=additional_property,
            contributor=contributor,
            creator=creator,
            description=description,
            funding=funding,
            keywords=keywords,
            license_=license_,
            relation=relation,
            spatial_coverage=spatial_coverage,
            subject_of=subject_of,
            temporal_coverage=temporal_coverage,
        )

        return core_metadata_edit
