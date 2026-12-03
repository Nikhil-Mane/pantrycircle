"""Keeps this server's open WebSockets and passes database signals to them."""

import asyncio
import contextlib
import json
import logging
import ssl
import uuid
from collections import defaultdict

import asyncpg

from app.core.config import Settings
from app.modules.chat.events import CHANNEL, DISCONNECT_EVENT, MESSAGE_EVENT

logger = logging.getLogger(__name__)

LISTENER_NAME = "pantrycircle-chat-listener"
MAX_CONNECTIONS_PER_USER = 5
QUEUE_SIZE = 100
RECONNECT_SECONDS = 2.0
HEALTH_CHECK_SECONDS = 15.0
RESYNC = {"type": "resync"}
CLOSE = {"type": "close"}
# The server is stopping: browsers should reconnect, not treat this as signing out.
SHUTDOWN = {"type": "shutdown"}

Event = dict[str, str]


class ChatHub:
    """Each socket has its own queue, so a slow client never delays the others."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._queues: dict[uuid.UUID, set[asyncio.Queue[Event]]] = defaultdict(set)
        self._stopping = asyncio.Event()

    def connect(self, user_id: uuid.UUID) -> asyncio.Queue[Event] | None:
        if len(self._queues[user_id]) >= MAX_CONNECTIONS_PER_USER:
            return None
        queue: asyncio.Queue[Event] = asyncio.Queue(maxsize=QUEUE_SIZE)
        self._queues[user_id].add(queue)
        return queue

    def disconnect(self, user_id: uuid.UUID, queue: asyncio.Queue[Event]) -> None:
        self._queues[user_id].discard(queue)
        if not self._queues[user_id]:
            del self._queues[user_id]

    def _put(self, queue: asyncio.Queue[Event], event: Event) -> None:
        if queue.full():
            # The client is far behind. One "fetch everything" replaces the backlog.
            while not queue.empty():
                queue.get_nowait()
            event = event if event in (CLOSE, SHUTDOWN) else RESYNC
        queue.put_nowait(event)

    def _dispatch(self, *args: object) -> None:
        """Called by asyncpg with (connection, process id, channel, payload)."""
        try:
            payload = json.loads(str(args[-1]))
            users = [uuid.UUID(user_id) for user_id in payload["users"]]
            if payload["type"] == DISCONNECT_EVENT:
                event = CLOSE
            else:
                event = {"type": MESSAGE_EVENT, "conversation_id": payload["conversation_id"]}
        except (ValueError, KeyError, TypeError):
            logger.warning("Ignored a malformed chat signal")
            return
        for user_id in users:
            for queue in self._queues.get(user_id, ()):
                self._put(queue, event)

    def _tell_everyone(self, event: Event) -> None:
        for queues in self._queues.values():
            for queue in queues:
                self._put(queue, event)

    async def _open_listener(self) -> asyncpg.Connection:
        settings = self._settings
        # A dedicated connection: LISTEN does not work through a shared pool.
        connection = await asyncpg.connect(
            host=settings.db_host,
            port=settings.db_port,
            user=settings.db_user,
            password=settings.db_password.get_secret_value(),
            database=settings.db_name,
            ssl=ssl.create_default_context() if settings.db_ssl else False,
            timeout=settings.db_timeout_seconds,
            # Makes this connection easy to find in database monitoring.
            server_settings={"application_name": LISTENER_NAME},
        )
        await connection.add_listener(CHANNEL, self._dispatch)
        return connection

    async def run(self) -> None:
        """Listen until stopped, reconnecting after any failure."""
        failing = False
        while not self._stopping.is_set():
            connection = None
            try:
                connection = await self._open_listener()
                failing = False
                # Signals may have been missed while not listening.
                self._tell_everyone(RESYNC)
                while not self._stopping.is_set():
                    with contextlib.suppress(TimeoutError):
                        await asyncio.wait_for(self._stopping.wait(), HEALTH_CHECK_SECONDS)
                    await connection.execute("SELECT 1", timeout=5)
            except (OSError, TimeoutError, asyncpg.PostgresError, asyncpg.InterfaceError) as error:
                if not failing:
                    logger.warning("Chat listener lost the database: %s", type(error).__name__)
                failing = True
                with contextlib.suppress(TimeoutError):
                    await asyncio.wait_for(self._stopping.wait(), RECONNECT_SECONDS)
            finally:
                if connection:
                    connection.terminate()

    def stop(self) -> None:
        self._stopping.set()
        self._tell_everyone(SHUTDOWN)
