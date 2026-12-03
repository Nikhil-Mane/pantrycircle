"""Profile picture validation. Re-encoding removes metadata and any hidden content."""

import asyncio
import io
import uuid

from PIL import Image, ImageOps, UnidentifiedImageError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.errors import BadRequestError
from app.integrations.moderation import ContentModerator, Decision
from app.integrations.storage import FileStorage
from app.modules.moderation import service as moderation_service
from app.modules.moderation.models import ContentType
from app.modules.moderation.service import Content, ContentBlockedError
from app.modules.users.models import User

ALLOWED_FORMATS = ("JPEG", "PNG", "WEBP")
OUTPUT_SIZE = (512, 512)
# Rejects small files that would expand into huge images.
MAX_PIXELS = 25_000_000
_image_slots = asyncio.Semaphore(2)


def _invalid_image() -> BadRequestError:
    return BadRequestError(
        "Choose a JPEG, PNG or WebP picture.",
        errors=[{"field": "avatar", "message": "Not a supported picture."}],
    )


def _process(data: bytes) -> bytes:
    try:
        with Image.open(io.BytesIO(data), formats=ALLOWED_FORMATS) as image:
            if image.width * image.height > MAX_PIXELS:
                raise _invalid_image()
            # Apply camera rotation before the metadata is dropped.
            upright = ImageOps.exif_transpose(image).convert("RGB")
            square = ImageOps.fit(upright, OUTPUT_SIZE)
            output = io.BytesIO()
            square.save(output, format="WEBP", quality=85)
            return output.getvalue()
    except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError) as error:
        raise _invalid_image() from error


async def replace_avatar(
    session: AsyncSession,
    settings: Settings,
    moderator: ContentModerator,
    storage: FileStorage,
    user: User,
    data: bytes,
    *,
    warn: bool = True,
) -> bool:
    """Check and store a new picture. Return True if it is waiting for review."""
    async with _image_slots:
        processed = await asyncio.to_thread(_process, data)
    verdict = await moderator.check_image(processed)
    new_key = f"avatars/{uuid.uuid4().hex}.webp"

    def content(source: str | bytes) -> Content:
        return Content(
            ContentType.AVATAR,
            user.id,
            user.id,
            excerpt="Profile picture",
            source=source,
            pending_value=new_key,
        )

    if not warn and verdict.decision == Decision.BLOCK:
        raise ContentBlockedError()
    # Blocked pictures are never written to storage.
    await moderation_service.enforce(session, settings, content(processed), verdict)
    await storage.save(new_key, processed)
    old_key = user.avatar_key
    # Pictures from earlier uploads that were still waiting are no longer needed.
    replaced = await moderation_service.pending_values(session, ContentType.AVATAR, user.id)
    if verdict.allowed:
        user.avatar_key = new_key
        await moderation_service.supersede_pending(session, ContentType.AVATAR, user.id)
    else:
        await moderation_service.hold(session, content(new_key), verdict)
    await session.commit()
    # Files are removed only after the commit, so nothing ever points to a missing file.
    unused = replaced + ([old_key] if verdict.allowed and old_key else [])
    for key in unused:
        await storage.delete(key)
    return not verdict.allowed
