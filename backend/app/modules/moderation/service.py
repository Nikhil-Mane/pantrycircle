"""Recording moderation decisions and giving warnings."""

import hashlib
import uuid
from dataclasses import dataclass

from sqlalchemy import func, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.errors import BadRequestError
from app.integrations.moderation import Decision, Verdict
from app.modules.moderation import accounts
from app.modules.moderation.models import ContentType, ContentWarning, ItemStatus, ModerationItem
from app.modules.notifications.service import UniqueEmail, enqueue_unique
from app.modules.notifications.templates import Template
from app.modules.users.models import User, UserStatus

EXCERPT_LENGTH = 1000


class ContentBlockedError(BadRequestError):
    code = "content_blocked"
    message = "This was blocked by our content rules."


@dataclass(frozen=True)
class Content:
    """What was checked. "source" identifies this exact content, so retries match."""

    type: ContentType
    id: uuid.UUID
    author_id: uuid.UUID
    excerpt: str
    source: str | bytes
    version: int | None = None
    pending_value: str | None = None


def _dedupe_key(content: Content) -> str:
    source = content.source.encode() if isinstance(content.source, str) else content.source
    return f"{content.type}:{hashlib.sha256(source).hexdigest()}"


async def record(session: AsyncSession, content: Content, verdict: Verdict) -> uuid.UUID | None:
    """Store a blocked or held item. Return None if this exact content was stored before."""
    status = ItemStatus.BLOCKED if verdict.decision == Decision.BLOCK else ItemStatus.PENDING
    statement = (
        insert(ModerationItem)
        .values(
            id=uuid.uuid4(),
            author_id=content.author_id,
            content_type=content.type,
            content_id=str(content.id),
            content_version=content.version,
            excerpt=content.excerpt[:EXCERPT_LENGTH],
            pending_value=content.pending_value,
            reason=verdict.reason[:60],
            provider=verdict.provider,
            status=status,
            dedupe_key=_dedupe_key(content),
        )
        .on_conflict_do_nothing(index_elements=["author_id", "dedupe_key"])
        .returning(ModerationItem.id)
    )
    return await session.scalar(statement)


async def hold(session: AsyncSession, content: Content, verdict: Verdict) -> None:
    """Queue content for a person. A newer version replaces an older one still waiting."""
    await supersede_pending(session, content.type, content.id)
    if await record(session, content, verdict) is None:
        # The same content was seen before: reopen that item instead.
        await session.execute(
            update(ModerationItem)
            .where(
                ModerationItem.author_id == content.author_id,
                ModerationItem.dedupe_key == _dedupe_key(content),
                ModerationItem.status != ItemStatus.BLOCKED,
            )
            .values(
                status=ItemStatus.PENDING,
                content_id=str(content.id),
                content_version=content.version,
                pending_value=content.pending_value,
                resolved_at=None,
                resolved_by=None,
            )
        )


async def supersede_pending(
    session: AsyncSession, content_type: ContentType, content_id: uuid.UUID
) -> None:
    await session.execute(
        update(ModerationItem)
        .where(
            ModerationItem.content_type == content_type,
            ModerationItem.content_id == str(content_id),
            ModerationItem.status == ItemStatus.PENDING,
        )
        .values(status=ItemStatus.SUPERSEDED, resolved_at=func.now())
    )


async def pending_values(
    session: AsyncSession, content_type: ContentType, content_id: uuid.UUID
) -> list[str]:
    statement = select(ModerationItem.pending_value).where(
        ModerationItem.content_type == content_type,
        ModerationItem.content_id == str(content_id),
        ModerationItem.status == ItemStatus.PENDING,
        ModerationItem.pending_value.is_not(None),
    )
    return [value for value in await session.scalars(statement) if value]


async def active_warning_count(session: AsyncSession, user_id: uuid.UUID) -> int:
    statement = select(func.count()).where(
        ContentWarning.user_id == user_id, ContentWarning.revoked_at.is_(None)
    )
    return await session.scalar(statement) or 0


async def warn(
    session: AsyncSession,
    settings: Settings,
    *,
    user_id: uuid.UUID,
    item_id: uuid.UUID,
    reason: str,
) -> None:
    """One warning and one email per blocked item. Enough warnings suspend the account."""
    # Parallel warnings count one after another. "key_share" (FOR NO KEY UPDATE) matters:
    # each request already holds a weak lock on this user through the item it inserted,
    # and a full FOR UPDATE would make them deadlock.
    user = await session.scalar(
        select(User)
        .where(User.id == user_id)
        .with_for_update(key_share=True)
        .execution_options(populate_existing=True)
    )
    if user is None:
        return
    added = await session.scalar(
        insert(ContentWarning)
        .values(id=uuid.uuid4(), user_id=user_id, item_id=item_id, reason=reason[:60])
        .on_conflict_do_nothing(index_elements=["item_id"])
        .returning(ContentWarning.id)
    )
    if added is None:
        return
    count = await active_warning_count(session, user_id)
    accounts.audit(session, "warned", user_id, detail={"count": str(count)})
    await enqueue_unique(
        session,
        Template.WARNING,
        [
            UniqueEmail(
                recipient=user.email,
                dedupe_key=f"warning:{item_id.hex}",
                context={"count": str(count), "limit": str(settings.warnings_before_suspension)},
            )
        ],
    )
    reached_limit = count >= settings.warnings_before_suspension
    # Administrators are never suspended automatically.
    if reached_limit and user.status == UserStatus.ACTIVE and not user.is_admin:
        await accounts.suspend(session, settings, user)


async def enforce(
    session: AsyncSession, settings: Settings, content: Content, verdict: Verdict
) -> None:
    """Stop blocked content: store the evidence and warning, then raise.

    Commits first, so the warning is kept even though the request fails.
    """
    if verdict.decision != Decision.BLOCK:
        return
    item_id = await record(session, content, verdict)
    if item_id:
        await warn(
            session, settings, user_id=content.author_id, item_id=item_id, reason=verdict.reason
        )
    await session.commit()
    raise ContentBlockedError()
