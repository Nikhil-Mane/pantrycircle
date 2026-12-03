"""Manual command to give or remove administrator rights.

Usage:  python -m app.admin_cli grant <username>
        python -m app.admin_cli revoke <username>

Administrator rights cannot be changed through the web application. Granting them turns
on two-factor login and ends existing logins, so the next login needs an emailed code.
"""

import argparse
import asyncio
import sys

from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker

from app.core.config import get_settings
from app.core.database import create_engine
from app.modules.auth import repository as auth_repository
from app.modules.moderation.accounts import audit
from app.modules.users.models import User, UserStatus


async def change_admin(username: str, *, grant: bool) -> str:
    engine = create_engine(get_settings())
    try:
        async with async_sessionmaker(engine, expire_on_commit=False).begin() as session:
            user = await session.scalar(select(User).where(User.username == username.lower()))
            if user is None or (grant and user.status != UserStatus.ACTIVE):
                return "No active account has that username."
            user.is_admin = grant
            if grant:
                user.two_factor_enabled = True
            await auth_repository.delete_all_logins(session, user.id)
            audit(session, "admin_granted" if grant else "admin_removed", user.id)
        return "Done. The account must log in again."
    finally:
        await engine.dispose()


def main() -> None:
    parser = argparse.ArgumentParser(description="Manage administrator accounts.")
    parser.add_argument("action", choices=["grant", "revoke"])
    parser.add_argument("username")
    arguments = parser.parse_args()
    result = asyncio.run(change_admin(arguments.username, grant=arguments.action == "grant"))
    sys.stdout.write(result + "\n")


if __name__ == "__main__":
    main()
