"""Password login, and the emailed code for two-factor login."""

import hmac
import uuid
from dataclasses import dataclass
from datetime import timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.errors import BadRequestError
from app.core.rate_limit import RateLimiter
from app.core.security import hash_code, new_numeric_code, verify_password
from app.modules.auth import repository
from app.modules.auth.clock import now
from app.modules.auth.email_links import EMAIL_WINDOW, EMAILS_PER_ADDRESS
from app.modules.auth.errors import (
    AccountSuspendedError,
    AdminNeedsTwoFactorError,
    EmailNotVerifiedError,
    InvalidCodeError,
    InvalidCredentialsError,
)
from app.modules.auth.models import OneTimeToken, TokenPurpose
from app.modules.auth.schemas import LoginRequest
from app.modules.auth.sessions import Credentials, start_session
from app.modules.moderation import accounts
from app.modules.notifications.models import JobPriority
from app.modules.notifications.service import enqueue_email
from app.modules.notifications.templates import Template
from app.modules.users import service as users_service
from app.modules.users.identifiers import normalise_identifier
from app.modules.users.models import User, UserStatus

CODE_LIFETIME = timedelta(minutes=10)
MAX_CODE_ATTEMPTS = 5

LOGIN_WINDOW = timedelta(minutes=15)
LOGIN_LIMIT_PER_ACCOUNT_AND_SOURCE = 5
LOGIN_LIMIT_PER_SOURCE = 30
# Deliberately high, so a stranger cannot easily lock someone out of their account.
LOGIN_LIMIT_PER_ACCOUNT = 50


@dataclass(frozen=True)
class CodeChallenge:
    challenge_id: uuid.UUID


async def login(
    session: AsyncSession,
    settings: Settings,
    limiter: RateLimiter,
    data: LoginRequest,
    client_ip: str,
) -> Credentials | CodeChallenge:
    identifier = normalise_identifier(data.identifier)
    pair_key = f"login:{identifier}:{client_ip}"
    # Counted before checking the password, so parallel guesses cannot slip past the limit.
    await limiter.hit(
        f"login-source:{client_ip}", limit=LOGIN_LIMIT_PER_SOURCE, window=LOGIN_WINDOW
    )
    await limiter.hit(pair_key, limit=LOGIN_LIMIT_PER_ACCOUNT_AND_SOURCE, window=LOGIN_WINDOW)

    user = await users_service.find_by_identifier(session, identifier)
    # Keyed by account, so switching between username, email and phone does not help.
    await limiter.hit(
        f"login-account:{user.id if user else identifier}",
        limit=LOGIN_LIMIT_PER_ACCOUNT,
        window=LOGIN_WINDOW,
    )
    # Password hashing is slow and queued, so the database connection is released first.
    await session.commit()
    if not await verify_password(user.password_hash if user else None, data.password):
        raise InvalidCredentialsError()
    assert user is not None  # noqa: S101 - a password can only match an existing user
    await limiter.reset(pair_key)

    # Reported only after a correct password, so it does not reveal accounts to strangers.
    if user.status == UserStatus.PENDING:
        raise EmailNotVerifiedError()
    if user.status == UserStatus.SUSPENDED:
        if not accounts.suspension_has_ended(user):
            raise AccountSuspendedError()
        await accounts.reactivate(session, user)

    if user.two_factor_enabled:
        return await _start_code_challenge(
            session, settings, limiter, user, remember_device=data.remember_device
        )

    credentials = start_session(session, settings, user, remember_device=data.remember_device)
    await session.commit()
    return credentials


async def _start_code_challenge(
    session: AsyncSession,
    settings: Settings,
    limiter: RateLimiter,
    user: User,
    *,
    remember_device: bool,
) -> CodeChallenge:
    await limiter.hit(f"login-code:{user.id}", limit=EMAILS_PER_ADDRESS, window=EMAIL_WINDOW)
    await repository.invalidate_tokens(session, user.id, TokenPurpose.LOGIN_CODE)
    code = new_numeric_code()
    challenge = OneTimeToken(
        id=uuid.uuid4(),
        user_id=user.id,
        purpose=TokenPurpose.LOGIN_CODE,
        token_hash=hash_code(code, settings.secret_key.get_secret_value()),
        remember_device=remember_device,
        expires_at=now() + CODE_LIFETIME,
    )
    session.add(challenge)
    enqueue_email(
        session,
        recipient=user.email,
        template=Template.LOGIN_CODE,
        context={"code": code},
        priority=JobPriority.SECURITY,
    )
    await session.commit()
    return CodeChallenge(challenge.id)


async def verify_login_code(
    session: AsyncSession,
    settings: Settings,
    limiter: RateLimiter,
    challenge_id: uuid.UUID,
    code: str,
    client_ip: str,
) -> Credentials:
    await limiter.hit(f"code-source:{client_ip}", limit=30, window=LOGIN_WINDOW)
    # The row lock makes parallel guesses wait, so each one is counted.
    challenge = await repository.lock_login_challenge(session, challenge_id)
    if challenge is None or challenge.attempts >= MAX_CODE_ATTEMPTS:
        raise InvalidCodeError()
    challenge.attempts += 1

    expected = hash_code(code, settings.secret_key.get_secret_value())
    if not hmac.compare_digest(challenge.token_hash, expected):
        await session.commit()
        raise InvalidCodeError()

    challenge.used_at = now()
    user = await users_service.get_by_id(session, challenge.user_id)
    if user is None or user.status != UserStatus.ACTIVE:
        raise InvalidCodeError()
    credentials = start_session(session, settings, user, remember_device=challenge.remember_device)
    await session.commit()
    return credentials


async def set_two_factor(
    session: AsyncSession, limiter: RateLimiter, user: User, *, enabled: bool, password: str
) -> User:
    """Needs the password again, so an open session alone cannot change this setting."""
    if user.is_admin and not enabled:
        raise AdminNeedsTwoFactorError()
    await limiter.hit(f"two-factor:{user.id}", limit=5, window=LOGIN_WINDOW)
    if not await verify_password(user.password_hash, password):
        raise BadRequestError(
            "The password is not correct.",
            errors=[{"field": "password", "message": "Not correct."}],
        )
    user.two_factor_enabled = enabled
    await session.commit()
    return user
