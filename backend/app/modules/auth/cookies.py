"""Login cookies. JavaScript cannot read them, and other sites cannot send them in requests."""

from fastapi import Response

from app.core.config import Settings
from app.modules.auth.sessions import Credentials

SESSION_COOKIE = "pc_session"
DEVICE_COOKIE = "pc_device"
# The long-lived device token is only sent to authentication routes.
DEVICE_COOKIE_PATH = "/api/v1/auth"


def set_login_cookies(response: Response, settings: Settings, credentials: Credentials) -> None:
    # No max_age: the browser drops the session cookie when it closes.
    response.set_cookie(
        SESSION_COOKIE,
        credentials.session_token,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="lax",
    )
    if credentials.device_token:
        response.set_cookie(
            DEVICE_COOKIE,
            credentials.device_token,
            max_age=settings.remember_device_days * 24 * 60 * 60,
            path=DEVICE_COOKIE_PATH,
            httponly=True,
            secure=settings.cookie_secure,
            samesite="lax",
        )


def clear_login_cookies(response: Response, settings: Settings) -> None:
    response.delete_cookie(
        SESSION_COOKIE, httponly=True, secure=settings.cookie_secure, samesite="lax"
    )
    response.delete_cookie(
        DEVICE_COOKIE,
        path=DEVICE_COOKIE_PATH,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="lax",
    )
