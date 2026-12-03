import uuid
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.errors import BadRequestError
from app.modules.notifications.models import JobPriority, OutboxJob
from app.modules.notifications.service import UniqueEmail, enqueue_email, enqueue_unique
from app.modules.notifications.templates import Template
from app.modules.recipes.models import Recipe
from app.modules.recipes.visibility import is_public
from app.modules.subscriptions import repository
from app.modules.subscriptions.schemas import SocialSummary
from app.modules.users import service as users_service
from app.modules.users.models import User

FANOUT_BATCH_SIZE = 500


class SelfSubscriptionError(BadRequestError):
    code = "self_subscription"
    message = "You cannot subscribe to yourself."


def _link(base_url: str, path: str) -> str:
    return f"{base_url.rstrip('/')}/{path}"


async def summary(session: AsyncSession, viewer_id: uuid.UUID, target: User) -> SocialSummary:
    followers, following = await repository.count_followers_and_following(session, target.id)
    return SocialSummary(
        followers=followers,
        following=following,
        is_following=await repository.is_following(session, viewer_id, target.id),
    )


async def read_summary(session: AsyncSession, viewer_id: uuid.UUID, username: str) -> SocialSummary:
    target = await users_service.get_active_profile(session, username)
    return await summary(session, viewer_id, target)


async def subscribe(
    session: AsyncSession, settings: Settings, follower: User, username: str
) -> SocialSummary:
    target = await users_service.get_active_profile(session, username)
    if target.id == follower.id:
        raise SelfSubscriptionError()
    if await repository.add_follow(session, follower.id, target.id):
        # At most one email a day for each pair, even after unsubscribing and subscribing again.
        today = datetime.now(UTC).date().isoformat()
        await enqueue_unique(
            session,
            Template.NEW_SUBSCRIBER,
            [
                UniqueEmail(
                    recipient=target.email,
                    dedupe_key=f"subscriber:{follower.id.hex}:{target.id.hex}:{today}",
                    context={
                        "username": follower.username,
                        "link": _link(settings.public_base_url, f"u/{follower.username}"),
                    },
                )
            ],
        )
    await session.commit()
    return await summary(session, follower.id, target)


async def unsubscribe(
    session: AsyncSession, follower_id: uuid.UUID, username: str
) -> SocialSummary:
    target = await users_service.get_active_profile(session, username)
    await repository.remove_follow(session, follower_id, target.id)
    await session.commit()
    return await summary(session, follower_id, target)


def announce_recipe(session: AsyncSession, *, recipe_id: uuid.UUID, creator_id: uuid.UUID) -> None:
    """Saved in the same transaction as the new recipe, so the announcement cannot be lost.

    One small job is stored now, so publishing stays fast however many followers there are.
    """
    enqueue_email(
        session,
        recipient="",
        template=Template.NEW_RECIPE_FANOUT,
        context={"recipe_id": str(recipe_id), "creator_id": str(creator_id), "after": ""},
        priority=JobPriority.BULK,
    )


async def expand_announcement(
    session: AsyncSession, job: OutboxJob, *, base_url: str, batch_size: int = FANOUT_BATCH_SIZE
) -> bool:
    """Queue one batch of follower emails. Return True when none are left.

    The batch and the saved position are committed together by the caller, so a crash repeats
    at most one batch, and the unique keys stop any email being queued twice.
    """
    context = job.context
    creator = await users_service.get_by_id(session, uuid.UUID(context["creator_id"]))
    still_public = await session.scalar(
        select(Recipe.id).where(Recipe.id == uuid.UUID(context["recipe_id"]), is_public())
    )
    # A recipe that was removed, or whose creator is suspended, is not announced.
    if creator is None or still_public is None:
        return True
    followers = await repository.follower_batch(
        session,
        creator.id,
        # People who subscribe later do not get emails about older recipes.
        subscribed_before=job.created_at,
        after=uuid.UUID(context["after"]) if context["after"] else None,
        size=batch_size,
    )
    recipe_id = context["recipe_id"]
    email_context = {
        "username": creator.username,
        "link": _link(base_url, f"recipes/{recipe_id}"),
    }
    await enqueue_unique(
        session,
        Template.NEW_RECIPE,
        [
            UniqueEmail(
                recipient=email,
                dedupe_key=f"recipe:{uuid.UUID(recipe_id).hex}:{user_id.hex}",
                context=email_context,
            )
            for user_id, email in followers
        ],
        priority=JobPriority.BULK,
    )
    if len(followers) < batch_size:
        return True
    # A new dictionary, so that the change to this column is detected.
    job.context = {**context, "after": str(followers[-1][0])}
    return False
