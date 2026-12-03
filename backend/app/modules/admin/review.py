"""The review queue and removal of content."""

import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.errors import ConflictError, NotFoundError
from app.integrations.moderation import Decision, Verdict
from app.integrations.storage import FileStorage
from app.modules.admin.decisions import apply_decision
from app.modules.admin.schemas import ReviewItem, ReviewQueue
from app.modules.moderation import accounts
from app.modules.moderation import service as moderation_service
from app.modules.moderation.models import ContentType, ItemStatus, ModerationItem
from app.modules.moderation.service import Content
from app.modules.recipes.models import MediaKind, Recipe, RecipeMedia
from app.modules.social.models import Comment
from app.modules.users.models import User

PAGE_SIZE = 25


class AlreadyDecidedError(ConflictError):
    code = "already_decided"
    message = "This item was already decided or has changed. Refresh the list."


async def _preview(
    session: AsyncSession, item: ModerationItem
) -> tuple[str | None, str | None, uuid.UUID | None]:
    """Returns the preview address, its kind and the related recipe."""
    content_id = uuid.UUID(item.content_id)
    if item.content_type == ContentType.RECIPE_MEDIA:
        media = await session.get(RecipeMedia, content_id)
        if media:
            return f"/api/v1/media/recipes/{media.id}", MediaKind(media.kind), media.recipe_id
    if item.content_type == ContentType.AVATAR and item.pending_value:
        return f"/api/v1/media/{item.pending_value}", MediaKind.IMAGE, None
    if item.content_type == ContentType.RECIPE:
        return None, None, content_id
    if item.content_type == ContentType.COMMENT:
        comment = await session.get(Comment, content_id)
        return None, None, comment.recipe_id if comment else None
    return None, None, None


async def queue(session: AsyncSession) -> ReviewQueue:
    """Oldest first, so nothing waits for ever."""
    waiting = ModerationItem.status == ItemStatus.PENDING
    total = await session.scalar(select(func.count()).select_from(ModerationItem).where(waiting))
    rows = await session.execute(
        select(ModerationItem, User.username)
        .join(User, User.id == ModerationItem.author_id)
        .where(waiting)
        .order_by(ModerationItem.created_at)
        .limit(PAGE_SIZE)
    )
    items = []
    for item, username in rows.all():
        preview_url, preview_kind, recipe_id = await _preview(session, item)
        items.append(
            ReviewItem(
                id=item.id,
                content_type=ContentType(item.content_type),
                content_id=item.content_id,
                author_username=username,
                excerpt=item.excerpt,
                reason=item.reason,
                provider=item.provider,
                created_at=item.created_at,
                preview_url=preview_url,
                preview_kind=preview_kind,
                recipe_id=recipe_id,
            )
        )
    return ReviewQueue(items=items, total=total or 0)


async def decide(
    session: AsyncSession,
    settings: Settings,
    storage: FileStorage,
    admin_id: uuid.UUID,
    item_id: uuid.UUID,
    *,
    approve: bool,
) -> None:
    # Locked, so two administrators cannot decide the same item twice.
    item = await session.get(ModerationItem, item_id, with_for_update=True)
    if item is None:
        raise NotFoundError()
    if item.status != ItemStatus.PENDING:
        raise AlreadyDecidedError()

    applied, unused_files = await apply_decision(session, settings, item, approve=approve)
    item.resolved_by = admin_id
    item.resolved_at = func.now()
    if not applied:
        item.status = ItemStatus.SUPERSEDED
        await session.commit()
        raise AlreadyDecidedError()

    item.status = ItemStatus.APPROVED if approve else ItemStatus.BLOCKED
    action = "approved" if approve else "blocked"
    accounts.audit(session, action, item.id, actor_id=admin_id)
    if not approve:
        await session.flush()
        await moderation_service.warn(
            session, settings, user_id=item.author_id, item_id=item.id, reason=item.reason
        )
    await session.commit()
    for key in unused_files:
        await storage.delete(key)


async def remove_content(
    session: AsyncSession,
    settings: Settings,
    storage: FileStorage,
    admin_id: uuid.UUID,
    content_type: ContentType,
    content_id: uuid.UUID,
) -> None:
    """Remove content that was already public. The author receives a warning."""
    if content_type == ContentType.COMMENT:
        comment = await session.get(Comment, content_id)
        if comment is None or comment.status == "blocked":
            raise NotFoundError()
        author_id, excerpt, version = comment.author_id, comment.body, None
    else:
        recipe = await session.get(Recipe, content_id)
        if recipe is None or recipe.status == "blocked":
            raise NotFoundError()
        author_id, excerpt, version = recipe.creator_id, recipe.title, recipe.version

    content = Content(
        content_type,
        content_id,
        author_id,
        excerpt=excerpt,
        source=f"removed:{content_id}:{version}",
        version=version,
    )
    await moderation_service.supersede_pending(session, content_type, content_id)
    held = Verdict(Decision.REVIEW, "removed by administrator", "admin")
    item_id = await moderation_service.record(session, content, held)
    if item_id is None:
        raise AlreadyDecidedError()
    await session.flush()
    await decide(session, settings, storage, admin_id, item_id, approve=False)
