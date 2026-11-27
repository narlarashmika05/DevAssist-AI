from datetime import datetime
from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, field_validator


def _clean_title(v: str) -> str:
    v = " ".join(v.split())
    if not v:
        raise ValueError("Title cannot be empty")
    return v


Title = Annotated[str, Field(max_length=200), AfterValidator(_clean_title)]


class ConversationCreate(BaseModel):
    title: Title | None = None
    folder_id: int | None = Field(default=None, gt=0)


class ConversationUpdate(BaseModel):
    """Rename / pin / move. Send folder_id: null to remove from its folder."""

    title: Title | None = None
    is_pinned: bool | None = None
    folder_id: int | None = Field(default=None, gt=0)


class ConversationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    folder_id: int | None
    is_pinned: bool
    created_at: datetime
    updated_at: datetime
    message_count: int = 0
    last_message_preview: str | None = None


class ConversationList(BaseModel):
    items: list[ConversationOut]
    total: int


class FolderCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)

    @field_validator("name")
    @classmethod
    def clean(cls, v: str) -> str:
        v = " ".join(v.split())
        if not v:
            raise ValueError("Folder name cannot be empty")
        return v


class FolderOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    created_at: datetime
    conversation_count: int = 0
