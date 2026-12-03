import uuid

from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.preferences.models import UserPreference
from app.modules.preferences.schemas import Preferences


async def get_preferences(session: AsyncSession, user_id: uuid.UUID) -> Preferences:
    stored = await session.get(UserPreference, user_id)
    return Preferences.model_validate(stored) if stored else Preferences()


async def save_preferences(
    session: AsyncSession, user_id: uuid.UUID, preferences: Preferences
) -> Preferences:
    values = preferences.model_dump(mode="json")
    await session.execute(
        insert(UserPreference)
        .values(user_id=user_id, **values)
        .on_conflict_do_update(index_elements=["user_id"], set_=values)
    )
    await session.commit()
    return preferences
