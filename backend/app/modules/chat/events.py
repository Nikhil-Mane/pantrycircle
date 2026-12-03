"""Live-update signals sent through PostgreSQL NOTIFY.

A signal is sent only if its transaction commits. It holds IDs only, never message text.
Signals can be missed, so they are only a hint to fetch from the database.
"""

import json
import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

CHANNEL = "chat_events"
MESSAGE_EVENT = "message"
DISCONNECT_EVENT = "disconnect"


async def _publish(session: AsyncSession, payload: dict[str, object]) -> None:
    await session.execute(select(func.pg_notify(CHANNEL, json.dumps(payload))))


async def conversation_changed(
    session: AsyncSession, conversation_id: uuid.UUID, user_ids: list[uuid.UUID]
) -> None:
    await _publish(
        session,
        {
            "type": MESSAGE_EVENT,
            "conversation_id": str(conversation_id),
            "users": [str(user_id) for user_id in user_ids],
        },
    )


async def disconnect_user(session: AsyncSession, user_id: uuid.UUID) -> None:
    """Close the user's open connections, for example when they are suspended."""
    await _publish(session, {"type": DISCONNECT_EVENT, "users": [str(user_id)]})
