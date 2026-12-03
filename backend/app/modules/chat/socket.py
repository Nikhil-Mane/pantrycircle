"""The WebSocket for live updates. It only tells the browser what to fetch.

Messages are sent through the ordinary HTTP API, which applies CSRF protection, rate
limits and moderation.
"""

import asyncio
import contextlib
import logging
from datetime import timedelta

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.core.errors import RateLimitedError
from app.core.rate_limit import RateLimiter
from app.modules.auth import sessions
from app.modules.auth.cookies import SESSION_COOKIE
from app.modules.chat.hub import CLOSE, SHUTDOWN, ChatHub, Event
from app.modules.users.models import User

logger = logging.getLogger(__name__)

router = APIRouter()

# How often an idle connection is checked and kept open.
HEARTBEAT_SECONDS = 15.0
# Application close codes. The browser reconnects except after "signed out".
CLOSE_SIGNED_OUT = 4401
CLOSE_NOT_ALLOWED = 4403
CLOSE_TOO_MANY = 4429
CLOSE_TRY_LATER = 1013
CLOSE_SERVER_RESTART = 1012


async def _signed_in_user(websocket: WebSocket) -> User | None:
    token = websocket.cookies.get(SESSION_COOKIE)
    if not token:
        return None
    async with websocket.app.state.session_factory() as session:
        return await sessions.authenticate(session, token)


async def _forward(websocket: WebSocket, queue: "asyncio.Queue[Event]") -> None:
    while True:
        try:
            event = await asyncio.wait_for(queue.get(), HEARTBEAT_SECONDS)
        except TimeoutError:
            event = {"type": "ping"}
        if event == SHUTDOWN:
            await websocket.close(CLOSE_SERVER_RESTART)
            return
        # Checked again before every send, so logout and suspension stop updates.
        if event == CLOSE or await _signed_in_user(websocket) is None:
            await websocket.close(CLOSE_SIGNED_OUT)
            return
        await websocket.send_json(event)


async def _wait_for_disconnect(websocket: WebSocket) -> None:
    """Clients send nothing useful. Reading is how a closed connection is noticed."""
    while (await websocket.receive())["type"] != "websocket.disconnect":
        pass


@router.websocket("/chat/ws")
async def chat_updates(websocket: WebSocket) -> None:
    settings = websocket.app.state.settings
    # Browsers always send Origin. Other sites must not open a socket with our cookie.
    if websocket.headers.get("origin") not in settings.allowed_origins:
        await websocket.close(CLOSE_NOT_ALLOWED)
        return
    await websocket.accept()
    user = await _signed_in_user(websocket)
    if user is None:
        await websocket.close(CLOSE_SIGNED_OUT)
        return

    limiter: RateLimiter = websocket.app.state.rate_limiter
    try:
        await limiter.hit(f"chat-connect:{user.id}", limit=30, window=timedelta(minutes=1))
    except RateLimitedError:
        await websocket.close(CLOSE_TOO_MANY)
        return
    hub: ChatHub = websocket.app.state.chat_hub
    queue = hub.connect(user.id)
    if queue is None:
        await websocket.close(CLOSE_TOO_MANY)
        return

    tasks = [
        asyncio.create_task(_forward(websocket, queue)),
        asyncio.create_task(_wait_for_disconnect(websocket)),
    ]
    try:
        # "ready" tells the browser to fetch anything it missed while disconnected.
        await websocket.send_json({"type": "ready"})
        done, _ = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
        for task in done:
            error = task.exception()
            if error and not isinstance(error, WebSocketDisconnect):
                logger.warning("Chat socket ended with %s", type(error).__name__)
                with contextlib.suppress(RuntimeError):
                    await websocket.close(CLOSE_TRY_LATER)
    except WebSocketDisconnect:
        pass
    finally:
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        hub.disconnect(user.id, queue)
