"""Comments, ratings and saved recipes. Comments and ratings are separate records."""

import uuid
from datetime import datetime

from sqlalchemy import CheckConstraint, ForeignKey, Index, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.models import Base, CreatedAtMixin
from app.modules.users.models import User


def _user_key(*, primary: bool = False) -> Mapped[uuid.UUID]:
    return mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=primary)


def _recipe_key(*, primary: bool = False) -> Mapped[uuid.UUID]:
    return mapped_column(ForeignKey("recipes.id", ondelete="CASCADE"), primary_key=primary)


class Comment(CreatedAtMixin, Base):
    __tablename__ = "comments"
    __table_args__ = (
        UniqueConstraint("author_id", "client_request_id"),
        Index("ix_comments_recipe_created", "recipe_id", "created_at", "id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    recipe_id: Mapped[uuid.UUID] = _recipe_key()
    author_id: Mapped[uuid.UUID] = _user_key()
    # Sent by the browser, so a retried post cannot appear twice.
    client_request_id: Mapped[uuid.UUID]
    body: Mapped[str] = mapped_column(String(1000))
    # "approved", "pending" (visible only to its author) or "blocked".
    status: Mapped[str] = mapped_column(String(10), default="approved", server_default="approved")
    author: Mapped[User] = relationship(lazy="raise")


class Rating(Base):
    """One changeable score per person for each recipe."""

    __tablename__ = "ratings"
    __table_args__ = (
        CheckConstraint("score BETWEEN 1 AND 5", name="score_range"),
        Index("ix_ratings_user", "user_id"),
    )

    recipe_id: Mapped[uuid.UUID] = _recipe_key(primary=True)
    user_id: Mapped[uuid.UUID] = _user_key(primary=True)
    score: Mapped[int]
    updated_at: Mapped[datetime] = mapped_column(server_default=func.now(), onupdate=func.now())


class SavedRecipe(CreatedAtMixin, Base):
    __tablename__ = "saved_recipes"
    __table_args__ = (Index("ix_saved_recipes_recipe", "recipe_id"),)

    user_id: Mapped[uuid.UUID] = _user_key(primary=True)
    recipe_id: Mapped[uuid.UUID] = _recipe_key(primary=True)
