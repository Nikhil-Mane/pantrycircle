import uuid
from datetime import timedelta
from typing import Annotated, Literal

from fastapi import APIRouter, Query, UploadFile, status
from fastapi.responses import FileResponse

from app.core.database import SessionDep
from app.core.dependencies import ModeratorDep, RateLimiterDep, SettingsDep, StorageDep
from app.core.errors import NotFoundError
from app.modules.auth.dependencies import CurrentUser
from app.modules.auth.schemas import MessageResponse
from app.modules.recipes import catalog, deletion, media, service
from app.modules.recipes.models import Equipment, Ingredient, MediaKind
from app.modules.recipes.schemas import (
    MediaResponse,
    RecipeCreate,
    RecipeDetail,
    RecipeUpdate,
    normalise_name,
)

router = APIRouter(tags=["recipes"])

HOUR = timedelta(hours=1)
_CONTENT_TYPES = {MediaKind.IMAGE: "image/webp", MediaKind.VIDEO: "video/mp4"}


@router.post("/recipes", status_code=status.HTTP_201_CREATED)
async def create_recipe(
    data: RecipeCreate,
    user: CurrentUser,
    session: SessionDep,
    settings: SettingsDep,
    moderator: ModeratorDep,
    limiter: RateLimiterDep,
) -> RecipeDetail:
    await limiter.hit(f"recipe-create:{user.id}", limit=10, window=HOUR)
    # Saved first, because a rollback inside the service would expire the user object.
    user_id, is_admin = user.id, user.is_admin
    recipe = await service.create_recipe(session, settings, moderator, user_id, data)
    return RecipeDetail.for_viewer(recipe, user_id, is_admin=is_admin)


@router.get("/recipes/{recipe_id}")
async def read_recipe(recipe_id: uuid.UUID, user: CurrentUser, session: SessionDep) -> RecipeDetail:
    viewer_id, is_admin = user.id, user.is_admin
    recipe = await service.view_recipe(session, recipe_id, user)
    return RecipeDetail.for_viewer(recipe, viewer_id, is_admin=is_admin)


@router.put("/recipes/{recipe_id}")
async def update_recipe(
    recipe_id: uuid.UUID,
    data: RecipeUpdate,
    user: CurrentUser,
    session: SessionDep,
    settings: SettingsDep,
    moderator: ModeratorDep,
    limiter: RateLimiterDep,
) -> RecipeDetail:
    await limiter.hit(f"recipe-edit:{user.id}", limit=60, window=HOUR)
    user_id, is_admin = user.id, user.is_admin
    recipe = await service.update_recipe(session, settings, moderator, recipe_id, user_id, data)
    return RecipeDetail.for_viewer(recipe, user_id, is_admin=is_admin)


@router.delete("/recipes/{recipe_id}")
async def delete_recipe(
    recipe_id: uuid.UUID,
    user: CurrentUser,
    session: SessionDep,
    storage: StorageDep,
    limiter: RateLimiterDep,
) -> MessageResponse:
    await limiter.hit(f"recipe-delete:{user.id}", limit=20, window=HOUR)
    await deletion.delete_recipe(session, storage, recipe_id, user.id)
    return MessageResponse()


@router.post("/recipes/{recipe_id}/media/{kind}", status_code=status.HTTP_201_CREATED)
async def upload_media(
    recipe_id: uuid.UUID,
    kind: MediaKind,
    file: UploadFile,
    user: CurrentUser,
    session: SessionDep,
    storage: StorageDep,
    settings: SettingsDep,
    moderator: ModeratorDep,
    limiter: RateLimiterDep,
) -> MediaResponse:
    await limiter.hit(f"media-upload:{user.id}", limit=30, window=HOUR)
    saved = await media.add_media(
        session,
        settings,
        moderator,
        storage,
        recipe_id=recipe_id,
        user_id=user.id,
        kind=kind,
        file=file.file,
        size=file.size or 0,
    )
    return MediaResponse.from_media(saved)


@router.delete("/recipes/{recipe_id}/media/{media_id}")
async def delete_media(
    recipe_id: uuid.UUID,
    media_id: uuid.UUID,
    user: CurrentUser,
    session: SessionDep,
    storage: StorageDep,
) -> MessageResponse:
    await media.remove_media(
        session, storage, recipe_id=recipe_id, media_id=media_id, user_id=user.id
    )
    return MessageResponse()


@router.get("/media/recipes/{media_id}", response_class=FileResponse)
async def read_media(
    media_id: uuid.UUID, user: CurrentUser, session: SessionDep, storage: StorageDep
) -> FileResponse:
    item = await media.get_visible_media(session, media_id, user)
    path = await storage.local_path(item.storage_key)
    if path is None:
        raise NotFoundError()
    # FileResponse supports byte ranges, which video players need. Not cached for long,
    # so that hidden content disappears quickly.
    return FileResponse(
        path,
        media_type=_CONTENT_TYPES[MediaKind(item.kind)],
        headers={"Cache-Control": "private, max-age=300"},
    )


@router.get("/catalog/{kind}")
async def suggest_names(
    kind: Literal["ingredients", "equipment"],
    q: Annotated[str, Query(min_length=1, max_length=60)],
    _: CurrentUser,
    session: SessionDep,
) -> list[str]:
    model = Ingredient if kind == "ingredients" else Equipment
    return await catalog.suggest(session, model, normalise_name(q))
