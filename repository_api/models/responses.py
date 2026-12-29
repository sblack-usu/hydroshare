from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class LocalSession(BaseModel):
    signedIn: bool
    id: int | None = None
    username: str | None = None


class Configuration(BaseModel):
    profile: Literal["generic", "scientific"]
    doiMode: Literal["mock", "test"]
    types: list[str]
    resourceSchema: dict = Field(alias="schema")
    fileSchemas: dict[str, dict]


class Created(BaseModel):
    id: str = Field(examples=["1234567890abcdef1234567890abcdef"])


class ScopedKey(BaseModel):
    aws_access_key_id: str
    aws_secret_access_key: str = Field(
        description="Sensitive temporary secret. Never persist or log."
    )


class Publication(BaseModel):
    doi: str = Field(examples=["mock:10.0000/example"])


class LocalName(BaseModel):
    id: int
    name: str


class LocalUser(LocalName):
    username: str


class Targets(BaseModel):
    current: int
    role: str
    protected: int | None
    published: bool
    users: list[LocalUser]
    groups: list[LocalName]
    eligible: list[int]


class Membership(BaseModel):
    id: int
    role: Literal["Owner", "Change", "View"]


class UserGrant(Membership):
    grantor: int


class LocalGroup(LocalName):
    members: list[Membership]


class MyRecord(Created):
    role: str
    published: bool
    direct: list[UserGrant]
    groups: list[Membership]


class MyResources(BaseModel):
    current: int
    groups: list[LocalGroup]
    users: list[LocalUser]
    resources: list[MyRecord]


class Reference(BaseModel):
    iri: str = Field(alias="@id")


class SelectedValue(BaseModel):
    field: str = Field(alias="hs:field")
    sources: list[str] = Field(alias="hs:source")
    selection: str = Field(alias="hs:selection")
    derived: list[Reference] = Field(alias="prov:wasDerivedFrom")


class FileFacts(BaseModel):
    model_config = ConfigDict(extra="allow")
    name: str
    sha256: str
    etag: str | None = None
    file_identity: str | None = Field(None, alias="hs:fileIdentity")
    subjectOf: dict | None = None
    sources: list[SelectedValue] = Field(default_factory=list, alias="hs:sources")


class CanonicalDataset(BaseModel):
    model_config = ConfigDict(extra="allow")
    context: str | list = Field(alias="@context")
    kind: Literal["Dataset"] = Field(alias="@type")
    identifier: str
    name: str
    hasPart: list[FileFacts]
    creativeWorkStatus: Literal["Published", "Private"]
    generation: str | None = Field(None, alias="hs:generation")
    manifest: Reference | None = Field(None, alias="hs:manifest")


class GenerationManifest(BaseModel):
    model_config = ConfigDict(extra="allow")
    generation: str
    predecessor: str | None
    inputs: dict[str, dict]
    values: list[SelectedValue]
    policy: dict
    output: dict
    activity: dict


class SearchDocument(BaseModel):
    model_config = ConfigDict(extra="allow")
    name: str
    identifier: list[str]
    creativeWorkStatus: dict


class Hit(BaseModel):
    key: str = Field(alias="_id")
    document: list[SearchDocument]
    paginationToken: str
    highlights: list


class Count(BaseModel):
    count: int
    key: str | None = Field(None, alias="_id")


class Facets(BaseModel):
    total: list[Count]
    creativeWorkStatus: list[Count]
    content_types: list[Count]
    keywords: list[Count]
    people: list[Count]
    funders: list[Count]


class Hint(BaseModel):
    highlights: list[dict]


class Problem(BaseModel):
    detail: str | list[dict]


class InventoryLink(BaseModel):
    id: str = Field(alias="@id")
    kind: Literal["MediaObject"] = Field(alias="@type")
    name: str
    contentUrl: Reference
    encodingFormat: Literal["application/ld+json"]
    about: Reference
    role: Literal["files", "types"] = Field(alias="hs:kind")
    digest: str = Field(alias="hs:indexDigest")
    count: int = Field(alias="hs:itemCount")


class InventoryGraph(BaseModel):
    context: list = Field(alias="@context")
    graph: list[dict] = Field(alias="@graph")


class SummaryDataset(BaseModel):
    model_config = ConfigDict(extra="allow")
    context: str | list = Field(alias="@context")
    kind: Literal["Dataset"] = Field(alias="@type")
    identifier: str
    name: str
    subjectOf: list[InventoryLink | dict]
    count: int = Field(alias="hs:fileCount")
    creativeWorkStatus: Literal["Published", "Private"]
    generation: str | None = Field(None, alias="hs:generation")
    manifest: Reference | None = Field(None, alias="hs:manifest")


class Export(SummaryDataset):
    hasPart: list[dict]


class FileTrace(BaseModel):
    generation: str
    inputs: dict[str, dict]
    values: list[SelectedValue]
