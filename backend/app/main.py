"""Application setup and lifespan."""

import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import APIRouter, FastAPI
from sqlalchemy.ext.asyncio import async_sessionmaker

from app.core.config import Settings, get_settings
from app.core.database import create_engine
from app.core.errors import register_error_handlers
from app.core.logging import configure_logging
from app.core.middleware import RequestContextMiddleware
from app.core.rate_limit import RateLimiter
from app.core.request_guards import BodySizeLimitMiddleware, CsrfMiddleware
from app.core.spa import mount_spa
from app.integrations.email import SmtpEmailSender
from app.integrations.moderation import RulesModerator, build_moderator
from app.integrations.storage import LocalFileStorage
from app.modules.admin.router import router as admin_router
from app.modules.auth.router import router as auth_router
from app.modules.chat.hub import ChatHub
from app.modules.chat.router import router as chat_router
from app.modules.chat.socket import router as chat_socket_router
from app.modules.health.router import router as health_router
from app.modules.preferences.router import router as preferences_router
from app.modules.recipes.media import MAX_VIDEO_BYTES
from app.modules.recipes.router import router as recipes_router
from app.modules.search.router import router as search_router
from app.modules.social.router import router as social_router
from app.modules.subscriptions.router import router as subscriptions_router
from app.modules.users.router import router as users_router
from app.worker.email_worker import EmailWorker

API_PREFIX = "/api/v1"
# Room for the multipart wrapper around the largest allowed file.
MULTIPART_OVERHEAD_BYTES = 64 * 1024
WORKER_SHUTDOWN_SECONDS = 20


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    configure_logging(settings.log_level)

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        engine = create_engine(settings)
        session_factory = async_sessionmaker(engine, expire_on_commit=False)
        app.state.session_factory = session_factory
        # Rate limits use their own connections. A request may already hold one from the main
        # pool, and waiting for a second from the same pool can deadlock under load.
        limiter_engine = create_engine(settings, pool_size=2, max_overflow=1)
        app.state.rate_limiter = RateLimiter(
            async_sessionmaker(limiter_engine, expire_on_commit=False)
        )

        chat_hub = ChatHub(settings)
        app.state.chat_hub = chat_hub
        chat_task = asyncio.create_task(chat_hub.run())

        worker = EmailWorker(
            session_factory,
            SmtpEmailSender(settings),
            poll_seconds=settings.worker_poll_seconds,
            settings=settings,
            moderator=app.state.moderator,
        )
        worker_task = asyncio.create_task(worker.run()) if settings.worker_enabled else None
        try:
            yield
        finally:
            chat_hub.stop()
            await asyncio.wait([chat_task], timeout=WORKER_SHUTDOWN_SECONDS)
            chat_task.cancel()
            worker.stop()
            if worker_task:
                # An unfinished job is retried after its lease expires.
                await asyncio.wait([worker_task], timeout=WORKER_SHUTDOWN_SECONDS)
                worker_task.cancel()
            await app.state.moderator.close()
            await limiter_engine.dispose()
            await engine.dispose()

    docs_enabled = settings.api_docs_enabled
    app = FastAPI(
        title="PantryCircle API",
        lifespan=lifespan,
        docs_url="/api/docs" if docs_enabled else None,
        openapi_url="/api/openapi.json" if docs_enabled else None,
        redoc_url=None,
    )
    app.state.settings = settings
    app.state.storage = LocalFileStorage(settings.media_dir)
    app.state.moderator = build_moderator(settings)
    # Chat is checked by the fast local rules before delivery, whichever provider is used.
    app.state.prefilter = RulesModerator(approve_images=False)

    # The last middleware added runs first, so every reply gets the security headers.
    app.add_middleware(
        BodySizeLimitMiddleware,
        max_bytes=settings.max_avatar_bytes + MULTIPART_OVERHEAD_BYTES,
        larger={"/media/video": MAX_VIDEO_BYTES + MULTIPART_OVERHEAD_BYTES},
    )
    app.add_middleware(CsrfMiddleware, allowed_origins=settings.allowed_origins)
    app.add_middleware(RequestContextMiddleware, enable_hsts=settings.environment == "production")
    register_error_handlers(app)

    api = APIRouter(prefix=API_PREFIX)
    api.include_router(health_router)
    api.include_router(auth_router)
    # Before the users router, whose "/users/{username}" path would otherwise match first.
    api.include_router(preferences_router)
    api.include_router(users_router)
    api.include_router(subscriptions_router)
    api.include_router(recipes_router)
    api.include_router(social_router)
    api.include_router(chat_router)
    api.include_router(chat_socket_router)
    api.include_router(admin_router)
    api.include_router(search_router)
    app.include_router(api)

    if settings.static_dir:
        mount_spa(app, settings.static_dir)
    return app
