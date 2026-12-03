import base64
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.errors import BadRequestError, NotFoundError
from app.integrations.moderation import ContentModerator
from app.modules.moderation import service as moderation_service
from app.modules.moderation.models import ContentType
from app.modules.moderation.service import Content
from app.modules.notifications.service import UniqueEmail, enqueue_unique
from app.modules.notifications.templates import Template
from app.modules.recipes.models import Recipe, average_rating
from app.modules.recipes.visibility import visible_to
from app.modules.social import repository
from app.modules.social.models import Comment, Rating, SavedRecipe
from app.modules.social.schemas import (
    COMMENT_PAGE_SIZE,
    CommentCreate,
    CommentPage,
    CommentResponse,
    Engagement,
)
from app.modules.users import service as users_service
from app.modules.users.models import User


class OwnRatingError(BadRequestError):
    code = "own_rating"
    message = "You cannot rate your own recipe."


@dataclass(frozen=True)
class _RecipeRef:
    id: uuid.UUID
    creator_id: uuid.UUID


async def _find_recipe(
    session: AsyncSession, recipe_id: uuid.UUID, viewer: User, *, lock: bool
) -> _RecipeRef:
    statement = select(Recipe.id, Recipe.creator_id).where(
        Recipe.id == recipe_id, visible_to(viewer)
    )
    if lock:
        # Ratings of one recipe take turns, so the totals always match the stored scores.
        statement = statement.with_for_update(key_share=True)
    row = (await session.execute(statement)).one_or_none()
    if row is None:
        raise NotFoundError("That recipe does not exist.")
    return _RecipeRef(row.id, row.creator_id)


async def _notify_owner(
    session: AsyncSession,
    settings: Settings,
    recipe: _RecipeRef,
    actor: User,
    template: Template,
) -> None:
    """At most one email per recipe, kind and hour, so a busy recipe does not flood its owner."""
    if actor.id == recipe.creator_id:
        return
    owner = await users_service.get_by_id(session, recipe.creator_id)
    if owner is None:
        return
    hour = datetime.now(UTC).strftime("%Y%m%d%H")
    await enqueue_unique(
        session,
        template,
        [
            UniqueEmail(
                recipient=owner.email,
                dedupe_key=f"{template}:{recipe.id.hex}:{hour}",
                context={
                    "username": actor.username,
                    "link": f"{settings.public_base_url.rstrip('/')}/recipes/{recipe.id}",
                },
            )
        ],
    )


def _encode_cursor(comment: Comment) -> str:
    raw = f"{comment.created_at.isoformat()}|{comment.id}"
    return base64.urlsafe_b64encode(raw.encode()).decode()


def _decode_cursor(cursor: str) -> tuple[datetime, uuid.UUID]:
    try:
        created_at, comment_id = base64.urlsafe_b64decode(cursor.encode()).decode().split("|")
        return datetime.fromisoformat(created_at), uuid.UUID(comment_id)
    except (ValueError, UnicodeDecodeError) as error:
        raise BadRequestError("The page cursor is not valid.") from error


async def list_comments(
    session: AsyncSession, recipe_id: uuid.UUID, viewer: User, cursor: str | None
) -> CommentPage:
    await _find_recipe(session, recipe_id, viewer, lock=False)
    comments = await repository.list_comments(
        session,
        recipe_id,
        viewer.id,
        before=_decode_cursor(cursor) if cursor else None,
        limit=COMMENT_PAGE_SIZE + 1,
    )
    page = comments[:COMMENT_PAGE_SIZE]
    return CommentPage(
        items=[CommentResponse.from_comment(comment) for comment in page],
        next_cursor=_encode_cursor(page[-1]) if len(comments) > len(page) else None,
    )


