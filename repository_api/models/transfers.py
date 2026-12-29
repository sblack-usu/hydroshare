from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class Transfer(BaseModel):
    model_config = ConfigDict(extra="forbid")
    action: Literal["copy", "move"]
    destination: str = Field(
        description="New relative file path. Rename is a move within a folder."
    )


class Transferred(BaseModel):
    destination: str
    etag: str
    metadata: Literal["copied", "preserved", "absent"]
