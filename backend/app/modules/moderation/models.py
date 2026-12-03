import uuid
from datetime import datetime
from enum import StrEnum

from sqlalchemy import ForeignKey, Index, String, UniqueConstraint, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.models import Base, CreatedAtMixin


class ContentType(StrEnum):
    COMMENT = "comment"
    RECIPE = "recipe"
    RECIPE_MEDIA = "recipe_media"
    BIO = "bio"
    AVATAR = "avatar"
    NAME = "name"
    CHAT = "chat"


class ItemStatus(StrEnum):
    PENDING = "pending"
    APPROVED = "approved"
    BLOCKED = "blocked"
    # The content was changed or removed before anyone decided.
    SUPERSEDED = "superseded"


class ModerationItem(CreatedAtMixin, Base):
    """Content that was blocked or is waiting for a person. Allowed content is not stored."""

    __tablename__ = "moderation_items"
    __table_args__ = (
        # Checking the same content again cannot create a second item or warning.
        UniqueConstraint("author_id", "dedupe_key"),
        Index(
            "ix_moderation_items_pending",
            "created_at",
            postgresql_where=text("status = 'pending'"),
        ),
        Index("ix_moderation_items_content", "content_type", "content_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    author_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    content_type: Mapped[str] = mapped_column(String(15))
    content_id: Mapped[str] = mapped_column(String(40))
    # Decisions about an older version of a recipe are ignored.
    content_version: Mapped[int | None]
    excerpt: Mapped[str] = mapped_column(String(1000), default="")
    # A new bio or picture that replaces the current one only if approved.
    pending_value: Mapped[str | None] = mapped_column(String(500))
    reason: Mapped[str] = mapped_column(String(60))
    provider: Mapped[str] = mapped_column(String(10))
    status: Mapped[str] = mapped_column(String(12))
    dedupe_key: Mapped[str] = mapped_column(String(100))
    resolved_at: Mapped[datetime | None]
    resolved_by: Mapped[uuid.UUID | None]


class ContentWarning(CreatedAtMixin, Base):
    __tablename__ = "warnings"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    # One warning for each blocked item.
    item_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("moderation_items.id", ondelete="CASCADE"), unique=True
    )
    reason: Mapped[str] = mapped_column(String(60))
    # A warning that an administrator reversed no longer counts.
    revoked_at: Mapped[datetime | None]
    revoked_by: Mapped[uuid.UUID | None]


class AuditEntry(CreatedAtMixin, Base):
    """Administrator and automatic account actions. Kept after the account is deleted."""

    __tablename__ = "audit_log"

    id: Mapped[int] = mapped_column(primary_key=True)
    actor_id: Mapped[uuid.UUID | None]
    action: Mapped[str] = mapped_column(String(30))
    # An ID only, never a name, email or content.
    subject_id: Mapped[str] = mapped_column(String(40))
    detail: Mapped[dict[str, str]] = mapped_column(JSONB, default=dict)


class BannedIdentity(CreatedAtMixin, Base):
    """Keyed hashes of a banned person's details.

    Email and phone stop another sign-up. The username lets administrators see why an
    account is missing. The values themselves are not kept.
    """

    __tablename__ = "banned_identities"

    identity_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
