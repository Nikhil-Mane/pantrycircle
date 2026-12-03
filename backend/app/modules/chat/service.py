import uuid

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.errors import BadRequestError, NotFoundError
from app.integrations.moderation import ContentModerator, Decision
from app.modules.chat import events, repository
from app.modules.chat.models import Message, MessageStatus
from app.modules.chat.schemas import (
    CONVERSATION_LIMIT,
    MESSAGE_PAGE_SIZE,
    ConversationSummary,
    MessagePage,
    MessageResponse,
    Participant,
    SendMessage,
)
from app.modules.moderation import service as moderation_service
from app.modules.moderation.models import ContentType
from app.modules.moderation.service import Content
from app.modules.notifications.service import enqueue_email
from app.modules.notifications.templates import Template
from app.modules.users import service as users_service
from app.modules.users.models import User
from app.modules.users.schemas import avatar_url

# Ahead of ordinary email, behind sign-in codes.
CHAT_CHECK_PRIORITY = 5


class SelfChatError(BadRequestError):
    code = "self_chat"
    message = "You cannot start a chat with yourself."


def _summary(row: repository.ConversationRow, viewer_id: uuid.UUID) -> ConversationSummary:
    conversation, other, last_message, unread = row
    return ConversationSummary(
        id=conversation.id,
        other=Participant(
            username=other.username, first_name=other.first_name, avatar_url=avatar_url(other)
        ),
        last_message=MessageResponse.for_viewer(last_message, viewer_id) if last_message else None,
        unread=unread,
    )


async def _access(
    session: AsyncSession, conversation_id: uuid.UUID, user_id: uuid.UUID
) -> repository.ConversationRow:
    rows = await repository.list_for_user(session, user_id, conversation_id=conversation_id)
    if not rows:
        # Someone else's conversation looks the same as a missing one.
        raise NotFoundError("That conversation does not exist.")
    return rows[0]


async def list_conversations(
    session: AsyncSession, user_id: uuid.UUID
) -> list[ConversationSummary]:
    rows = await repository.list_for_user(
        session, user_id, only_with_messages=True, limit=CONVERSATION_LIMIT
    )
    return [_summary(row, user_id) for row in rows]


async def read_conversation(
    session: AsyncSession, conversation_id: uuid.UUID, user_id: uuid.UUID
) -> ConversationSummary:
    return _summary(await _access(session, conversation_id, user_id), user_id)


async def start_conversation(
    session: AsyncSession, user: User, username: str
) -> ConversationSummary:
    target = await users_service.get_active_profile(session, username)
    if target.id == user.id:
        raise SelfChatError()
    conversation_id = await repository.get_or_create(session, user.id, target.id)
    await session.commit()
    return await read_conversation(session, conversation_id, user.id)


async def list_messages(
    session: AsyncSession, conversation_id: uuid.UUID, user_id: uuid.UUID, before: int | None
) -> MessagePage:
    await _access(session, conversation_id, user_id)
    newest_first = await repository.list_messages(
        session, conversation_id, user_id, before=before, limit=MESSAGE_PAGE_SIZE + 1
    )
    page = newest_first[:MESSAGE_PAGE_SIZE]
    return MessagePage(
        items=[MessageResponse.for_viewer(message, user_id) for message in reversed(page)],
        has_more=len(newest_first) > len(page),
    )


async def send_message(
    session: AsyncSession,
    settings: Settings,
    prefilter: ContentModerator,
    conversation_id: uuid.UUID,
    sender_id: uuid.UUID,
    data: SendMessage,
) -> MessageResponse:
    """Check with the basic rules, save, then signal both people.

    With the AI provider, a second check runs right after delivery.
    """
    conversation, other, _, _ = await _access(session, conversation_id, sender_id)
    other_id = other.id
    existing = await repository.find_sent(session, sender_id, data.client_message_id)
    if existing:
        return MessageResponse.for_viewer(existing, sender_id)
    await session.commit()

    verdict = await prefilter.check_text(data.body)
    message_id = uuid.uuid4()
    content = Content(
        type=ContentType.CHAT,
        id=message_id,
        author_id=sender_id,
        excerpt=data.body,
        source=f"{data.client_message_id}:{data.body}",
    )
    await moderation_service.enforce(session, settings, content, verdict)
    held = verdict.decision == Decision.REVIEW

    seq = await repository.next_seq(session, conversation.id)
    message = Message(
        id=message_id,
        conversation_id=conversation.id,
        sender_id=sender_id,
        client_message_id=data.client_message_id,
        seq=seq,
        body=data.body,
        status=MessageStatus.HELD if held else MessageStatus.VISIBLE,
    )
    session.add(message)
    try:
        await session.flush()
        await repository.mark_read(session, conversation.id, sender_id, seq)
        if held:
            await moderation_service.hold(session, content, verdict)
        elif settings.moderation_provider == "azure":
            enqueue_email(
                session,
                recipient="",
                template=Template.CHAT_CHECK,
                context={"message_id": str(message_id)},
                priority=CHAT_CHECK_PRIORITY,
            )
        recipients = [sender_id] if held else [sender_id, other_id]
        await events.conversation_changed(session, conversation.id, recipients)
        await session.commit()
    except IntegrityError:
        # The same message arrived twice at once; return the one that was saved.
        await session.rollback()
    saved = await repository.find_sent(session, sender_id, data.client_message_id)
    if saved is None:
        raise NotFoundError("That conversation does not exist.")
    return MessageResponse.for_viewer(saved, sender_id)


async def mark_read(
    session: AsyncSession, conversation_id: uuid.UUID, user_id: uuid.UUID, seq: int
) -> ConversationSummary:
    await _access(session, conversation_id, user_id)
    await repository.mark_read(session, conversation_id, user_id, seq)
    await session.commit()
    return await read_conversation(session, conversation_id, user_id)
