from datetime import UTC, datetime, timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.errors import BadRequestError, ConflictError, NotFoundError
from app.integrations.moderation import ContentModerator
from app.modules.moderation import service as moderation_service
from app.modules.moderation.models import ContentType
from app.modules.moderation.service import Content, ContentBlockedError
from app.modules.users import repository
from app.modules.users.models import User, UserStatus
from app.modules.users.schemas import ProfileUpdate

ABANDONED_SIGNUP_AGE = timedelta(hours=24)


async def find_by_identifier(session: AsyncSession, identifier: str) -> User | None:
    """The identifier must already be normalised."""
    if "@" in identifier:
        return await repository.get_by_email(session, identifier)
    if identifier.startswith("+"):
        return await repository.get_by_phone(session, identifier)
    return await repository.get_by_username(session, identifier)


async def find_by_email(session: AsyncSession, email: str) -> User | None:
    return await repository.get_by_email(session, email)


async def get_by_id(session: AsyncSession, user_id: object) -> User | None:
    return await session.get(User, user_id)


async def get_active_profile(session: AsyncSession, username: str) -> User:
    user = await repository.get_by_username(session, username.lower())
    if user is None or user.status != UserStatus.ACTIVE:
        raise NotFoundError("That profile does not exist.")
    return user


async def ensure_available(session: AsyncSession, *, username: str, email: str, phone: str) -> None:
    await repository.delete_abandoned(
        session,
        username=username,
        email=email,
        phone=phone,
        created_before=datetime.now(UTC) - ABANDONED_SIGNUP_AGE,
    )
    matches = await repository.find_matching(session, username=username, email=email, phone=phone)
    taken = [
        {"field": field, "message": "Already in use."}
        for field, value in (("username", username), ("email", email), ("phone", phone))
        if any(getattr(user, field) == value for user in matches)
    ]
    if taken:
        raise ConflictError("Some details are already in use.", errors=taken)


def check_minimum_age(age: int, minimum_age: int) -> None:
    if age < minimum_age:
        raise BadRequestError(
            f"You must be at least {minimum_age} years old.",
            errors=[{"field": "age", "message": "Below the minimum age."}],
        )


async def update_profile(
    session: AsyncSession,
    settings: Settings,
    moderator: ContentModerator,
    user: User,
    update: ProfileUpdate,
) -> bool:
    """Save the profile. Return True if the new bio is waiting for review."""
    check_minimum_age(update.age, settings.minimum_age)

    names = f"{update.first_name} {update.last_name}"
    if names != f"{user.first_name} {user.last_name}":
        verdict = await moderator.check_text(names)
        content = Content(ContentType.NAME, user.id, user.id, excerpt=names, source=names)
        await moderation_service.enforce(session, settings, content, verdict)
        # A name cannot wait for review, so anything doubtful is refused.
        if not verdict.allowed:
            raise ContentBlockedError(errors=[{"field": "first_name", "message": "Not accepted."}])

    bio_verdict = None
    if update.bio != user.bio:
        bio_verdict = await moderator.check_text(update.bio) if update.bio else None
        if bio_verdict:
            content = Content(
                ContentType.BIO,
                user.id,
                user.id,
                excerpt=update.bio,
                source=update.bio,
                pending_value=update.bio,
            )
            await moderation_service.enforce(session, settings, content, bio_verdict)

    held = bio_verdict is not None and not bio_verdict.allowed
    for field, value in update.model_dump(exclude={"bio"}).items():
        setattr(user, field, value)
    if held:
        assert bio_verdict is not None  # noqa: S101 - implied by "held"
        await moderation_service.hold(session, content, bio_verdict)
    elif update.bio != user.bio:
        user.bio = update.bio
        await moderation_service.supersede_pending(session, ContentType.BIO, user.id)
    await session.commit()
    return held
