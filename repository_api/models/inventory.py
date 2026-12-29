from pydantic import BaseModel


class DirectoryEntry(BaseModel):
    name: str
    folder: bool
    etag: str | None = None
    size: int | None = None


class Directory(BaseModel):
    items: list[DirectoryEntry]
    cursor: str | None = None
