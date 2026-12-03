import uuid
from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, StringConstraints

from app.modules.moderation.models import ContentType


class ReviewItem(BaseModel):
    id: uuid.UUID
    content_type: ContentType
    content_id: str
    author_username: str
    excerpt: str
    reason: str
    provider: str
    created_at: datetime
    # Set for pictures and videos, so the reviewer can see them.
    preview_url: str | None
    preview_kind: str | None
    recipe_id: uuid.UUID | None


class ReviewQueue(BaseModel):
    items: list[ReviewItem]
    total: int


class WarningInfo(BaseModel):
    id: uuid.UUID
    reason: str
    content_type: ContentType
    excerpt: str
    created_at: datetime
    revoked: bool


class AccountInfo(BaseModel):
    username: str
    status: str
    suspended_until: datetime | None
    is_admin: bool
    active_warnings: int
    warnings: list[WarningInfo]


class BanRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    # The username typed again, to prevent banning the wrong account by mistake.
    confirm_username: Annotated[str, StringConstraints(strip_whitespace=True, max_length=30)]
