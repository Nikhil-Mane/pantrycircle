import logging

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import ServiceUnavailableError
from app.modules.health import repository

logger = logging.getLogger(__name__)


async def check_readiness(session: AsyncSession) -> None:
    """Raise if the database cannot answer. Connection timeouts are set on the engine."""
    try:
        await repository.ping_database(session)
    # asyncpg raises OSError or TimeoutError when the server cannot be reached.
    except (SQLAlchemyError, OSError, TimeoutError) as error:
        logger.warning("Database readiness check failed: %s", type(error).__name__)
        raise ServiceUnavailableError() from error
