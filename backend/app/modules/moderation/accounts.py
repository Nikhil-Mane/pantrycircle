"""Temporary suspension and its reversal."""

import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.modules.auth import repository as auth_repository
from app.modules.auth.models import TokenPurpose
from app.modules.chat import events as chat_events
from app.modules.moderation.models import AuditEntry
from app.modules.moderation.totals import recalculate_totals, recipes_touched_by
from app.modules.notifications.models import JobPriority
from app.modules.notifications.service import enqueue_email
from app.modules.notifications.templates import Template
from app.modules.users.models import User, UserStatus


def audit(
    session: AsyncSession,
    action: str,
    subject_id: uuid.UUID,
    *,
    actor_id: uuid.UUID | None = None,
    detail: dict[str, str] | None = None,
) -> None:
    session.add(
        AuditEntry(
            actor_id=actor_id, action=action, subject_id=str(subject_id), detail=detail or {}
        )
    )


async def suspend(session: AsyncSession, settings: Settings, user: User) -> None:
    """Hides the person's content and ends every login. Nothing is deleted."""
    user.status = UserStatus.SUSPENDED
    user.suspended_until = datetime.now(UTC) + timedelta(days=settings.suspension_days)
    await auth_repository.delete_all_logins(session, user.id)
    await auth_repository.invalidate_tokens(session, user.id, TokenPurpose.LOGIN_CODE)
    # Closes open chat connections as soon as this transaction commits.
    await chat_events.disconnect_user(session, user.id)
    await session.flush()
    await recalculate_totals(session, await recipes_touched_by(session, user.id))
    audit(session, "suspended", user.id, detail={"until": user.suspended_until.isoformat()})
    enqueue_email(
        session,
        recipient=user.email,
        template=Template.SUSPENDED,
        context={"until": user.suspended_until.strftime("%d %B %Y, %H:%M UTC")},
        priority=JobPriority.NORMAL,
    )


async def reactivate(
    session: AsyncSession, user: User, *, actor_id: uuid.UUID | None = None
) -> None:
    user.status = UserStatus.ACTIVE
    user.suspended_until = None
    await session.flush()
    await recalculate_totals(session, await recipes_touched_by(session, user.id))
    audit(session, "reactivated", user.id, actor_id=actor_id)


def suspension_has_ended(user: User) -> bool:
    return (
        user.status == UserStatus.SUSPENDED
        and user.suspended_until is not None
        and user.suspended_until <= datetime.now(UTC)
    )


async def reactivate_expired(session: AsyncSession) -> None:
    statement = (
        select(User)
        .where(User.status == UserStatus.SUSPENDED, User.suspended_until <= datetime.now(UTC))
        .with_for_update(skip_locked=True, key_share=True)
        .limit(100)
    )
    for user in await session.scalars(statement):
        await reactivate(session, user)
