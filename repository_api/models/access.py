from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class Entry(BaseModel):
    id: int
    user: int
    grantor: int
    resource: str
    privilege: Literal["Owner", "Change", "View"]


class GroupEntry(BaseModel):
    id: int
    group: int
    grantor: int
    resource: str
    privilege: Literal["Change", "View"]


class ACL(BaseModel):
    targets: dict | None = None
    users: list[Entry]
    groups: list[GroupEntry]


class Change(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={
            "oneOf": [{"required": ["user_id"]}, {"required": ["group_id"]}]
        },
    )
    user_id: int | str | None = None
    group_id: int | str | None = None
    privilege: int = Field(
        ge=1, le=4, description="1 owner, 2 change, 3 view, 4 revoke"
    )


class Success(BaseModel):
    success: str


class EffectivePermission(BaseModel):
    permission: Literal["none", "view", "edit", "owner"]
