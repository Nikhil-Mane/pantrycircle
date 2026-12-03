"""Normalising usernames, emails and phone numbers so sign-up and login agree."""

import re

USERNAME_PATTERN = re.compile(r"^[a-z][a-z0-9_]{2,29}$")
# International format with country code, for example +919876543210.
PHONE_PATTERN = re.compile(r"^\+[1-9]\d{7,14}$")
_PHONE_SEPARATORS = re.compile(r"[\s\-()]")


def normalise_phone(value: str) -> str:
    return _PHONE_SEPARATORS.sub("", value)


def normalise_identifier(value: str) -> str:
    """Usernames start with a letter and phones with "+", so the three kinds cannot collide."""
    value = value.strip()
    if value.startswith("+"):
        return normalise_phone(value)
    return value.lower()
