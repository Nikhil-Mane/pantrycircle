import uuid

from sqlalchemy import ForeignKey, String, text
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import Mapped, mapped_column

from app.core.models import Base
from app.modules.recipes.domain import DietPreference


class UserPreference(Base):
    """One row per user, used by recommendations."""

    __tablename__ = "user_preferences"

    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    diet: Mapped[str] = mapped_column(String(15), default=DietPreference.ANY)
    cuisines: Mapped[list[str]] = mapped_column(
        ARRAY(String(20)), default=list, server_default=text("'{}'")
    )
    max_calories: Mapped[int | None]
    min_protein_grams: Mapped[int | None]
