"""Single-use links sent by email, and the limits on asking for them."""

from datetime import timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.rate_limit import RateLimiter
from app.core.security import hash_token, new_token
from app.modules.auth import repository
from app.modules.auth.clock import now
from app.modules.auth.models import OneTimeToken, TokenPurpose
from app.modules.notifications.models import JobPriority
from app.modules.notifications.service import enqueue_email
from app.modules.notifications.templates import Template
from app.modules.users.models import User

EMAIL_WINDOW = timedelta(minutes=15)
EMAILS_PER_ADDRESS = 3
EMAIL_REQUESTS_PER_SOURCE = 20


def _email_link(settings: Settings, path: str, token: str) -> str:
    # The token sits after "#", so it is not sent to servers or written to access logs.
    return f"{settings.public_base_url.rstrip('/')}/{path}#token={token}"


async def send_link(
    session: AsyncSession,
    settings: Settings,
    user: User,
    *,
    purpose: TokenPurpose,
    template: Template,
    path: str,
    lifetime: timedelta,
) -> None:
    """Replace earlier links of the same kind and queue the email in the same transaction."""
    await repository.invalidate_tokens(session, user.id, purpose)
    token = new_token()
    session.add(
        OneTimeToken(
            user_id=user.id,
            purpose=purpose,
            token_hash=hash_token(token),
            expires_at=now() + lifetime,
        )
    )
    enqueue_email(
        session,
        recipient=user.email,
        template=template,
        context={"link": _email_link(settings, path, token)},
        priority=JobPriority.SECURITY,
    )


async def limit_email_requests(limiter: RateLimiter, kind: str, email: str, ip: str) -> None:
    await limiter.hit(f"{kind}-source:{ip}", limit=EMAIL_REQUESTS_PER_SOURCE, window=EMAIL_WINDOW)
    await limiter.hit(f"{kind}:{email}", limit=EMAILS_PER_ADDRESS, window=EMAIL_WINDOW)
