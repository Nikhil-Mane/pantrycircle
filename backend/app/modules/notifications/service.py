from dataclasses import dataclass

from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.notifications.models import JobPriority, JobStatus, OutboxJob
from app.modules.notifications.templates import Template


def enqueue_email(
    session: AsyncSession,
    *,
    recipient: str,
    template: Template,
    context: dict[str, str],
    priority: int = JobPriority.NORMAL,
) -> None:
    """Add the job to the caller's transaction. The worker sends it after the commit."""
    session.add(
        OutboxJob(recipient=recipient, template=template, context=context, priority=priority)
    )


@dataclass(frozen=True)
class UniqueEmail:
    recipient: str
    dedupe_key: str
    context: dict[str, str]


async def enqueue_unique(
    session: AsyncSession,
    template: Template,
    emails: list[UniqueEmail],
    *,
    priority: int = JobPriority.NORMAL,
) -> None:
    """Like enqueue_email, but silently skips any key that was already queued."""
    if not emails:
        return
    rows = [
        {
            "recipient": email.recipient,
            "template": template.value,
            "context": email.context,
            "priority": priority,
            "dedupe_key": email.dedupe_key,
            "status": JobStatus.PENDING.value,
            "attempts": 0,
        }
        for email in emails
    ]
    await session.execute(
        insert(OutboxJob).values(rows).on_conflict_do_nothing(index_elements=["dedupe_key"])
    )
