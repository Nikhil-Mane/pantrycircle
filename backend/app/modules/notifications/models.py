from datetime import datetime
from enum import StrEnum

from sqlalchemy import Index, String, func, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.models import Base, CreatedAtMixin


class JobStatus(StrEnum):
    PENDING = "pending"
    SENT = "sent"
    FAILED = "failed"


class JobPriority:
    """Lower numbers are sent first, so sign-in mail never waits behind bulk mail."""

    SECURITY = 0
    NORMAL = 10
    BULK = 20


class OutboxJob(CreatedAtMixin, Base):
    """Saved in the same transaction as the change that caused it, so no email is lost."""

    __tablename__ = "outbox_jobs"
    __table_args__ = (
        Index(
            "ix_outbox_jobs_due",
            "priority",
            "run_after",
            postgresql_where=text("status = 'pending'"),
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    recipient: Mapped[str] = mapped_column(String(254))
    template: Mapped[str] = mapped_column(String(50))
    # Cleared after sending, because it can hold single-use links and codes.
    context: Mapped[dict[str, str]] = mapped_column(JSONB)
    priority: Mapped[int]
    status: Mapped[str] = mapped_column(String(10), default=JobStatus.PENDING)
    attempts: Mapped[int] = mapped_column(default=0)
    run_after: Mapped[datetime] = mapped_column(server_default=func.now())
    locked_until: Mapped[datetime | None]
    last_error: Mapped[str | None] = mapped_column(String(200))
    # A second job with the same key is ignored, which prevents repeat emails.
    dedupe_key: Mapped[str | None] = mapped_column(String(150), unique=True)
