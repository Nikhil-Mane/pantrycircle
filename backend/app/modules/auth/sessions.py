"""Login sessions and remembered devices."""

from dataclasses import dataclass
from datetime import timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.errors import UnauthorizedError
from app.core.security import hash_token, new_token
from app.modules.auth import repository
from app.modules.auth.clock import now
from app.modules.auth.models import DeviceToken, LoginSession
from app.modules.users import service as users_service
from app.modules.users.models import User, UserStatus


@dataclass(frozen=True)
class Credentials:
    """Raw tokens for cookies. Only their hashes are stored."""

    user: User
    session_token: str
    device_token: str | None = None


def start_session(
    session: AsyncSession, settings: Settings, user: User, *, remember_device: bool
) -> Credentials:
    session_token = new_token()
    session.add(
        LoginSession(
            user_id=user.id,
            token_hash=hash_token(session_token),
            expires_at=now() + timedelta(hours=settings.session_hours),
        )
    )
    device_token = None
    if remember_device:
        device_token = new_token()
        session.add(
            DeviceToken(
                user_id=user.id,
                token_hash=hash_token(device_token),
                expires_at=now() + timedelta(days=settings.remember_device_days),
            )
        )
    return Credentials(user, session_token, device_token)


async def authenticate(session: AsyncSession, session_token: str) -> User | None:
    return await repository.get_session_user(session, hash_token(session_token))


async def restore_session(
    session: AsyncSession, settings: Settings, device_token: str
) -> Credentials:
    """Start a new session for a remembered device and replace its token."""
    device = await repository.lock_device_token(session, hash_token(device_token))
    user = await users_service.get_by_id(session, device.user_id) if device else None
    if device is None or user is None or user.status != UserStatus.ACTIVE:
        raise UnauthorizedError()

    new_device_token = new_token()
    # The original expiry is kept, so a device cannot stay remembered for ever.
    device.token_hash = hash_token(new_device_token)
    credentials = start_session(session, settings, user, remember_device=False)
    await session.commit()
    return Credentials(user, credentials.session_token, new_device_token)


async def logout(
    session: AsyncSession, *, session_token: str | None, device_token: str | None
) -> None:
    if session_token:
        await repository.delete_session(session, hash_token(session_token))
    if device_token:
        await repository.delete_device_token(session, hash_token(device_token))
    await session.commit()


async def delete_expired(session: AsyncSession) -> None:
    await repository.delete_expired(session)
