"""Choosing a new password through an emailed link."""

from datetime import timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.rate_limit import RateLimiter
from app.core.security import hash_password, hash_token
from app.modules.auth import repository
from app.modules.auth.email_links import limit_email_requests, send_link
from app.modules.auth.errors import InvalidTokenError
from app.modules.auth.models import TokenPurpose
from app.modules.notifications.templates import Template
from app.modules.users import service as users_service
from app.modules.users.models import UserStatus

RESET_LIFETIME = timedelta(minutes=30)


async def request_password_reset(
    session: AsyncSession, settings: Settings, limiter: RateLimiter, email: str, client_ip: str
) -> None:
    """Gives the same result whether or not the account exists."""
    await limit_email_requests(limiter, "reset", email, client_ip)
    user = await users_service.find_by_email(session, email)
    if user:
        await send_link(
            session,
            settings,
            user,
            purpose=TokenPurpose.RESET_PASSWORD,
            template=Template.RESET_PASSWORD,
            path="reset-password",
            lifetime=RESET_LIFETIME,
        )
        await session.commit()


async def reset_password(session: AsyncSession, token: str, new_password: str) -> None:
    password_hash = await hash_password(new_password)
    user_id = await repository.consume_link_token(
        session, hash_token(token), TokenPurpose.RESET_PASSWORD
    )
    user = await users_service.get_by_id(session, user_id) if user_id else None
    if user is None:
        raise InvalidTokenError()

    user.password_hash = password_hash
    # Using the emailed link also proves that the person controls the address. It must
    # never end a suspension.
    if user.status == UserStatus.PENDING:
        user.status = UserStatus.ACTIVE
    await repository.delete_all_logins(session, user.id)
    for purpose in (TokenPurpose.LOGIN_CODE, TokenPurpose.VERIFY_EMAIL):
        await repository.invalidate_tokens(session, user.id, purpose)
    await session.commit()
