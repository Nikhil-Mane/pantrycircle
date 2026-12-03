"""Password hashing and random tokens."""

import asyncio
import hashlib
import hmac
import secrets

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

# The library's default algorithm is Argon2id.
_hasher = PasswordHasher()
# Each hash uses a lot of memory, so only a few may run at once on a small container.
_hash_slots = asyncio.Semaphore(2)
# Verified when no account matches, so response time does not reveal which accounts exist.
_DUMMY_HASH = _hasher.hash(secrets.token_urlsafe(32))


async def hash_password(password: str) -> str:
    async with _hash_slots:
        return await asyncio.to_thread(_hasher.hash, password)


def _verify(password_hash: str, password: str) -> bool:
    try:
        return _hasher.verify(password_hash, password)
    except (VerificationError, InvalidHashError):
        return False


async def verify_password(password_hash: str | None, password: str) -> bool:
    async with _hash_slots:
        matches = await asyncio.to_thread(_verify, password_hash or _DUMMY_HASH, password)
    return matches and password_hash is not None


def new_token() -> str:
    return secrets.token_urlsafe(32)


def hash_token(token: str) -> str:
    """For long random tokens, a fast hash is enough."""
    return hashlib.sha256(token.encode()).hexdigest()


def new_numeric_code() -> str:
    return f"{secrets.randbelow(1_000_000):06d}"


def hash_code(code: str, secret_key: str) -> str:
    return hmac.new(secret_key.encode(), code.encode(), hashlib.sha256).hexdigest()
