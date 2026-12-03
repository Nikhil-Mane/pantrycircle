"""Shared lists of ingredient and equipment names, so filters can match on IDs."""

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.recipes.models import Equipment, Ingredient

CatalogModel = type[Ingredient] | type[Equipment]
SUGGESTION_LIMIT = 10


async def get_or_create(
    session: AsyncSession, model: CatalogModel, names: list[str]
) -> dict[str, int]:
    """Names must already be normalised. Safe when two requests add the same name."""
    if not names:
        return {}
    # A fixed order stops two requests from waiting on each other.
    values = [{"name": name} for name in sorted(set(names))]
    await session.execute(insert(model).values(values).on_conflict_do_nothing())
    return await find_ids(session, model, names)


async def find_ids(session: AsyncSession, model: CatalogModel, names: list[str]) -> dict[str, int]:
    if not names:
        return {}
    rows = await session.execute(select(model.name, model.id).where(model.name.in_(names)))
    return {name: item_id for name, item_id in rows}


async def suggest(session: AsyncSession, model: CatalogModel, prefix: str) -> list[str]:
    statement = (
        select(model.name)
        .where(model.name.startswith(prefix, autoescape=True))
        .order_by(model.name)
        .limit(SUGGESTION_LIMIT)
    )
    return list(await session.scalars(statement))
