import uuid

from sqlalchemy import ColumnElement, and_, case, func, or_, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased

from app.modules.chat.models import Conversation, Message, MessageStatus
from app.modules.users.models import User, UserStatus

ConversationRow = tuple[Conversation, User, "Message | None", int]


def _is_participant(user_id: uuid.UUID) -> ColumnElement[bool]:
    return or_(Conversation.user_a_id == user_id, Conversation.user_b_id == user_id)


def _visible_to(user_id: uuid.UUID, message: type[Message]) -> ColumnElement[bool]:
    """Held messages are seen only by their sender."""
    return or_(message.status != MessageStatus.HELD, message.sender_id == user_id)


async def get_or_create(session: AsyncSession, first: uuid.UUID, second: uuid.UUID) -> uuid.UUID:
    user_a, user_b = sorted((first, second))
    await session.execute(
        insert(Conversation)
        .values(id=uuid.uuid4(), user_a_id=user_a, user_b_id=user_b)
        .on_conflict_do_nothing(index_elements=["user_a_id", "user_b_id"])
    )
    statement = select(Conversation.id).where(
        Conversation.user_a_id == user_a, Conversation.user_b_id == user_b
    )
    return (await session.execute(statement)).scalar_one()


async def list_for_user(
    session: AsyncSession,
    user_id: uuid.UUID,
    *,
    conversation_id: uuid.UUID | None = None,
    only_with_messages: bool = False,
    limit: int = 1,
) -> list[ConversationRow]:
    """Conversations with active accounts, with the last message and unread count.

    This is also the access check: a conversation that is not returned does not exist
    for this user.
    """
    other = aliased(User)
    other_id = case(
        (Conversation.user_a_id == user_id, Conversation.user_b_id),
        else_=Conversation.user_a_id,
    )
    read_seq = case(
        (Conversation.user_a_id == user_id, Conversation.a_read_seq),
        else_=Conversation.b_read_seq,
    )
    last_seq = (
        select(func.max(Message.seq))
        .where(Message.conversation_id == Conversation.id, _visible_to(user_id, Message))
        .correlate(Conversation)
        .scalar_subquery()
    )
    unread = (
        select(func.count())
        .where(
            Message.conversation_id == Conversation.id,
            Message.seq > read_seq,
            Message.sender_id != user_id,
            Message.status == MessageStatus.VISIBLE,
        )
        .correlate(Conversation)
        .scalar_subquery()
    )
    statement = (
        select(Conversation, other, Message, unread)
        .join(other, and_(other.id == other_id, other.status == UserStatus.ACTIVE))
        .outerjoin(
            Message, and_(Message.conversation_id == Conversation.id, Message.seq == last_seq)
        )
        .where(_is_participant(user_id))
        .order_by(
            func.coalesce(Conversation.last_message_at, Conversation.created_at).desc(),
            Conversation.id,
        )
        .limit(limit)
    )
    if conversation_id:
        statement = statement.where(Conversation.id == conversation_id)
    if only_with_messages:
        # Opening a chat must not add an empty entry to the other person's list.
        statement = statement.where(Message.id.is_not(None))
    rows = await session.execute(statement)
    return [(row[0], row[1], row[2], row[3]) for row in rows.all()]


async def list_messages(
    session: AsyncSession,
    conversation_id: uuid.UUID,
    viewer_id: uuid.UUID,
    *,
    before: int | None,
    limit: int,
) -> list[Message]:
    """Newest first."""
    statement = (
        select(Message)
        .where(Message.conversation_id == conversation_id, _visible_to(viewer_id, Message))
        .order_by(Message.seq.desc())
        .limit(limit)
    )
    if before is not None:
        statement = statement.where(Message.seq < before)
    return list(await session.scalars(statement))


async def find_sent(
    session: AsyncSession, sender_id: uuid.UUID, client_message_id: uuid.UUID
) -> Message | None:
    return await session.scalar(
        select(Message).where(
            Message.sender_id == sender_id, Message.client_message_id == client_message_id
        )
    )


async def next_seq(session: AsyncSession, conversation_id: uuid.UUID) -> int:
    """Updating the row makes parallel sends wait, so numbers have no gaps or repeats."""
    statement = (
        update(Conversation)
        .where(Conversation.id == conversation_id)
        .values(last_seq=Conversation.last_seq + 1, last_message_at=func.now())
        .returning(Conversation.last_seq)
    )
    return (await session.execute(statement)).scalar_one()


async def mark_read(
    session: AsyncSession, conversation_id: uuid.UUID, user_id: uuid.UUID, seq: int
) -> None:
    """The read position only moves forward and never past the newest message."""
    for user_column, read_column in (
        (Conversation.user_a_id, Conversation.a_read_seq),
        (Conversation.user_b_id, Conversation.b_read_seq),
    ):
        await session.execute(
            update(Conversation)
            .where(Conversation.id == conversation_id, user_column == user_id)
            .values(
                {
                    read_column.key: func.greatest(
                        read_column, func.least(seq, Conversation.last_seq)
                    )
                }
            )
        )
