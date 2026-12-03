from datetime import timedelta

from fastapi import APIRouter

from app.core.database import SessionDep
from app.core.dependencies import RateLimiterDep, SettingsDep
from app.modules.auth.dependencies import CurrentUser
from app.modules.subscriptions import service
from app.modules.subscriptions.schemas import SocialSummary

router = APIRouter(prefix="/users/{username}", tags=["subscriptions"])

MINUTE = timedelta(minutes=1)


@router.get("/social")
async def read_social(username: str, user: CurrentUser, session: SessionDep) -> SocialSummary:
    return await service.read_summary(session, user.id, username)


@router.put("/subscription")
async def subscribe(
    username: str,
    user: CurrentUser,
    session: SessionDep,
    settings: SettingsDep,
    limiter: RateLimiterDep,
) -> SocialSummary:
    await limiter.hit(f"subscribe:{user.id}", limit=30, window=MINUTE)
    return await service.subscribe(session, settings, user, username)


@router.delete("/subscription")
async def unsubscribe(
    username: str, user: CurrentUser, session: SessionDep, limiter: RateLimiterDep
) -> SocialSummary:
    await limiter.hit(f"subscribe:{user.id}", limit=30, window=MINUTE)
    return await service.unsubscribe(session, user.id, username)
