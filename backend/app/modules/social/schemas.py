import uuid
from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from app.modules.social.models import Comment
from app.modules.users.schemas import avatar_url

COMMENT_PAGE_SIZE = 10


class CommentCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    body: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=1000)]
    client_request_id: uuid.UUID


class CommentResponse(BaseModel):
    id: uuid.UUID
    body: str
    created_at: datetime
    # "pending" comments are shown only to their author.
    status: str
    author_username: str
    author_avatar_url: str | None

    @classmethod
    def from_comment(cls, comment: Comment) -> "CommentResponse":
        return cls(
            id=comment.id,
            body=comment.body,
            created_at=comment.created_at,
            status=comment.status,
            author_username=comment.author.username,
            author_avatar_url=avatar_url(comment.author),
        )


class CommentPage(BaseModel):
    items: list[CommentResponse]
    next_cursor: str | None


class RatingInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    score: Annotated[int, Field(ge=1, le=5, strict=True)]


class Engagement(BaseModel):
    """How the person asking relates to a recipe, with the current totals."""

    rating_average: float | None
    rating_count: int
    comment_count: int
    my_rating: int | None
    is_saved: bool
