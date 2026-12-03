import uuid
from datetime import datetime

from sqlalchemy import and_, delete, or_, select, tuple_, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from app.modules.recipes.models import Recipe
from app.modules.social.models import Comment, SavedRecipe
from app.modules.users.models import User, UserStatus


async def find_comment(
    session: AsyncSession, author_id: uuid.UUID, client_request_id: uuid.UUID
) -> Comment | None:
    statement = (
        select(Comment)
        .where(Comment.author_id == author_id, Comment.client_request_id == client_request_id)
        .options(joinedload(Comment.author))
    )
    return await session.scalar(statement)


async def list_comments(
    session: AsyncSession,
    recipe_id: uuid.UUID,
    viewer_id: uuid.UUID,
    *,
    before: tuple[datetime, uuid.UUID] | None,
    limit: int,
) -> list[Comment]:
    """Newest first. Paging by position in the index stays fast on long threads."""
    active_authors = select(User.id).where(User.status == UserStatus.ACTIVE)
    statement = (
        select(Comment)
        .where(
            Comment.recipe_id == recipe_id,
            or_(
                and_(Comment.status == "approved", Comment.author_id.in_(active_authors)),
                and_(Comment.status == "pending", Comment.author_id == viewer_id),
            ),
        )
        .options(joinedload(Comment.author))
        .order_by(Comment.created_at.desc(), Comment.id.desc())
        .limit(limit)
    )
    if before:
        statement = statement.where(tuple_(Comment.created_at, Comment.id) < tuple_(*before))
    return list(await session.scalars(statement))


async def change_totals(
    session: AsyncSession,
    recipe_id: uuid.UUID,
    *,
    ratings: int = 0,
    rating_sum: int = 0,
    comments: int = 0,
) -> None:
    """Totals change in the database itself, so parallel requests cannot lose an update."""
    await session.execute(
        update(Recipe)
        .where(Recipe.id == recipe_id)
        .values(
            rating_count=Recipe.rating_count + ratings,
            rating_sum=Recipe.rating_sum + rating_sum,
            comment_count=Recipe.comment_count + comments,
        )
        .execution_options(synchronize_session=False)
    )


async def save_recipe(session: AsyncSession, user_id: uuid.UUID, recipe_id: uuid.UUID) -> None:
    await session.execute(
        insert(SavedRecipe).values(user_id=user_id, recipe_id=recipe_id).on_conflict_do_nothing()
    )


async def unsave_recipe(session: AsyncSession, user_id: uuid.UUID, recipe_id: uuid.UUID) -> None:
    await session.execute(
        delete(SavedRecipe).where(
            SavedRecipe.user_id == user_id, SavedRecipe.recipe_id == recipe_id
        )
    )
