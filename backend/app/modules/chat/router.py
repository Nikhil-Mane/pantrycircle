import uuid
from datetime import timedelta
from typing import Annotated

from fastapi import APIRouter, Query, status

from app.core.database import SessionDep
from app.core.dependencies import PrefilterDep, RateLimiterDep, SettingsDep
from app.modules.auth.dependencies import CurrentUser
from app.modules.chat import service
from app.modules.chat.schemas import (
    ConversationSummary,
    MarkRead,
    MessagePage,
    MessageResponse,
    SendMessage,
    StartConversation,
)

router = APIRouter(prefix="/chat/conversations", tags=["chat"])


@router.get("")
async def list_conversations(user: CurrentUser, session: SessionDep) -> list[ConversationSummary]:
    return await service.list_conversations(session, user.id)


@router.post("")
async def start_conversation(
    data: StartConversation, user: CurrentUser, session: SessionDep, limiter: RateLimiterDep
) -> ConversationSummary:
    await limiter.hit(f"chat-start:{user.id}", limit=20, window=timedelta(hours=1))
    return await service.start_conversation(session, user, data.username)


@router.get("/{conversation_id}")
async def read_conversation(
    conversation_id: uuid.UUID, user: CurrentUser, session: SessionDep
) -> ConversationSummary:
    return await service.read_conversation(session, conversation_id, user.id)


@router.get("/{conversation_id}/messages")
async def list_messages(
    conversation_id: uuid.UUID,
    user: CurrentUser,
    session: SessionDep,
    before: Annotated[int | None, Query(ge=1)] = None,
) -> MessagePage:
    return await service.list_messages(session, conversation_id, user.id, before)


@router.post("/{conversation_id}/messages", status_code=status.HTTP_201_CREATED)
async def send_message(
    conversation_id: uuid.UUID,
    data: SendMessage,
    user: CurrentUser,
    session: SessionDep,
    settings: SettingsDep,
    prefilter: PrefilterDep,
    limiter: RateLimiterDep,
) -> MessageResponse:
    await limiter.hit(f"chat-send:{user.id}", limit=30, window=timedelta(minutes=1))
    return await service.send_message(session, settings, prefilter, conversation_id, user.id, data)


@router.put("/{conversation_id}/read")
async def mark_read(
    conversation_id: uuid.UUID, data: MarkRead, user: CurrentUser, session: SessionDep
) -> ConversationSummary:
    return await service.mark_read(session, conversation_id, user.id, data.seq)
