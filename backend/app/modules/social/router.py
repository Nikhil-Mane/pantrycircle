import uuid
from datetime import timedelta
from typing import Annotated

from fastapi import APIRouter, Query, status

from app.core.database import SessionDep
from app.core.dependencies import ModeratorDep, RateLimiterDep, SettingsDep
from app.modules.auth.dependencies import CurrentUser
from app.modules.social import service
from app.modules.social.schemas import (
    CommentCreate,
    CommentPage,
    CommentResponse,
    Engagement,
    RatingInput,
)

router = APIRouter(prefix="/recipes/{recipe_id}", tags=["social"])

MINUTE = timedelta(minutes=1)


@router.get("/engagement")
async def read_engagement(
    recipe_id: uuid.UUID, user: CurrentUser, session: SessionDep
) -> Engagement:
    return await service.engagement(session, recipe_id, user)


@router.get("/comments")
async def read_comments(
    recipe_id: uuid.UUID,
    user: CurrentUser,
    session: SessionDep,
    cursor: Annotated[str | None, Query(max_length=200)] = None,
) -> CommentPage:
    return await service.list_comments(session, recipe_id, user, cursor)


@router.post("/comments", status_code=status.HTTP_201_CREATED)
async def create_comment(
    recipe_id: uuid.UUID,
    data: CommentCreate,
    user: CurrentUser,
    session: SessionDep,
    settings: SettingsDep,
    moderator: ModeratorDep,
    limiter: RateLimiterDep,
) -> CommentResponse:
    await limiter.hit(f"comment:{user.id}", limit=10, window=MINUTE)
    return await service.add_comment(session, settings, moderator, recipe_id, user, data)


@router.put("/rating")
async def rate_recipe(
    recipe_id: uuid.UUID,
    data: RatingInput,
    user: CurrentUser,
    session: SessionDep,
    settings: SettingsDep,
    limiter: RateLimiterDep,
) -> Engagement:
    await limiter.hit(f"rating:{user.id}", limit=30, window=MINUTE)
    return await service.rate(session, settings, recipe_id, user, data.score)


@router.put("/save")
async def save_recipe(
    recipe_id: uuid.UUID, user: CurrentUser, session: SessionDep, limiter: RateLimiterDep
) -> Engagement:
    await limiter.hit(f"save:{user.id}", limit=60, window=MINUTE)
    return await service.set_saved(session, recipe_id, user, saved=True)


@router.delete("/save")
async def unsave_recipe(
    recipe_id: uuid.UUID, user: CurrentUser, session: SessionDep, limiter: RateLimiterDep
) -> Engagement:
    await limiter.hit(f"save:{user.id}", limit=60, window=MINUTE)
    return await service.set_saved(session, recipe_id, user, saved=False)