async def add_comment(
    session: AsyncSession,
    settings: Settings,
    moderator: ContentModerator,
    recipe_id: uuid.UUID,
    author: User,
    data: CommentCreate,
) -> CommentResponse:
    # Read now, because a rollback would expire the loaded user.
    author_id = author.id
    existing = await repository.find_comment(session, author_id, data.client_request_id)
    if existing:
        return CommentResponse.from_comment(existing)

    recipe = await _find_recipe(session, recipe_id, author, lock=False)
    # No database connection is held while the content check runs.
    await session.commit()
    verdict = await moderator.check_text(data.body)
    comment_id = uuid.uuid4()
    content = Content(
        type=ContentType.COMMENT,
        id=comment_id,
        author_id=author_id,
        excerpt=data.body,
        source=f"{data.client_request_id}:{data.body}",
    )
    # A blocked comment is never stored as a comment; only the evidence is kept.
    await moderation_service.enforce(session, settings, content, verdict)

    session.add(
        Comment(
            id=comment_id,
            recipe_id=recipe_id,
            author_id=author_id,
            client_request_id=data.client_request_id,
            body=data.body,
            status="approved" if verdict.allowed else "pending",
        )
    )
    try:
        await session.flush()
        if verdict.allowed:
            await repository.change_totals(session, recipe_id, comments=1)
            await notify_new_comment(session, settings, recipe_id, recipe.creator_id, author)
        else:
            await moderation_service.hold(session, content, verdict)
        await session.commit()
    except IntegrityError:
        # The same post arrived twice at once; return the one that was saved.
        await session.rollback()
    saved = await repository.find_comment(session, author_id, data.client_request_id)
    if saved is None:
        raise NotFoundError("That recipe does not exist.")
    return CommentResponse.from_comment(saved)


async def notify_new_comment(
    session: AsyncSession,
    settings: Settings,
    recipe_id: uuid.UUID,
    owner_id: uuid.UUID,
    author: User,
) -> None:
    """Also used when an administrator approves a held comment."""
    await _notify_owner(
        session, settings, _RecipeRef(recipe_id, owner_id), author, Template.NEW_COMMENT
    )


async def rate(
    session: AsyncSession, settings: Settings, recipe_id: uuid.UUID, user: User, score: int
) -> Engagement:
    recipe = await _find_recipe(session, recipe_id, user, lock=True)
    if recipe.creator_id == user.id:
        raise OwnRatingError()
    rating = await session.get(Rating, (recipe_id, user.id))
    if rating is None:
        session.add(Rating(recipe_id=recipe_id, user_id=user.id, score=score))
        await repository.change_totals(session, recipe_id, ratings=1, rating_sum=score)
        # Only a first rating sends an email; changing a score does not.
        await _notify_owner(session, settings, recipe, user, Template.NEW_RATING)
    else:
        await repository.change_totals(session, recipe_id, rating_sum=score - rating.score)
        rating.score = score
    await session.commit()
    return await engagement(session, recipe_id, user)


async def set_saved(
    session: AsyncSession, recipe_id: uuid.UUID, user: User, *, saved: bool
) -> Engagement:
    await _find_recipe(session, recipe_id, user, lock=False)
    change = repository.save_recipe if saved else repository.unsave_recipe
    await change(session, user.id, recipe_id)
    await session.commit()
    return await engagement(session, recipe_id, user)


async def engagement(session: AsyncSession, recipe_id: uuid.UUID, viewer: User) -> Engagement:
    viewer_id = viewer.id
    statement = select(
        Recipe.rating_sum,
        Recipe.rating_count,
        Recipe.comment_count,
        select(Rating.score)
        .where(Rating.recipe_id == recipe_id, Rating.user_id == viewer_id)
        .scalar_subquery()
        .label("my_rating"),
        select(SavedRecipe.recipe_id)
        .where(SavedRecipe.recipe_id == recipe_id, SavedRecipe.user_id == viewer_id)
        .exists()
        .label("is_saved"),
    ).where(Recipe.id == recipe_id, visible_to(viewer))
    row = (await session.execute(statement)).one_or_none()
    if row is None:
        raise NotFoundError("That recipe does not exist.")
    return Engagement(
        rating_average=average_rating(row.rating_sum, row.rating_count),
        rating_count=row.rating_count,
        comment_count=row.comment_count,
        my_rating=row.my_rating,
        is_saved=row.is_saved,
    )
