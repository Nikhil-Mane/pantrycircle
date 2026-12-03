import uuid
from typing import Annotated, Literal

from fastapi import APIRouter, Depends

from app.core.database import SessionDep
from app.core.dependencies import SettingsDep, StorageDep
from app.core.errors import ForbiddenError
from app.modules.admin import review, users
from app.modules.admin.schemas import AccountInfo, BanRequest, ReviewQueue
from app.modules.auth.dependencies import CurrentUser
from app.modules.auth.schemas import MessageResponse
from app.modules.moderation.models import ContentType
from app.modules.users.models import User


async def require_admin(user: CurrentUser) -> User:
    """Checked on the server for every admin request. Two-factor login is compulsory."""
    if not (user.is_admin and user.two_factor_enabled):
        raise ForbiddenError("Administrators only.")
    return user


AdminUser = Annotated[User, Depends(require_admin)]

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/review")
async def review_queue(_: AdminUser, session: SessionDep) -> ReviewQueue:
    return await review.queue(session)


@router.post("/review/{item_id}/{decision}")
async def decide(
    item_id: uuid.UUID,
    decision: Literal["approve", "block"],
    admin: AdminUser,
    session: SessionDep,
    settings: SettingsDep,
    storage: StorageDep,
) -> MessageResponse:
    await review.decide(
        session, settings, storage, admin.id, item_id, approve=decision == "approve"
    )
    return MessageResponse()


@router.post("/content/{content_type}/{content_id}/remove")
async def remove_content(
    content_type: Literal["comment", "recipe"],
    content_id: uuid.UUID,
    admin: AdminUser,
    session: SessionDep,
    settings: SettingsDep,
    storage: StorageDep,
) -> MessageResponse:
    await review.remove_content(
        session, settings, storage, admin.id, ContentType(content_type), content_id
    )
    return MessageResponse()


@router.get("/users/{username}")
async def read_account(
    username: str, _: AdminUser, session: SessionDep, settings: SettingsDep
) -> AccountInfo:
    return await users.lookup(session, settings.secret_key.get_secret_value(), username)


@router.post("/warnings/{warning_id}/revoke")
async def revoke_warning(
    warning_id: uuid.UUID, admin: AdminUser, session: SessionDep, settings: SettingsDep
) -> AccountInfo:
    return await users.revoke_warning(session, settings, admin.id, warning_id)


@router.post("/users/{username}/lift-suspension")
async def lift_suspension(username: str, admin: AdminUser, session: SessionDep) -> AccountInfo:
    return await users.lift_suspension(session, admin.id, username)


@router.post("/users/{username}/ban")
async def ban(
    username: str,
    data: BanRequest,
    admin: AdminUser,
    session: SessionDep,
    settings: SettingsDep,
    storage: StorageDep,
) -> MessageResponse:
    await users.ban(session, settings, storage, admin.id, username, data.confirm_username)
    return MessageResponse()
