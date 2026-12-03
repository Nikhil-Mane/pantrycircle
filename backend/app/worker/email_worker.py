"""Background loop that runs queued jobs (email, chat checks) and removes expired data."""

import asyncio
import contextlib
import logging
import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.config import Settings
from app.core.rate_limit import RateLimitCounter
from app.integrations.email import EmailSender
from app.integrations.moderation import ContentModerator
from app.modules.auth import sessions
from app.modules.chat import moderation as chat_moderation
from app.modules.moderation import accounts as moderation_accounts
from app.modules.notifications import repository
from app.modules.notifications.models import JobStatus, OutboxJob
from app.modules.notifications.templates import Template, render
from app.modules.subscriptions import service as subscriptions_service

logger = logging.getLogger(__name__)

LEASE = timedelta(seconds=60)
MAX_ATTEMPTS = 5
BASE_RETRY_DELAY = timedelta(seconds=30)
CLEANUP_INTERVAL = timedelta(hours=1)
REACTIVATION_INTERVAL = timedelta(minutes=1)


class EmailWorker:
    def __init__(
        self,
        session_factory: async_sessionmaker[AsyncSession],
        sender: EmailSender,
        *,
        poll_seconds: float,
        settings: Settings,
        moderator: ContentModerator,
    ) -> None:
        self._session_factory = session_factory
        self._sender = sender
        self._poll_seconds = poll_seconds
        self._settings = settings
        self._moderator = moderator
        self._stopping = asyncio.Event()
        self._next_cleanup = datetime.now(UTC)
        self._next_reactivation = datetime.now(UTC)

    def stop(self) -> None:
        self._stopping.set()

    async def run(self) -> None:
        failing = False
        while not self._stopping.is_set():
            try:
                await self._clean_up_if_due()
                await self._end_finished_suspensions()
                processed = await self.process_one()
                failing = False
                if processed:
                    continue
            except Exception:
                # For example, the database is down. The loop must survive and try again.
                # The full error is logged once per outage, to avoid flooding the logs.
                if not failing:
                    logger.exception("Email worker cycle failed; it will keep trying")
                failing = True
            with contextlib.suppress(TimeoutError):
                await asyncio.wait_for(self._stopping.wait(), self._poll_seconds)

    async def process_one(self) -> bool:
        # Commit the lease before sending, so no database lock is held during network calls.
        async with self._session_factory.begin() as session:
            job = await repository.claim_next_job(session, lease=LEASE)
        if job is None:
            return False

        if job.template == Template.CHAT_CHECK:
            await self._check_chat_message(job)
            return True
        if job.template == Template.NEW_RECIPE_FANOUT:
            await self._expand_announcement(job.id, job.attempts)
            return True

        try:
            subject, body = render(Template(job.template), job.context)
            await self._sender.send(recipient=job.recipient, subject=subject, body=body)
        except Exception as error:
            await self._record_failure(job.id, job.attempts, type(error).__name__)
        else:
            await self._record_success(job.id)
        return True

    async def _check_chat_message(self, job: OutboxJob) -> None:
        try:
            await chat_moderation.check_delivered_message(
                self._session_factory,
                self._settings,
                self._moderator,
                uuid.UUID(job.context["message_id"]),
                last_attempt=job.attempts >= MAX_ATTEMPTS,
            )
        except Exception as error:
            await self._record_failure(job.id, job.attempts, type(error).__name__)
        else:
            await self._record_success(job.id)

    async def _expand_announcement(self, job_id: int, attempts: int) -> None:
        try:
            # The batch of emails and the new position are saved together.
            async with self._session_factory.begin() as session:
                job = await session.get_one(OutboxJob, job_id)
                done = await subscriptions_service.expand_announcement(
                    session, job, base_url=self._settings.public_base_url
                )
                job.locked_until = None
                if done:
                    job.status = JobStatus.SENT
                    job.context = {}
                else:
                    # Progress was made, so earlier failures no longer count.
                    job.attempts = 0
        except Exception as error:
            await self._record_failure(job_id, attempts, type(error).__name__)

    async def _record_success(self, job_id: int) -> None:
        async with self._session_factory.begin() as session:
            job = await session.get_one(OutboxJob, job_id)
            job.status = JobStatus.SENT
            job.context = {}
            job.locked_until = None

    async def _record_failure(self, job_id: int, attempts: int, error_name: str) -> None:
        # Only the error type is stored, because messages can contain addresses.
        logger.warning("Email job %s failed on attempt %s: %s", job_id, attempts, error_name)
        async with self._session_factory.begin() as session:
            job = await session.get_one(OutboxJob, job_id)
            job.last_error = error_name
            job.locked_until = None
            if attempts >= MAX_ATTEMPTS:
                job.status = JobStatus.FAILED
            else:
                job.run_after = datetime.now(UTC) + BASE_RETRY_DELAY * 2 ** (attempts - 1)

    async def _end_finished_suspensions(self) -> None:
        if datetime.now(UTC) < self._next_reactivation:
            return
        async with self._session_factory.begin() as session:
            await moderation_accounts.reactivate_expired(session)
        self._next_reactivation = datetime.now(UTC) + REACTIVATION_INTERVAL

    async def _clean_up_if_due(self) -> None:
        now = datetime.now(UTC)
        if now < self._next_cleanup:
            return
        async with self._session_factory.begin() as session:
            await sessions.delete_expired(session)
            await session.execute(
                delete(RateLimitCounter).where(
                    RateLimitCounter.window_start < now - timedelta(days=1)
                )
            )
        self._next_cleanup = now + CLEANUP_INTERVAL
