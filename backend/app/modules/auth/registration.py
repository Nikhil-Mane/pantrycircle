"""Creating an account and confirming the email address."""

from datetime import timedelta

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.errors import ConflictError
from app.core.rate_limit import RateLimiter
from app.core.security import hash_password, hash_token, verify_password
from app.integrations.moderation import ContentModerator, Decision, Verdict
from app.integrations.storage import FileStorage
from app.modules.auth import repository
from app.modules.auth.email_links import limit_email_requests, send_link
from app.modules.auth.errors import (
    InvalidCredentialsError,
    InvalidTokenError,
    SignupNotAllowedError,
)
from app.modules.auth.models import TokenPurpose
from app.modules.auth.schemas import RegisterRequest
from app.modules.moderation import bans
from app.modules.moderation import service as moderation_service
from app.modules.moderation.models import ContentType
from app.modules.moderation.service import Content, ContentBlockedError
from app.modules.notifications.templates import Template
from app.modules.users import avatar
from app.modules.users import service as users_service
from app.modules.users.models import User, UserStatus

VERIFY_LIFETIME = timedelta(hours=24)
SIGNUP_PICTURES_PER_HOUR = 10


async def _send_verification(session: AsyncSession, settings: Settings, user: User) -> None:
    await send_link(
        session,
        settings,
        user,
        purpose=TokenPurpose.VERIFY_EMAIL,
        template=Template.VERIFY_EMAIL,
        path="verify-email",
        lifetime=VERIFY_LIFETIME,
    )


async def _check_new_account_text(moderator: ContentModerator, data: RegisterRequest) -> Verdict:
    """Names must pass now. A doubtful bio can wait for review. No warning: no account yet."""
    names = await moderator.check_text(f"{data.username} {data.first_name} {data.last_name}")
    if not names.allowed:
        raise ContentBlockedError(errors=[{"field": "first_name", "message": "Not accepted."}])
    bio = await moderator.check_text(data.bio) if data.bio else Verdict(Decision.ALLOW)
    if bio.decision == Decision.BLOCK:
        raise ContentBlockedError(errors=[{"field": "bio", "message": "Not accepted."}])
    return bio


async def register(
    session: AsyncSession,
    settings: Settings,
    limiter: RateLimiter,
    moderator: ContentModerator,
    data: RegisterRequest,
    client_ip: str,
) -> None:
    await limiter.hit(
        f"signup:{client_ip}", limit=settings.signup_limit_per_hour, window=timedelta(hours=1)
    )
    users_service.check_minimum_age(data.age, settings.minimum_age)
    bio_verdict = await _check_new_account_text(moderator, data)
    password_hash = await hash_password(data.password)
    if await bans.is_banned(
        session, settings.secret_key.get_secret_value(), email=data.email, phone=data.phone
    ):
        raise SignupNotAllowedError()
    await users_service.ensure_available(
        session, username=data.username, email=data.email, phone=data.phone
    )

    user = User(
        # A bio that needs review is added only after approval.
        **data.model_dump(exclude={"password", "bio"}),
        bio=data.bio if bio_verdict.allowed else "",
        password_hash=password_hash,
        status=UserStatus.PENDING,
    )
    session.add(user)
    try:
        await session.flush()
        if not bio_verdict.allowed:
            await moderation_service.hold(
                session,
                Content(
                    type=ContentType.BIO,
                    id=user.id,
                    author_id=user.id,
                    excerpt=data.bio,
                    source=data.bio,
                    pending_value=data.bio,
                ),
                bio_verdict,
            )
        await _send_verification(session, settings, user)
        await session.commit()
    except IntegrityError as error:
        # Someone else took one of the values between the check and the insert.
        await session.rollback()
        raise ConflictError("Some details are already in use.") from error


async def resend_verification(
    session: AsyncSession, settings: Settings, limiter: RateLimiter, email: str, client_ip: str
) -> None:
    """Gives the same result whether or not the account exists."""
    await limit_email_requests(limiter, "resend", email, client_ip)
    user = await users_service.find_by_email(session, email)
    if user and user.status == UserStatus.PENDING:
        await _send_verification(session, settings, user)
        await session.commit()


async def verify_email(session: AsyncSession, token: str) -> None:
    user_id = await repository.consume_link_token(
        session, hash_token(token), TokenPurpose.VERIFY_EMAIL
    )
    user = await users_service.get_by_id(session, user_id) if user_id else None
    if user is None:
        raise InvalidTokenError()
    # Only a new account is activated, so an old link cannot end a suspension.
    if user.status == UserStatus.PENDING:
        user.status = UserStatus.ACTIVE
    await session.commit()


async def add_signup_picture(
    session: AsyncSession,
    settings: Settings,
    limiter: RateLimiter,
    moderator: ContentModerator,
    storage: FileStorage,
    *,
    username: str,
    password: str,
    data: bytes,
    client_ip: str,
) -> None:
    """The optional picture chosen on the sign-up form.

    Nobody is logged in yet, so the new password proves who is asking. This works only
    until the email address is confirmed; later changes need a login.
    """
    await limiter.hit(
        f"signup-picture:{client_ip}", limit=SIGNUP_PICTURES_PER_HOUR, window=timedelta(hours=1)
    )
    user = await users_service.find_by_identifier(session, username.strip().lower())
    # Password hashing is slow and queued, so the database connection is released first.
    await session.commit()
    matches = await verify_password(user.password_hash if user else None, password)
    if user is None or not matches or user.status != UserStatus.PENDING:
        raise InvalidCredentialsError()
    # A refused picture gives no warning: the account is not active yet.
    await avatar.replace_avatar(session, settings, moderator, storage, user, data, warn=False)
