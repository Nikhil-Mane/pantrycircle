"""Shared objects created at startup and injected into routes."""

from typing import Annotated

from fastapi import Depends, Request

from app.core.config import Settings
from app.core.rate_limit import RateLimiter
from app.integrations.moderation import ContentModerator
from app.integrations.storage import FileStorage


def get_app_settings(request: Request) -> Settings:
    settings: Settings = request.app.state.settings
    return settings


def get_rate_limiter(request: Request) -> RateLimiter:
    limiter: RateLimiter = request.app.state.rate_limiter
    return limiter


def get_storage(request: Request) -> FileStorage:
    storage: FileStorage = request.app.state.storage
    return storage


def get_moderator(request: Request) -> ContentModerator:
    moderator: ContentModerator = request.app.state.moderator
    return moderator


def get_prefilter(request: Request) -> ContentModerator:
    """The fast local check used before a chat message is delivered."""
    prefilter: ContentModerator = request.app.state.prefilter
    return prefilter


def get_client_ip(request: Request) -> str:
    """The visitor's address, used for rate limits.

    Each trusted proxy appends the address it saw to X-Forwarded-For, so only entries
    counted from the end can be believed. Anything before them was sent by the visitor.
    """
    proxies = get_app_settings(request).trusted_proxy_count
    if proxies:
        header = ",".join(request.headers.getlist("x-forwarded-for"))
        addresses = [part.strip() for part in header.split(",") if part.strip()]
        if len(addresses) >= proxies:
            return addresses[-proxies]
    return request.client.host if request.client else "unknown"


SettingsDep = Annotated[Settings, Depends(get_app_settings)]
RateLimiterDep = Annotated[RateLimiter, Depends(get_rate_limiter)]
StorageDep = Annotated[FileStorage, Depends(get_storage)]
ClientIpDep = Annotated[str, Depends(get_client_ip)]
ModeratorDep = Annotated[ContentModerator, Depends(get_moderator)]
PrefilterDep = Annotated[ContentModerator, Depends(get_prefilter)]
