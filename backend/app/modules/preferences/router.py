from fastapi import APIRouter

from app.core.database import SessionDep
from app.modules.auth.dependencies import CurrentUser
from app.modules.preferences import service
from app.modules.preferences.schemas import Preferences

router = APIRouter(prefix="/users/me/preferences", tags=["preferences"])


@router.get("")
async def read_preferences(user: CurrentUser, session: SessionDep) -> Preferences:
    return await service.get_preferences(session, user.id)


@router.put("")
async def update_preferences(
    preferences: Preferences, user: CurrentUser, session: SessionDep
) -> Preferences:
    return await service.save_preferences(session, user.id, preferences)
