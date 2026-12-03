import uuid
from datetime import datetime

from sqlalchemy import delete, func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.subscriptions.models import Follow
from app.modules.users.models import User, UserStatus


async def add_follow(session: AsyncSession, follower_id: uuid.UUID, followed_id: uuid.UUID) -> bool:
    """Return True only when the subscription is new. Safe when sent twice at once."""
    inserted = await session.scalar(
        insert(Follow)
        .values(follower_id=follower_id, followed_id=followed_id)
        .on_conflict_do_nothing()
        .returning(Follow.followed_id)
    )
    return inserted is not None


async def remove_follow(
    session: AsyncSession, follower_id: uuid.UUID, followed_id: uuid.UUID
) -> None:
    await session.execute(
        delete(Follow).where(Follow.follower_id == follower_id, Follow.followed_id == followed_id)
    )


async def is_following(
    session: AsyncSession, follower_id: uuid.UUID, followed_id: uuid.UUID
) -> bool:
    return await session.get(Follow, (follower_id, followed_id)) is not None


async def count_followers_and_following(
    session: AsyncSession, user_id: uuid.UUID
) -> tuple[int, int]:
    followers = select(func.count()).where(Follow.followed_id == user_id).scalar_subquery()
    following = select(func.count()).where(Follow.follower_id == user_id).scalar_subquery()
    row = (await session.execute(select(followers, following))).one()
    return row[0], row[1]


async def follower_batch(
    session: AsyncSession,
    followed_id: uuid.UUID,
    *,
    subscribed_before: datetime,
    after: uuid.UUID | None,
    size: int,
) -> list[tuple[uuid.UUID, str]]:
    """Active followers in ID order, so that sending can resume where it stopped."""
    statement = (
        select(User.id, User.email)
        .join(Follow, Follow.follower_id == User.id)
        .where(
            Follow.followed_id == followed_id,
            Follow.created_at <= subscribed_before,
            User.status == UserStatus.ACTIVE,
        )
        .order_by(Follow.follower_id)
        .limit(size)
    )
    if after:
        statement = statement.where(Follow.follower_id > after)
    return [(user_id, email) for user_id, email in await session.execute(statement)]
