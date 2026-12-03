from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from app.modules.users.models import Gender, User

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=50)]
Bio = Annotated[str, StringConstraints(strip_whitespace=True, max_length=300)]
# The lower limit from settings is checked in the service.
Age = Annotated[int, Field(ge=1, le=120)]


class ProfileUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    first_name: Name
    last_name: Name
    age: Age
    gender: Gender | None = None
    bio: Bio = ""


def avatar_url(user: User) -> str | None:
    return f"/api/v1/media/{user.avatar_key}" if user.avatar_key else None


class PublicProfile(BaseModel):
    """What other signed-in users may see. Contact details are never included."""

    username: str
    first_name: str
    last_name: str
    age: int
    bio: str
    avatar_url: str | None

    @classmethod
    def from_user(cls, user: User) -> "PublicProfile":
        return cls(
            username=user.username,
            first_name=user.first_name,
            last_name=user.last_name,
            age=user.age,
            bio=user.bio,
            avatar_url=avatar_url(user),
        )


class OwnProfile(PublicProfile):
    email: str
    phone: str
    gender: Gender | None
    two_factor_enabled: bool
    is_admin: bool
    # True when the last change is waiting for an administrator.
    held_for_review: bool = False

    @classmethod
    def from_user(cls, user: User) -> "OwnProfile":
        return cls(
            **PublicProfile.from_user(user).model_dump(),
            email=user.email,
            phone=user.phone,
            gender=Gender(user.gender) if user.gender else None,
            two_factor_enabled=user.two_factor_enabled,
            is_admin=user.is_admin,
        )
