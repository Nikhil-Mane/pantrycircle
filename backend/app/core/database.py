"""Async database engine and per-request sessions."""

import ssl
from collections.abc import AsyncIterator
from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy import URL
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.core.config import Settings


def create_engine(
    settings: Settings, *, pool_size: int | None = None, max_overflow: int | None = None
) -> AsyncEngine:
    """Build a connection pool. No connection is opened until first use."""
    # URL.create escapes special characters in the password.
    url = URL.create(
        drivername="postgresql+asyncpg",
        username=settings.db_user,
        password=settings.db_password.get_secret_value(),
        host=settings.db_host,
        port=settings.db_port,
        database=settings.db_name,
    )
    connect_args: dict[str, object] = {
        "timeout": settings.db_timeout_seconds,
        "command_timeout": settings.db_timeout_seconds,
    }
    if settings.db_ssl:
        # The default context verifies both the certificate and the host name.
        connect_args["ssl"] = ssl.create_default_context()

    return create_async_engine(
        url,
        pool_size=pool_size if pool_size is not None else settings.db_pool_size,
        max_overflow=max_overflow if max_overflow is not None else settings.db_max_overflow,
        pool_timeout=settings.db_timeout_seconds,
        pool_pre_ping=True,
        connect_args=connect_args,
    )


async def get_session(request: Request) -> AsyncIterator[AsyncSession]:
    """Give each request its own session. Services decide when to commit."""
    session_factory: async_sessionmaker[AsyncSession] = request.app.state.session_factory
    async with session_factory() as session:
        yield session


SessionDep = Annotated[AsyncSession, Depends(get_session)]
