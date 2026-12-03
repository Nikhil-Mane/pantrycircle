"""Photo and video uploads for recipes."""

import asyncio
import io
import uuid
from typing import BinaryIO

from PIL import Image, ImageOps, UnidentifiedImageError
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.errors import BadRequestError, NotFoundError
from app.integrations.moderation import ContentModerator, Decision, Verdict
from app.integrations.storage import FileStorage
from app.modules.moderation import service as moderation_service
from app.modules.moderation.models import ContentType
from app.modules.moderation.service import Content
from app.modules.recipes import repository, service
from app.modules.recipes.models import MediaKind, Recipe, RecipeMedia, ReviewStatus
from app.modules.recipes.visibility import visible_to
from app.modules.users.models import User

MAX_IMAGE_BYTES = 5 * 1024 * 1024
MAX_VIDEO_BYTES = 50 * 1024 * 1024
MAX_ITEMS = {MediaKind.IMAGE: 5, MediaKind.VIDEO: 1}
ALLOWED_IMAGE_FORMATS = ("JPEG", "PNG", "WEBP")
MAX_IMAGE_SIDE = 1600
MAX_PIXELS = 25_000_000
# Brands found in the header of MP4 files.
_MP4_BRANDS = (b"isom", b"iso2", b"iso4", b"iso5", b"iso6", b"mp41", b"mp42", b"avc1", b"dash")
_image_slots = asyncio.Semaphore(2)


def _invalid(message: str) -> BadRequestError:
    return BadRequestError(message, errors=[{"field": "file", "message": message}])


def _process_image(file: BinaryIO) -> bytes:
    """Re-encode the picture, which removes metadata such as location."""
    try:
        with Image.open(file, formats=ALLOWED_IMAGE_FORMATS) as image:
            if image.width * image.height > MAX_PIXELS:
                raise _invalid("The picture is too large in pixels.")
            upright = ImageOps.exif_transpose(image).convert("RGB")
            upright.thumbnail((MAX_IMAGE_SIDE, MAX_IMAGE_SIDE))
            output = io.BytesIO()
            upright.save(output, format="WEBP", quality=82)
            return output.getvalue()
    except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError) as error:
        raise _invalid("Choose a JPEG, PNG or WebP picture.") from error


def _looks_like_mp4(header: bytes) -> bool:
    """An MP4 starts with an "ftyp" box that names a known brand."""
    return header[4:8] == b"ftyp" and header[8:12] in _MP4_BRANDS


def _content(media_id: uuid.UUID, user_id: uuid.UUID, source: bytes, label: str) -> Content:
    return Content(
        type=ContentType.RECIPE_MEDIA,
        id=media_id,
        author_id=user_id,
        excerpt=label,
        source=source,
    )


async def add_media(
    session: AsyncSession,
    settings: Settings,
    moderator: ContentModerator,
    storage: FileStorage,
    *,
    recipe_id: uuid.UUID,
    user_id: uuid.UUID,
    kind: MediaKind,
    file: BinaryIO,
    size: int,
) -> RecipeMedia:
    limit = MAX_IMAGE_BYTES if kind == MediaKind.IMAGE else MAX_VIDEO_BYTES
    if size > limit:
        raise _invalid(f"The file must be {limit // (1024 * 1024)} MB or smaller.")
    # Check ownership before doing any work, then release the connection while processing.
    await service.lock_own_recipe(session, recipe_id, user_id)
    await session.commit()

    media_id = uuid.uuid4()
    if kind == MediaKind.IMAGE:
        async with _image_slots:
            processed = await asyncio.to_thread(_process_image, file)
        verdict = await moderator.check_image(processed)
        # Blocked pictures are never written to storage.
        await moderation_service.enforce(
            session, settings, _content(media_id, user_id, processed, "Recipe photo"), verdict
        )
        key = f"recipes/{media_id.hex}.webp"
        await storage.save(key, processed)
    else:
        header = await asyncio.to_thread(file.read, 12)
        if not _looks_like_mp4(header):
            raise _invalid("Choose an MP4 video.")
        await asyncio.to_thread(file.seek, 0)
        key = f"recipes/{media_id.hex}.mp4"
        await storage.save_file(key, file)
        # Videos are not checked automatically, so a person always reviews them.
        verdict = Verdict(Decision.REVIEW, "video review")

    media = RecipeMedia(
        id=media_id,
        recipe_id=recipe_id,
        kind=kind,
        storage_key=key,
        review_status=ReviewStatus.APPROVED if verdict.allowed else ReviewStatus.PENDING,
    )
    try:
        # The lock stops parallel uploads from passing the per-recipe limit.
        await service.lock_own_recipe(session, recipe_id, user_id)
        if await repository.count_media(session, recipe_id, kind) >= MAX_ITEMS[kind]:
            raise _invalid(f"A recipe can have at most {MAX_ITEMS[kind]} of this kind.")
        session.add(media)
        if not verdict.allowed:
            label = "Recipe photo" if kind == MediaKind.IMAGE else "Recipe video"
            await moderation_service.hold(
                session, _content(media_id, user_id, media_id.bytes, label), verdict
            )
        await session.commit()
    except Exception:
        # The saved file is removed whenever its record is not stored.
        await storage.delete(key)
        raise
    return media


async def remove_media(
    session: AsyncSession,
    storage: FileStorage,
    *,
    recipe_id: uuid.UUID,
    media_id: uuid.UUID,
    user_id: uuid.UUID,
) -> None:
    await service.lock_own_recipe(session, recipe_id, user_id)
    media = await session.get(RecipeMedia, media_id)
    if media is None or media.recipe_id != recipe_id:
        raise NotFoundError()
    key = media.storage_key
    await session.delete(media)
    await moderation_service.supersede_pending(session, ContentType.RECIPE_MEDIA, media_id)
    await session.commit()
    await storage.delete(key)


async def get_visible_media(
    session: AsyncSession, media_id: uuid.UUID, viewer: User
) -> RecipeMedia:
    found = await repository.get_media(session, media_id)
    if found:
        media, owner_id = found
        if viewer.is_admin or owner_id == viewer.id:
            return media
        if media.review_status == ReviewStatus.APPROVED and await session.scalar(
            select(Recipe.id).where(Recipe.id == media.recipe_id, visible_to(viewer))
        ):
            return media
    # Hidden media gives the same answer as missing media.
    raise NotFoundError()
