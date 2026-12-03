"""Deleting a recipe, with everything attached to it."""

import uuid

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.integrations.storage import FileStorage
from app.modules.moderation import service as moderation_service
from app.modules.moderation.models import ContentType
from app.modules.recipes import service
from app.modules.recipes.models import Recipe, RecipeMedia
from app.modules.social.models import Comment


async def delete_recipe(
    session: AsyncSession, storage: FileStorage, recipe_id: uuid.UUID, user_id: uuid.UUID
) -> None:
    """Only the owner may do this. It cannot be undone.

    The database removes the steps, ingredients, tags, comments, ratings, saves and views
    together with the recipe. Photo and video files go afterwards, so a failed delete never
    leaves a recipe that points to missing files.
    """
    await service.lock_own_recipe(session, recipe_id, user_id)
    media = (
        await session.execute(
            select(RecipeMedia.id, RecipeMedia.storage_key).where(
                RecipeMedia.recipe_id == recipe_id
            )
        )
    ).all()
    held_comments = await session.scalars(
        select(Comment.id).where(Comment.recipe_id == recipe_id, Comment.status == "pending")
    )

    # Anything still waiting for review would otherwise stay in the list, pointing at nothing.
    await moderation_service.supersede_pending(session, ContentType.RECIPE, recipe_id)
    for media_id, _ in media:
        await moderation_service.supersede_pending(session, ContentType.RECIPE_MEDIA, media_id)
    for comment_id in held_comments.all():
        await moderation_service.supersede_pending(session, ContentType.COMMENT, comment_id)

    await session.execute(delete(Recipe).where(Recipe.id == recipe_id))
    await session.commit()
    for _, key in media:
        await storage.delete(key)
