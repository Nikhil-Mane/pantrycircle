"""Changing delivered messages, and the AI check that follows delivery."""

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.config import Settings
from app.integrations.moderation import ContentModerator, Decision, Verdict
from app.modules.chat import events
from app.modules.chat.models import Conversation, Message, MessageStatus
from app.modules.moderation import service as moderation_service
from app.modules.moderation.models import ContentType
from app.modules.moderation.service import Content

UNAVAILABLE_REASON = "checker unavailable"


class CheckUnavailableError(Exception):
    """The AI check could not run, so the job should be retried."""


async def set_status(session: AsyncSession, message: Message, status: MessageStatus) -> None:
    message.status = status
    participants = (
        await session.execute(
            select(Conversation.user_a_id, Conversation.user_b_id).where(
                Conversation.id == message.conversation_id
            )
        )
    ).one()
    await events.conversation_changed(session, message.conversation_id, list(participants))


def _content(message: Message) -> Content:
    return Content(
        type=ContentType.CHAT,
        id=message.id,
        author_id=message.sender_id,
        excerpt=message.body,
        source=f"delivered:{message.id}",
    )


async def check_delivered_message(
    session_factory: async_sessionmaker[AsyncSession],
    settings: Settings,
    moderator: ContentModerator,
    message_id: uuid.UUID,
    *,
    last_attempt: bool,
) -> None:
    """Remove an unsafe message after delivery, or queue a doubtful one for a person."""
    async with session_factory() as session:
        message = await session.get(Message, message_id)
        if message is None or message.status != MessageStatus.VISIBLE:
            return
        body = message.body

    # No database connection is held while the AI service is called.
    verdict = await moderator.check_text(body)
    if verdict.allowed:
        return
    if verdict.reason == UNAVAILABLE_REASON and not last_attempt:
        raise CheckUnavailableError

    async with session_factory.begin() as session:
        message = await session.get(Message, message_id, with_for_update=True)
        if message is None or message.status != MessageStatus.VISIBLE:
            return
        if verdict.decision == Decision.BLOCK:
            await set_status(session, message, MessageStatus.REMOVED)
            await _record_removal(session, settings, message, verdict)
        else:
            # Stays visible while a person decides.
            await moderation_service.hold(session, _content(message), verdict)


async def _record_removal(
    session: AsyncSession, settings: Settings, message: Message, verdict: Verdict
) -> None:
    item_id = await moderation_service.record(session, _content(message), verdict)
    if item_id:
        await moderation_service.warn(
            session,
            settings,
            user_id=message.sender_id,
            item_id=item_id,
            reason=verdict.reason,
        )
