"""Fixed-window rate limits stored in PostgreSQL, so every replica shares the same counters."""

import hashlib
from datetime import UTC, datetime, timedelta

from sqlalchemy import delete
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from sqlalchemy.orm import Mapped, mapped_column

from app.core.errors import RateLimitedError
from app.core.models import Base


class RateLimitCounter(Base):
    __tablename__ = "rate_limits"

    # Hashed, because keys can contain email addresses and IP addresses.
    key: Mapped[str] = mapped_column(primary_key=True)
    window_start: Mapped[datetime] = mapped_column(primary_key=True)
    hits: Mapped[int]


def _hash_key(key: str) -> str:
    return hashlib.sha256(key.encode()).hexdigest()


def _window_start(window: timedelta) -> datetime:
    seconds = int(window.total_seconds())
    now = int(datetime.now(UTC).timestamp())
    return datetime.fromtimestamp(now - now % seconds, tz=UTC)


class RateLimiter:
    """Uses its own transaction, so attempts still count when the request fails."""

    def __init__(self, session_factory: async_sessionmaker[AsyncSession]) -> None:
        self._session_factory = session_factory

    async def hit(self, key: str, *, limit: int, window: timedelta) -> None:
        start = _window_start(window)
        statement = (
            insert(RateLimitCounter)
            .values(key=_hash_key(key), window_start=start, hits=1)
            .on_conflict_do_update(
                index_elements=["key", "window_start"],
                set_={"hits": RateLimitCounter.hits + 1},
            )
            .returning(RateLimitCounter.hits)
        )
        async with self._session_factory.begin() as session:
            hits = (await session.execute(statement)).scalar_one()
        if hits > limit:
            retry_after = (start + window - datetime.now(UTC)).total_seconds()
            raise RateLimitedError(retry_after=max(1, int(retry_after)))

    async def reset(self, key: str) -> None:
        async with self._session_factory.begin() as session:
            await session.execute(
                delete(RateLimitCounter).where(RateLimitCounter.key == _hash_key(key))
            )
