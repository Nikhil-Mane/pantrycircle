from datetime import datetime

from sqlalchemy import delete, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.users.models import User, UserStatus


async def get_by_email(session: AsyncSession, email: str) -> User | None:
    return await session.scalar(select(User).where(User.email == email))


async def get_by_phone(session: AsyncSession, phone: str) -> User | None:
    return await session.scalar(select(User).where(User.phone == phone))


async def get_by_username(session: AsyncSession, username: str) -> User | None:
    return await session.scalar(select(User).where(User.username == username))


async def find_matching(
    session: AsyncSession, *, username: str, email: str, phone: str
) -> list[User]:
    statement = select(User).where(
        or_(User.username == username, User.email == email, User.phone == phone)
    )
    return list(await session.scalars(statement))


async def delete_abandoned(
    session: AsyncSession, *, username: str, email: str, phone: str, created_before: datetime
) -> None:
    """Free names held by sign-ups that were never verified."""
    await session.execute(
        delete(User).where(
            or_(User.username == username, User.email == email, User.phone == phone),
            User.status == UserStatus.PENDING,
            User.created_at < created_before,
        )
    )
