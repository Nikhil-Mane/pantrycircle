"""Alembic setup. It uses the same database settings as the application."""

import asyncio

from alembic import context
from sqlalchemy import Connection

from app.core import rate_limit  # noqa: F401 - registers the table
from app.core.config import get_settings
from app.core.database import create_engine
from app.core.models import Base
from app.modules.auth import models as auth_models  # noqa: F401
from app.modules.chat import models as chat_models  # noqa: F401
from app.modules.moderation import models as moderation_models  # noqa: F401
from app.modules.notifications import models as notification_models  # noqa: F401
from app.modules.preferences import models as preference_models  # noqa: F401
from app.modules.recipes import models as recipe_models  # noqa: F401
from app.modules.social import models as social_models  # noqa: F401
from app.modules.subscriptions import models as subscription_models  # noqa: F401
from app.modules.users import models as user_models  # noqa: F401


def _run_migrations(connection: Connection) -> None:
    context.configure(connection=connection, target_metadata=Base.metadata)
    with context.begin_transaction():
        context.run_migrations()


async def run_migrations_online() -> None:
    engine = create_engine(get_settings())
    async with engine.connect() as connection:
        await connection.run_sync(_run_migrations)
    await engine.dispose()


asyncio.run(run_migrations_online())
