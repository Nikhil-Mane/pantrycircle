import uuid
from datetime import datetime
from enum import StrEnum

from sqlalchemy import CheckConstraint, String, func, text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.models import Base, CreatedAtMixin


class UserStatus(StrEnum):
    PENDING = "pending"
    ACTIVE = "active"
    SUSPENDED = "suspended"


class Gender(StrEnum):
    FEMALE = "female"
    MALE = "male"
    NON_BINARY = "non_binary"
    OTHER = "other"


class User(CreatedAtMixin, Base):
    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint("age BETWEEN 1 AND 120", name="age_range"),
        CheckConstraint("status IN ('pending', 'active', 'suspended')", name="status_values"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    # Username and email are stored in lower case, so uniqueness ignores capitals.
    username: Mapped[str] = mapped_column(String(30), unique=True)
    email: Mapped[str] = mapped_column(String(254), unique=True)
    phone: Mapped[str] = mapped_column(String(16), unique=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    first_name: Mapped[str] = mapped_column(String(50))
    last_name: Mapped[str] = mapped_column(String(50))
    age: Mapped[int]
    gender: Mapped[str | None] = mapped_column(String(20))
    bio: Mapped[str] = mapped_column(String(300), default="", server_default="")
    avatar_key: Mapped[str | None] = mapped_column(String(100))
    status: Mapped[str] = mapped_column(String(10), default=UserStatus.PENDING)
    two_factor_enabled: Mapped[bool] = mapped_column(default=False, server_default=text("false"))
    suspended_until: Mapped[datetime | None]
    # Granted only from the command line, never through the web application.
    is_admin: Mapped[bool] = mapped_column(default=False, server_default=text("false"))
    updated_at: Mapped[datetime] = mapped_column(server_default=func.now(), onupdate=func.now())
