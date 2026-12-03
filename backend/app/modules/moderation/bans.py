"""Remembering banned people without keeping their personal details."""

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import hash_code
from app.modules.moderation.models import BannedIdentity


def _hashes(secret_key: str, *values: str) -> list[str]:
    return [hash_code(f"banned:{value}", secret_key) for value in values]


async def is_banned(session: AsyncSession, secret_key: str, *, email: str, phone: str) -> bool:
    statement = select(BannedIdentity.identity_hash).where(
        BannedIdentity.identity_hash.in_(_hashes(secret_key, email, phone))
    )
    return await session.scalar(statement.limit(1)) is not None


def _username_key(username: str) -> str:
    # A prefix keeps usernames apart from the email and phone values.
    return f"username:{username.lower()}"


async def is_banned_username(session: AsyncSession, secret_key: str, username: str) -> bool:
    """Only used to tell administrators why an account is missing.

    It does not stop sign-up: that is decided by email and phone.
    """
    [identity_hash] = _hashes(secret_key, _username_key(username))
    return await session.get(BannedIdentity, identity_hash) is not None


async def remember(
    session: AsyncSession, secret_key: str, *, email: str, phone: str, username: str
) -> None:
    hashes = _hashes(secret_key, email, phone, _username_key(username))
    rows = [{"identity_hash": value} for value in hashes]
    await session.execute(insert(BannedIdentity).values(rows).on_conflict_do_nothing())
