from datetime import timedelta

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.notifications.models import JobStatus, OutboxJob


async def claim_next_job(session: AsyncSession, *, lease: timedelta) -> OutboxJob | None:
    """Lock one due job. SKIP LOCKED lets several workers run without taking the same job."""
    statement = (
        select(OutboxJob)
        .where(
            OutboxJob.status == JobStatus.PENDING,
            OutboxJob.run_after <= func.now(),
            or_(OutboxJob.locked_until.is_(None), OutboxJob.locked_until < func.now()),
        )
        .order_by(OutboxJob.priority, OutboxJob.run_after, OutboxJob.id)
        .limit(1)
        .with_for_update(skip_locked=True)
    )
    job = (await session.execute(statement)).scalar_one_or_none()
    if job:
        job.locked_until = func.now() + lease
        job.attempts += 1
    return job
