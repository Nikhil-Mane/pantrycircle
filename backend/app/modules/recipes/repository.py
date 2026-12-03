import uuid

from sqlalchemy import func, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload, selectinload
from sqlalchemy.orm.interfaces import ORMOption

from app.modules.recipes.models import (
    Recipe,
    RecipeEquipment,
    RecipeMedia,
    RecipeView,
)


def card_options() -> list[ORMOption]:
    """Everything a result card needs, loaded in a fixed number of queries."""
    return [
        joinedload(Recipe.creator),
        selectinload(Recipe.tags),
        selectinload(Recipe.media),
        selectinload(Recipe.ingredients),
    ]


def detail_options() -> list[ORMOption]:
    return [
        *card_options(),
        selectinload(Recipe.steps),
        selectinload(Recipe.equipment).joinedload(RecipeEquipment.equipment),
    ]


async def get_detail(session: AsyncSession, recipe_id: uuid.UUID) -> Recipe | None:
    statement = (
        select(Recipe)
        .where(Recipe.id == recipe_id)
        .options(*detail_options())
        # Replaces any older copy already held by this session.
        .execution_options(populate_existing=True)
    )
    return await session.scalar(statement)


async def lock_owner_and_version(
    session: AsyncSession, recipe_id: uuid.UUID
) -> tuple[uuid.UUID, int] | None:
    statement = (
        select(Recipe.creator_id, Recipe.version)
        .where(Recipe.id == recipe_id)
        .with_for_update(key_share=True)
    )
    row = (await session.execute(statement)).one_or_none()
    return (row.creator_id, row.version) if row else None


async def set_kind(session: AsyncSession, recipe_id: uuid.UUID, kind: str) -> None:
    """A loaded object cannot change its Python class, so the stored type is updated directly."""
    await session.execute(
        update(Recipe)
        .where(Recipe.id == recipe_id)
        .values(kind=kind)
        .execution_options(synchronize_session=False)
    )


async def find_by_request_id(
    session: AsyncSession, creator_id: uuid.UUID, client_request_id: uuid.UUID
) -> uuid.UUID | None:
    return await session.scalar(
        select(Recipe.id).where(
            Recipe.creator_id == creator_id, Recipe.client_request_id == client_request_id
        )
    )


async def record_view(session: AsyncSession, recipe_id: uuid.UUID, viewer_id: uuid.UUID) -> None:
    """Counts at most one view per person per day, in the same transaction as the total."""
    inserted = await session.scalar(
        insert(RecipeView)
        .values(recipe_id=recipe_id, viewer_id=viewer_id, viewed_on=func.current_date())
        .on_conflict_do_nothing()
        .returning(RecipeView.recipe_id)
    )
    if inserted:
        await session.execute(
            update(Recipe)
            .where(Recipe.id == recipe_id)
            .values(view_count=Recipe.view_count + 1)
            .execution_options(synchronize_session=False)
        )


async def get_media(
    session: AsyncSession, media_id: uuid.UUID
) -> tuple[RecipeMedia, uuid.UUID] | None:
    statement = (
        select(RecipeMedia, Recipe.creator_id)
        .join(Recipe, Recipe.id == RecipeMedia.recipe_id)
        .where(RecipeMedia.id == media_id)
    )
    row = (await session.execute(statement)).one_or_none()
    return (row[0], row[1]) if row else None


async def count_media(session: AsyncSession, recipe_id: uuid.UUID, kind: str) -> int:
    statement = select(func.count()).where(
        RecipeMedia.recipe_id == recipe_id, RecipeMedia.kind == kind
    )
    return await session.scalar(statement) or 0
