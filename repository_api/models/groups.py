from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

Role = Literal["Owner", "Manager", "Member"]


class Form(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Settings(Form):
    description: str = Field(
        min_length=1, max_length=3000, examples=["Local watershed survey team"]
    )
    purpose: str = Field(default="", max_length=500)
    privacy: Literal["public", "discoverable", "private"] = "private"
    auto_approve: bool = False
    requires_explanation: bool = False
    shareable: bool = True


class Create(Settings):
    name: str = Field(
        min_length=1,
        max_length=150,
        pattern=r"^[^/]+$",
        examples=["Catchment observers"],
    )


class Summary(BaseModel):
    id: int
    name: str
    description: str
    purpose: str
    privacy: str
    role: Role | None
    invited: bool
    requested: bool


class Person(BaseModel):
    id: int
    name: str
    role: Role


class RequestInfo(BaseModel):
    id: int
    user: int
    name: str
    invitation: bool
    explanation: str


class Detail(Summary):
    members: list[Person] | None
    pending: list[RequestInfo]
    auto_approve: bool
    requires_explanation: bool
    shareable: bool


class Join(Form):
    invite: int | None = Field(
        None, gt=0, description="Owner only. Omit to request your own membership."
    )
    explanation: str = Field("", max_length=300)


class Decision(Form):
    accept: bool


class Change(Form):
    role: Role
