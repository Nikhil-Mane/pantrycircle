import uuid

from sqlalchemy import delete, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.auth.models import DeviceToken, LoginSession, OneTimeToken, TokenPurpose
from app.modules.users.models import User, UserStatus


async def get_session_user(session: AsyncSession, token_hash: str) -> User | None:
    statement = (
        select(User)
        .join(LoginSession, LoginSession.user_id == User.id)
        .where(
            LoginSession.token_hash == token_hash,
            LoginSession.expires_at > func.now(),
            User.status == UserStatus.ACTIVE,
        )
    )
    return await session.scalar(statement)


async def lock_device_token(session: AsyncSession, token_hash: str) -> DeviceToken | None:
    statement = (
        select(DeviceToken)
        .where(DeviceToken.token_hash == token_hash, DeviceToken.expires_at > func.now())
        .with_for_update()
    )
    return await session.scalar(statement)


async def delete_session(session: AsyncSession, token_hash: str) -> None:
    await session.execute(delete(LoginSession).where(LoginSession.token_hash == token_hash))


async def delete_device_token(session: AsyncSession, token_hash: str) -> None:
    await session.execute(delete(DeviceToken).where(DeviceToken.token_hash == token_hash))


async def delete_all_logins(session: AsyncSession, user_id: uuid.UUID) -> None:
    await session.execute(delete(LoginSession).where(LoginSession.user_id == user_id))
    await session.execute(delete(DeviceToken).where(DeviceToken.user_id == user_id))


async def invalidate_tokens(
    session: AsyncSession, user_id: uuid.UUID, purpose: TokenPurpose
) -> None:
    await session.execute(
        update(OneTimeToken)
        .where(
            OneTimeToken.user_id == user_id,
            OneTimeToken.purpose == purpose,
            OneTimeToken.used_at.is_(None),
        )
        .values(used_at=func.now())
    )


async def consume_link_token(
    session: AsyncSession, token_hash: str, purpose: TokenPurpose
) -> uuid.UUID | None:
    """Mark the token used in one statement, so two requests cannot both succeed."""
    statement = (
        update(OneTimeToken)
        .where(
            OneTimeToken.token_hash == token_hash,
            OneTimeToken.purpose == purpose,
            OneTimeToken.used_at.is_(None),
            OneTimeToken.expires_at > func.now(),
        )
        .values(used_at=func.now())
        .returning(OneTimeToken.user_id)
    )
    return await session.scalar(statement)


async def lock_login_challenge(
    session: AsyncSession, challenge_id: uuid.UUID
) -> OneTimeToken | None:
    statement = (
        select(OneTimeToken)
        .where(
            OneTimeToken.id == challenge_id,
            OneTimeToken.purpose == TokenPurpose.LOGIN_CODE,
            OneTimeToken.used_at.is_(None),
            OneTimeToken.expires_at > func.now(),
        )
        .with_for_update()
    )
    return await session.scalar(statement)


async def delete_expired(session: AsyncSession) -> None:
    for model in (LoginSession, DeviceToken, OneTimeToken):
        await session.execute(delete(model).where(model.expires_at < func.now()))
