"""One-to-one conversations and their messages."""

import uuid
from datetime import datetime
from enum import StrEnum

from sqlalchemy import CheckConstraint, ForeignKey, Index, String, UniqueConstraint, text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.models import Base, CreatedAtMixin


class MessageStatus(StrEnum):
    VISIBLE = "visible"
    # Waiting for review before the other person may see it.
    HELD = "held"
    # Removed after delivery.
    REMOVED = "removed"


class Conversation(CreatedAtMixin, Base):
    """The two people are stored in a fixed order, so a pair has only one conversation.

    Deleting either account deletes the conversation and its messages.
    """

    __tablename__ = "conversations"
    __table_args__ = (
        UniqueConstraint("user_a_id", "user_b_id"),
        CheckConstraint("user_a_id < user_b_id", name="ordered_pair"),
        Index("ix_conversations_user_b", "user_b_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    user_a_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    user_b_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    # The number of the newest message. Raising it orders messages without gaps.
    last_seq: Mapped[int] = mapped_column(default=0, server_default=text("0"))
    a_read_seq: Mapped[int] = mapped_column(default=0, server_default=text("0"))
    b_read_seq: Mapped[int] = mapped_column(default=0, server_default=text("0"))
    last_message_at: Mapped[datetime | None]


class Message(CreatedAtMixin, Base):
    __tablename__ = "messages"
    __table_args__ = (
        UniqueConstraint("conversation_id", "seq"),
        # A message sent twice, for example after a lost reply, is stored once.
        UniqueConstraint("sender_id", "client_message_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    conversation_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("conversations.id", ondelete="CASCADE")
    )
    sender_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    client_message_id: Mapped[uuid.UUID]
    seq: Mapped[int]
    body: Mapped[str] = mapped_column(String(1000))
    status: Mapped[str] = mapped_column(String(10), default=MessageStatus.VISIBLE)
