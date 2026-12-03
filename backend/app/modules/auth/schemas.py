import uuid
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, ConfigDict, EmailStr, Field, StringConstraints

from app.modules.users.identifiers import PHONE_PATTERN, USERNAME_PATTERN, normalise_phone
from app.modules.users.models import Gender
from app.modules.users.schemas import Age, Bio, Name, OwnProfile

MIN_PASSWORD_LENGTH = 9
MAX_PASSWORD_LENGTH = 128
# The assessment mentions restricted symbols without listing them; this is the published list.
RESTRICTED_SYMBOLS = frozenset("<>\"'`\\")


def _check_password(value: str) -> str:
    if not MIN_PASSWORD_LENGTH <= len(value) <= MAX_PASSWORD_LENGTH:
        raise ValueError(f"Use {MIN_PASSWORD_LENGTH} to {MAX_PASSWORD_LENGTH} characters.")
    if any(char.isspace() or not char.isprintable() for char in value):
        raise ValueError("Do not use spaces.")
    if RESTRICTED_SYMBOLS.intersection(value):
        raise ValueError("Do not use < > \" ' ` or \\.")
    return value


def _check_username(value: str) -> str:
    value = value.strip().lower()
    if not USERNAME_PATTERN.match(value):
        raise ValueError("Use 3 to 30 letters, digits or _, starting with a letter.")
    return value


def _check_phone(value: str) -> str:
    value = normalise_phone(value)
    if not PHONE_PATTERN.match(value):
        raise ValueError("Include the country code, for example +919876543210.")
    return value


NewPassword = Annotated[str, AfterValidator(_check_password)]
Username = Annotated[str, AfterValidator(_check_username)]
Phone = Annotated[str, AfterValidator(_check_phone)]
Email = Annotated[EmailStr, Field(max_length=254), AfterValidator(str.lower)]
# No password rules on login, only a size cap, so rule changes never lock anyone out.
ExistingPassword = Annotated[str, Field(min_length=1, max_length=MAX_PASSWORD_LENGTH)]
LinkToken = Annotated[str, Field(min_length=20, max_length=100)]


class _Request(BaseModel):
    model_config = ConfigDict(extra="forbid")


class RegisterRequest(_Request):
    username: Username
    email: Email
    phone: Phone
    password: NewPassword
    first_name: Name
    last_name: Name
    age: Age
    gender: Gender | None = None
    bio: Bio = ""


class EmailRequest(_Request):
    email: Email


class VerifyEmailRequest(_Request):
    token: LinkToken


class LoginRequest(_Request):
    identifier: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=254)
    ]
    password: ExistingPassword
    remember_device: bool = False


class LoginCodeRequest(_Request):
    challenge_id: uuid.UUID
    code: Annotated[str, StringConstraints(pattern=r"^\d{6}$")]


class ResetPasswordRequest(_Request):
    token: LinkToken
    password: NewPassword


class TwoFactorRequest(_Request):
    enabled: bool
    password: ExistingPassword


class MessageResponse(BaseModel):
    status: Literal["ok"] = "ok"


class LoginResponse(BaseModel):
    """Either the signed-in user, or the ID of a login that still needs an emailed code."""

    user: OwnProfile | None = None
    two_factor_challenge_id: uuid.UUID | None = None
