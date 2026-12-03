import uuid
from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from app.modules.chat.models import Message, MessageStatus

MESSAGE_PAGE_SIZE = 30
CONVERSATION_LIMIT = 50


class StartConversation(BaseModel):
    model_config = ConfigDict(extra="forbid")

    username: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=30)]


class SendMessage(BaseModel):
    model_config = ConfigDict(extra="forbid")

    body: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=1000)]
    client_message_id: uuid.UUID


class MarkRead(BaseModel):
    model_config = ConfigDict(extra="forbid")

    seq: Annotated[int, Field(ge=0)]


class MessageResponse(BaseModel):
    id: uuid.UUID
    seq: int
    from_me: bool
    # Empty for removed messages.
    body: str
    status: MessageStatus
    created_at: datetime

    @classmethod
    def for_viewer(cls, message: Message, viewer_id: uuid.UUID) -> "MessageResponse":
        removed = message.status == MessageStatus.REMOVED
        return cls(
            id=message.id,
            seq=message.seq,
            from_me=message.sender_id == viewer_id,
            body="" if removed else message.body,
            status=MessageStatus(message.status),
            created_at=message.created_at,
        )


class MessagePage(BaseModel):
    # Oldest first. "has_more" means older messages exist.
    items: list[MessageResponse]
    has_more: bool


class Participant(BaseModel):
    username: str
    first_name: str
    avatar_url: str | None


class ConversationSummary(BaseModel):
    id: uuid.UUID
    other: Participant
    last_message: MessageResponse | None
    unread: int
