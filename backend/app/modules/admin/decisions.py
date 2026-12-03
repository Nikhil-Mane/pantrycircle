"""What approving or blocking a held item does, for each type of content."""

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.modules.chat import moderation as chat_moderation
from app.modules.chat.models import Message, MessageStatus
from app.modules.moderation.models import ContentType, ModerationItem
from app.modules.moderation.totals import recalculate_totals
from app.modules.recipes import service as recipes_service
from app.modules.recipes.models import Recipe, RecipeMedia, RecipeStatus, ReviewStatus
from app.modules.social import service as social_service
from app.modules.social.models import Comment
from app.modules.users.models import User


async def apply_decision(
    session: AsyncSession, settings: Settings, item: ModerationItem, *, approve: bool
) -> tuple[bool, list[str]]:
    """Change the content to match the decision.

    Returns False if the content has since changed or gone, so the decision no longer
    applies. The list holds stored files to delete after the commit.
    """
    content_id = uuid.UUID(item.content_id)
    match ContentType(item.content_type):
        case ContentType.COMMENT:
            return await _comment(session, settings, content_id, approve), []
        case ContentType.RECIPE:
            return await _recipe(session, item, content_id, approve), []
        case ContentType.RECIPE_MEDIA:
            return await _media(session, content_id, approve)
        case ContentType.BIO:
            return await _bio(session, item, content_id, approve), []
        case ContentType.AVATAR:
            return await _avatar(session, item, content_id, approve)
        case ContentType.CHAT:
            return await _chat_message(session, content_id, approve), []
        case _:
            return True, []


async def _chat_message(session: AsyncSession, message_id: uuid.UUID, approve: bool) -> bool:
    message = await session.get(Message, message_id, with_for_update=True)
    if message is None or message.status == MessageStatus.REMOVED:
        return False
    status = MessageStatus.VISIBLE if approve else MessageStatus.REMOVED
    await chat_moderation.set_status(session, message, status)
    return True


async def _comment(
    session: AsyncSession, settings: Settings, comment_id: uuid.UUID, approve: bool
) -> bool:
    comment = await session.get(Comment, comment_id, with_for_update=True)
    if comment is None:
        return False
    first_approval = approve and comment.status == "pending"
    comment.status = "approved" if approve else "blocked"
    await session.flush()
    await recalculate_totals(session, [comment.recipe_id])
    if first_approval:
        recipe = await session.get(Recipe, comment.recipe_id)
        author = await session.get(User, comment.author_id)
        if recipe and author:
            await social_service.notify_new_comment(
                session, settings, recipe.id, recipe.creator_id, author
            )
    return True


async def _recipe(
    session: AsyncSession, item: ModerationItem, recipe_id: uuid.UUID, approve: bool
) -> bool:
    recipe = await session.get(Recipe, recipe_id, with_for_update={"key_share": True})
    # A decision about an older version must not publish newer, unchecked text.
    if recipe is None or (approve and item.content_version != recipe.version):
        return False
    recipe.status = RecipeStatus.PUBLISHED if approve else RecipeStatus.BLOCKED
    if approve:
        recipes_service.announce_once(session, recipe)
    return True


async def _media(
    session: AsyncSession, media_id: uuid.UUID, approve: bool
) -> tuple[bool, list[str]]:
    media = await session.get(RecipeMedia, media_id, with_for_update=True)
    if media is None:
        return False, []
    if approve:
        media.review_status = ReviewStatus.APPROVED
        return True, []
    await session.delete(media)
    return True, [media.storage_key]


async def _bio(
    session: AsyncSession, item: ModerationItem, user_id: uuid.UUID, approve: bool
) -> bool:
    user = await session.get(User, user_id, with_for_update={"key_share": True})
    if user is None:
        return False
    if approve and item.pending_value is not None:
        user.bio = item.pending_value
    return True


async def _avatar(
    session: AsyncSession, item: ModerationItem, user_id: uuid.UUID, approve: bool
) -> tuple[bool, list[str]]:
    user = await session.get(User, user_id, with_for_update={"key_share": True})
    if user is None or item.pending_value is None:
        return False, []
    if not approve:
        return True, [item.pending_value]
    old_key = user.avatar_key
    user.avatar_key = item.pending_value
    return True, [old_key] if old_key else []
