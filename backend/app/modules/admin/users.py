"""Warnings, suspensions and permanent bans."""

import uuid

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.errors import BadRequestError, ConflictError, NotFoundError
from app.integrations.storage import FileStorage
from app.modules.admin.schemas import AccountInfo, WarningInfo
from app.modules.chat import events as chat_events
from app.modules.moderation import accounts, bans
from app.modules.moderation import service as moderation_service
from app.modules.moderation.models import ContentType, ContentWarning, ModerationItem
from app.modules.moderation.totals import recalculate_totals, recipes_touched_by
from app.modules.notifications.models import OutboxJob
from app.modules.recipes.models import Recipe, RecipeMedia
from app.modules.users.models import User, UserStatus


class AccountBannedError(NotFoundError):
    code = "account_banned"
    message = "That account was permanently banned and deleted."


async def lookup(session: AsyncSession, secret_key: str, username: str) -> AccountInfo:
    """An account search, which also explains when the account was banned."""
    try:
        return await account(session, username)
    except NotFoundError:
        if await bans.is_banned_username(session, secret_key, username):
            raise AccountBannedError() from None
        raise


async def _find(session: AsyncSession, username: str, *, lock: bool = False) -> User:
    statement = select(User).where(User.username == username.lower())
    if lock:
        statement = statement.with_for_update()
    user = await session.scalar(statement.execution_options(populate_existing=True))
    if user is None:
        raise NotFoundError("That account does not exist.")
    return user


async def account(session: AsyncSession, username: str) -> AccountInfo:
    user = await _find(session, username)
    rows = await session.execute(
        select(ContentWarning, ModerationItem)
        .join(ModerationItem, ModerationItem.id == ContentWarning.item_id)
        .where(ContentWarning.user_id == user.id)
        .order_by(ContentWarning.created_at.desc())
        .limit(50)
    )
    return AccountInfo(
        username=user.username,
        status=user.status,
        suspended_until=user.suspended_until,
        is_admin=user.is_admin,
        active_warnings=await moderation_service.active_warning_count(session, user.id),
        warnings=[
            WarningInfo(
                id=warning.id,
                reason=warning.reason,
                content_type=ContentType(item.content_type),
                excerpt=item.excerpt,
                created_at=warning.created_at,
                revoked=warning.revoked_at is not None,
            )
            for warning, item in rows.all()
        ],
    )


async def revoke_warning(
    session: AsyncSession, settings: Settings, admin_id: uuid.UUID, warning_id: uuid.UUID
) -> AccountInfo:
    """Reverse a mistake. A suspension ends if too few warnings remain."""
    warning = await session.get(ContentWarning, warning_id)
    user = (
        await session.get(User, warning.user_id, with_for_update={"key_share": True})
        if warning
        else None
    )
    if warning is None or user is None:
        raise NotFoundError()
    await session.refresh(warning)
    if warning.revoked_at is not None:
        raise ConflictError("This warning was already reversed.")
    warning.revoked_at = func.now()
    warning.revoked_by = admin_id
    await session.flush()
    accounts.audit(session, "warning_revoked", user.id, actor_id=admin_id)
    remaining = await moderation_service.active_warning_count(session, user.id)
    if user.status == UserStatus.SUSPENDED and remaining < settings.warnings_before_suspension:
        await accounts.reactivate(session, user, actor_id=admin_id)
    username = user.username
    await session.commit()
    return await account(session, username)


async def lift_suspension(session: AsyncSession, admin_id: uuid.UUID, username: str) -> AccountInfo:
    user = await _find(session, username, lock=True)
    if user.status != UserStatus.SUSPENDED:
        raise ConflictError("This account is not suspended.")
    await accounts.reactivate(session, user, actor_id=admin_id)
    await session.commit()
    return await account(session, username)


async def ban(
    session: AsyncSession,
    settings: Settings,
    storage: FileStorage,
    admin_id: uuid.UUID,
    username: str,
    confirm_username: str,
) -> None:
    """Permanently delete an account and everything it created. This cannot be undone.

    Recipes, media, comments, ratings, saves, subscriptions, views and preferences are
    deleted with the account, and totals on other recipes are recounted. Only an audit
    entry with the account ID and keyed hashes of the email, phone and username remain.
    Backups keep older copies until they expire.
    """
    user = await _find(session, username, lock=True)
    if confirm_username.lower() != user.username:
        raise BadRequestError("The usernames do not match.")
    if user.is_admin or user.id == admin_id:
        raise BadRequestError("Administrator accounts cannot be banned here.")

    own_recipes = select(Recipe.id).where(Recipe.creator_id == user.id)
    files = list(
        await session.scalars(
            select(RecipeMedia.storage_key).where(RecipeMedia.recipe_id.in_(own_recipes))
        )
    )
    files += await moderation_service.pending_values(session, ContentType.AVATAR, user.id)
    if user.avatar_key:
        files.append(user.avatar_key)
    affected = await recipes_touched_by(session, user.id)

    await bans.remember(
        session,
        settings.secret_key.get_secret_value(),
        email=user.email,
        phone=user.phone,
        username=user.username,
    )
    await session.execute(delete(OutboxJob).where(OutboxJob.recipient == user.email))
    accounts.audit(session, "banned_and_deleted", user.id, actor_id=admin_id)
    await chat_events.disconnect_user(session, user.id)
    # The database removes everything that belongs to the account.
    await session.execute(delete(User).where(User.id == user.id))
    await recalculate_totals(session, affected)
    await session.commit()
    for key in files:
        await storage.delete(key)
