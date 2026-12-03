"""Recounting recipe totals after content is hidden, restored or deleted."""

import uuid

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.recipes.models import Recipe, RecipeView
from app.modules.social.models import Comment, Rating, SavedRecipe
from app.modules.users.models import User, UserStatus


async def recalculate_totals(session: AsyncSession, recipe_ids: list[uuid.UUID]) -> None:
    """Counts come from the stored rows, so repeating this is always safe.

    Comments count only when approved and written by an active account. Ratings from a
    temporarily suspended account still count; they go when the account is deleted.
    """
    if not recipe_ids:
        return
    # Locked in a fixed order, like a rating, so parallel changes wait for each other.
    await session.execute(
        select(Recipe.id)
        .where(Recipe.id.in_(recipe_ids))
        .order_by(Recipe.id)
        .with_for_update(key_share=True)
    )
    ratings = select(func.count()).where(Rating.recipe_id == Recipe.id)
    rating_sum = select(func.coalesce(func.sum(Rating.score), 0)).where(
        Rating.recipe_id == Recipe.id
    )
    comments = (
        select(func.count())
        .select_from(Comment)
        .join(User, User.id == Comment.author_id)
        .where(
            Comment.recipe_id == Recipe.id,
            Comment.status == "approved",
            User.status == UserStatus.ACTIVE,
        )
    )
    views = select(func.count()).where(RecipeView.recipe_id == Recipe.id)
    await session.execute(
        update(Recipe)
        .where(Recipe.id.in_(recipe_ids))
        .values(
            rating_count=ratings.correlate(Recipe).scalar_subquery(),
            rating_sum=rating_sum.correlate(Recipe).scalar_subquery(),
            comment_count=comments.correlate(Recipe).scalar_subquery(),
            view_count=views.correlate(Recipe).scalar_subquery(),
        )
        .execution_options(synchronize_session=False)
    )


async def recipes_touched_by(session: AsyncSession, user_id: uuid.UUID) -> list[uuid.UUID]:
    """Other people's recipes whose totals include this user's activity."""
    activity = (
        select(Comment.recipe_id.label("id"))
        .where(Comment.author_id == user_id)
        .union(
            select(Rating.recipe_id).where(Rating.user_id == user_id),
            select(RecipeView.recipe_id).where(RecipeView.viewer_id == user_id),
            select(SavedRecipe.recipe_id).where(SavedRecipe.user_id == user_id),
        )
        .subquery()
    )
    statement = select(Recipe.id).where(
        Recipe.id.in_(select(activity.c.id)), Recipe.creator_id != user_id
    )
    return list(await session.scalars(statement))
