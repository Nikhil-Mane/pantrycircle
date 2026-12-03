from typing import Annotated

from fastapi import Cookie, Depends

from app.core.database import SessionDep
from app.core.errors import UnauthorizedError
from app.modules.auth import sessions
from app.modules.auth.cookies import SESSION_COOKIE
from app.modules.users.models import User


async def get_current_user(
    session: SessionDep,
    token: Annotated[str | None, Cookie(alias=SESSION_COOKIE)] = None,
) -> User:
    """Checked against the database on every request, so logout takes effect at once."""
    user = await sessions.authenticate(session, token) if token else None
    if user is None:
        raise UnauthorizedError()
    # Ends the read transaction, so the connection is not held during any later waiting.
    # The loaded user stays usable.
    await session.commit()
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]
