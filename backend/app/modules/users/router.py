import re
from datetime import timedelta

from fastapi import APIRouter, UploadFile
from fastapi.responses import Response

from app.core.database import SessionDep
from app.core.dependencies import ModeratorDep, RateLimiterDep, SettingsDep, StorageDep
from app.core.errors import NotFoundError
from app.modules.auth.dependencies import CurrentUser
from app.modules.users import avatar, service
from app.modules.users.schemas import OwnProfile, ProfileUpdate, PublicProfile

router = APIRouter(tags=["users"])

# Only names created by this app can be requested.
_AVATAR_NAME = re.compile(r"^[0-9a-f]{32}\.webp$")


@router.patch("/users/me")
async def update_me(
    update: ProfileUpdate,
    user: CurrentUser,
    session: SessionDep,
    settings: SettingsDep,
    moderator: ModeratorDep,
    limiter: RateLimiterDep,
) -> OwnProfile:
    await limiter.hit(f"profile:{user.id}", limit=20, window=timedelta(minutes=10))
    held = await service.update_profile(session, settings, moderator, user, update)
    return OwnProfile.from_user(user).model_copy(update={"held_for_review": held})


@router.put("/users/me/avatar")
async def upload_avatar(
    file: UploadFile,
    user: CurrentUser,
    session: SessionDep,
    settings: SettingsDep,
    moderator: ModeratorDep,
    storage: StorageDep,
    limiter: RateLimiterDep,
) -> OwnProfile:
    await limiter.hit(f"avatar:{user.id}", limit=10, window=timedelta(hours=1))
    held = await avatar.replace_avatar(
        session, settings, moderator, storage, user, await file.read()
    )
    return OwnProfile.from_user(user).model_copy(update={"held_for_review": held})


@router.get("/users/{username}")
async def read_profile(username: str, _: CurrentUser, session: SessionDep) -> PublicProfile:
    return PublicProfile.from_user(await service.get_active_profile(session, username))


@router.get("/media/avatars/{name}", response_class=Response)
async def read_avatar(name: str, _: CurrentUser, storage: StorageDep) -> Response:
    data = await storage.read(f"avatars/{name}") if _AVATAR_NAME.match(name) else None
    if data is None:
        raise NotFoundError()
    # Each upload gets a new name, so a cached copy never becomes stale.
    return Response(
        data, media_type="image/webp", headers={"Cache-Control": "private, max-age=86400"}
    )
