from datetime import timedelta
from typing import Annotated

from fastapi import APIRouter, Query

from app.core.database import SessionDep
from app.core.dependencies import RateLimiterDep
from app.modules.auth.dependencies import CurrentUser
from app.modules.search import service
from app.modules.search.schemas import SearchFilters, SearchResults

router = APIRouter(prefix="/search", tags=["search"])


@router.get("/recipes")
async def search_recipes(
    filters: Annotated[SearchFilters, Query()],
    user: CurrentUser,
    session: SessionDep,
    limiter: RateLimiterDep,
) -> SearchResults:
    await limiter.hit(f"search:{user.id}", limit=60, window=timedelta(minutes=1))
    return await service.search(session, filters, user.id)


@router.get("/tags")
async def tags(_: CurrentUser, session: SessionDep) -> list[str]:
    return await service.popular_tags(session)
